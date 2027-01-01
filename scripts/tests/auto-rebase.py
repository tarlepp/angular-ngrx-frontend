#!/usr/bin/env python3
"""
Automatic Pull Request Rebasing Tests

Usage:
  make test-auto-rebase

Details:
  Tests scripts/ci/auto-rebase.py and the permission diagnostics workflow. Git
  runs in temporary repositories and GitHub responses are mocked, so nothing is
  pushed to GitHub.

Callers:
  Makefile targets test-auto-rebase and test-scripts.
"""

import importlib.util
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from typing import Any
from unittest import mock
import zipfile


SCRIPT = Path(__file__).resolve().parents[1] / "ci" / "auto-rebase.py"
SPEC = importlib.util.spec_from_file_location("auto_rebase", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load the automatic rebase helper")
AUTOMATION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUTOMATION)


class PermissionDiagnosticsWorkflowTests(unittest.TestCase):
    def setUp(self):
        workflow = SCRIPT.parents[2] / ".github/workflows/auto-rebase-permission-diagnostics.yml"
        self.content = workflow.read_text(encoding="utf-8")

    def test_is_manual_default_branch_only_and_uses_no_other_actions(self):
        triggers = self.content.split("\npermissions:", 1)[0].split("\non:\n", 1)[1]
        self.assertEqual(triggers.strip(), "workflow_dispatch:")
        self.assertIn("permissions: {}", self.content)
        self.assertIn("github.event.repository.default_branch", self.content)
        self.assertIn('if [ "$SELECTED_REF" != "$DEFAULT_REF" ]; then', self.content)
        self.assertLess(
            self.content.index('if [ "$SELECTED_REF" != "$DEFAULT_REF" ]; then'),
            self.content.index("uses: actions/create-github-app-token@"),
        )
        actions = re.findall(r"(?m)^\s+uses:\s+([^\s]+)", self.content)
        self.assertEqual(len(actions), 3)
        self.assertTrue(all(action.startswith("actions/create-github-app-token@") for action in actions))
        self.assertNotRegex(self.content, r"(?m)^\s*(?:git\s+push|.*make .*auto-rebase)\b")

    def test_each_permission_is_probed_separately_and_failures_are_reported(self):
        steps = re.split(r"(?m)^      - name: ", self.content)
        probes = [step for step in steps if "uses: actions/create-github-app-token@" in step]
        self.assertEqual(len(probes), 3)
        expected = {
            "contents": ("contents", "write"),
            "pulls": ("pull-requests", "read"),
            "workflows": ("workflows", "write"),
        }
        for step in probes:
            step_id = re.search(r"(?m)^        id: ([a-z]+)$", step)
            self.assertIsNotNone(step_id)
            assert step_id is not None
            self.assertIn(step_id.group(1), expected)
            requested = re.findall(r"(?m)^          permission-([a-z-]+): (read|write)$", step)
            self.assertEqual(requested, [expected.pop(step_id.group(1))])
            self.assertIn("continue-on-error: true", step)
            self.assertIn("vars.DOCKER_IMAGE_UPDATE_APP_CLIENT_ID", step)
            self.assertIn("secrets.DOCKER_IMAGE_UPDATE_APP_PRIVATE_KEY", step)
        self.assertEqual(expected, {})
        report = steps[-1]
        for step_id, result_name in (
            ("contents", "CONTENTS_RESULT"),
            ("pulls", "PULLS_RESULT"),
            ("workflows", "WORKFLOWS_RESULT"),
        ):
            self.assertIn(f"{result_name}: ${{{{ steps.{step_id}.outcome }}}}", report)
            self.assertIn(f'"${result_name}" != success', report)
        self.assertIn("exit 1", report)


def pull_request(
    number: int,
    head_ref: str,
    base_ref: str,
    *,
    head_sha: str = "a" * 40,
    labels: list[str] | None = None,
    head_repository: str = "owner/repo",
    base_repository: str = "owner/repo",
) -> dict[str, Any]:
    return {
        "number": number,
        "state": "open",
        "head": {
            "repo": {"full_name": head_repository},
            "ref": head_ref,
            "sha": head_sha,
        },
        "base": {"repo": {"full_name": base_repository}, "ref": base_ref, "sha": "b" * 40},
        "labels": [{"name": label} for label in labels or []],
    }


class AutoRebaseSelectionTests(unittest.TestCase):
    def test_automation_requires_guarded_github_actions_context(self):
        with mock.patch.dict(os.environ, {"GITHUB_ACTIONS": "true", "EXECUTION_ENV": "ci"}):
            AUTOMATION.require_ci_context()

        for name, value in (("GITHUB_ACTIONS", ""), ("EXECUTION_ENV", "development")):
            with self.subTest(name=name, value=value), mock.patch.dict(os.environ, {
                "GITHUB_ACTIONS": "true",
                "EXECUTION_ENV": "ci",
                name: value,
            }):
                with self.assertRaisesRegex(AUTOMATION.RebaseError, "restricted"):
                    AUTOMATION.require_ci_context()

    def test_only_same_repository_prs_are_tracked_regardless_of_labels(self):
        page = [[
            pull_request(1, "labeled", "master", labels=["auto-rebase"]),
            pull_request(2, "unlabeled", "master"),
            pull_request(3, "fork", "master", head_repository="contributor/repo"),
            pull_request(4, "foreign-base", "master", base_repository="other/repo"),
        ]]

        prs = AUTOMATION.normalize_prs("owner/repo", page)

        self.assertEqual([pr["number"] for pr in prs], [1, 2])

    def test_loads_only_a_prior_default_branch_automation_snapshot(self):
        snapshot = {
            "version": 1,
            "prs": {
                "1": {
                    "base_ref": "master",
                    "base_sha": "b" * 40,
                    "head_ref": "feature",
                    "head_sha": "a" * 40,
                },
            },
        }
        archive = BytesIO()
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("state.json", json.dumps(snapshot))
        runs = [{
            "workflow_runs": [
                {
                    "id": 11,
                    "run_attempt": 1,
                    "updated_at": "2026-12-25T10:00:00Z",
                    "path": ".github/workflows/auto-rebase.yml@refs/heads/master",
                    "head_branch": "master",
                    "head_repository": {"full_name": "owner/repo"},
                    "event": "schedule",
                },
                {
                    "id": 12,
                    "run_attempt": 1,
                    "updated_at": "2026-12-25T11:00:00Z",
                    "path": ".github/workflows/auto-rebase.yml@refs/heads/feature",
                    "head_branch": "feature",
                    "head_repository": {"full_name": "owner/repo"},
                    "event": "workflow_dispatch",
                },
            ],
        }]
        artifacts = [{
            "artifacts": [{
                "name": "auto-rebase-state-11-1",
                "id": 99,
                "expired": False,
                "size_in_bytes": len(archive.getvalue()),
            }],
        }]

        with mock.patch.object(
            AUTOMATION,
            "api",
            side_effect=[runs, artifacts, archive.getvalue()],
        ) as request:
            state = AUTOMATION.load_state("owner/repo", "master", 10)

        self.assertEqual(state, snapshot["prs"])
        self.assertEqual(request.call_count, 3)

    def test_stack_is_ordered_parent_first_and_cycles_fail_closed(self):
        prs = [
            {"number": 3, "head_ref": "child", "base_ref": "parent"},
            {"number": 1, "head_ref": "parent", "base_ref": "master"},
            {"number": 2, "head_ref": "other", "base_ref": "master"},
        ]

        ordered, blocked = AUTOMATION.order_prs(prs)

        self.assertEqual([pr["number"] for pr in ordered], [1, 3, 2])
        self.assertEqual(blocked, set())
        cyclic, blocked = AUTOMATION.order_prs([
            {"number": 4, "head_ref": "a", "base_ref": "b"},
            {"number": 5, "head_ref": "b", "base_ref": "a"},
        ])
        self.assertEqual(cyclic, [])
        self.assertEqual(blocked, {4, 5})


class AutoRebaseGitTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="auto-rebase-tests-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "checkout"
        self.root.mkdir()
        self.env = {
            **os.environ,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "Auto rebase test",
            "GIT_AUTHOR_EMAIL": "auto-rebase@example.invalid",
            "GIT_COMMITTER_NAME": "Auto rebase test",
            "GIT_COMMITTER_EMAIL": "auto-rebase@example.invalid",
            "GIT_TERMINAL_PROMPT": "0",
        }
        self.git("init", "--quiet", "--initial-branch=master")
        self.git("config", "user.name", "Auto rebase test")
        self.git("config", "user.email", "auto-rebase@example.invalid")
        self.write("base.txt", "base\n")
        self.base = self.commit("Base")
        self.git("switch", "--quiet", "--create", "feature")
        self.write("feature.txt", "feature\n")
        self.head = self.commit("Feature")
        self.git("switch", "--quiet", "master")
        self.write("parent.txt", "parent\n")
        self.new_base = self.commit("Advanced base")
        self.remote = Path(temporary.name) / "remote.git"
        subprocess.run(["git", "init", "--bare", "--quiet", str(self.remote)], check=True)
        self.git("remote", "add", "origin", str(self.remote))
        self.git("push", "--quiet", "--all", "origin")

    def git(self, *args: str, check: bool = True) -> str:
        result = subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgSign=false", *args],
            cwd=self.root,
            env=self.env,
            text=True,
            capture_output=True,
            check=check,
        )
        return result.stdout.strip()

    def write(self, name: str, content: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def reconcile(
        self,
    ) -> tuple[list[str], bool, dict[str, dict[str, str]]]:
        pr = {
            "number": 1,
            "base_ref": "master",
            "base_sha": self.new_base,
            "head_ref": "feature",
            "head_sha": self.head,
        }
        state = {
            "1": {
                "base_ref": "master",
                "base_sha": self.base,
                "head_ref": "feature",
                "head_sha": self.head,
            },
        }
        state_path = self.root / "runner-temp/auto-rebase/state.json"
        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(AUTOMATION, "assert_live_pr"):
            messages, failed = AUTOMATION.reconcile(
                self.root,
                "owner/repo",
                [pr],
                state,
                state_path,
            )
        stored = json.loads(state_path.read_text(encoding="utf-8"))["prs"]
        return messages, failed, stored

    def test_replays_only_linear_feature_commits_onto_the_new_base(self):
        new_head = AUTOMATION.rebase_branch(
            self.root, self.base, self.new_base, self.head,
        )

        self.assertEqual(self.git("rev-parse", f"{new_head}^"), self.new_base)
        self.assertEqual(self.git("show", f"{new_head}:feature.txt"), "feature")
        self.assertEqual(self.git("show", f"{new_head}:parent.txt"), "parent")

    def fresh_runner(self) -> Path:
        runner = self.root.parent / "runner"
        runner.mkdir()
        AUTOMATION.git(runner, "init", "--quiet")
        AUTOMATION.git(runner, "config", "user.name", "Auto rebase test")
        AUTOMATION.git(runner, "config", "user.email", "auto-rebase@example.invalid")
        AUTOMATION.git(runner, "remote", "add", "origin", str(self.remote))
        AUTOMATION.git(
            runner, "fetch", "--no-tags", "origin",
            "+refs/heads/*:refs/remotes/origin/*",
        )
        return runner

    def test_reconciles_multiple_prs_from_fresh_workflow_repository(self):
        self.git("switch", "--quiet", "--create", "feature-two", self.base)
        self.write("second.txt", "second feature\n")
        second_head = self.commit("Second feature")
        self.git("push", "--quiet", "origin", "feature-two")
        runner = self.fresh_runner()
        prs = [
            {"number": number, "base_ref": "master", "base_sha": self.new_base,
             "head_ref": branch, "head_sha": head}
            for number, branch, head in (
                (1, "feature", self.head), (2, "feature-two", second_head),
            )
        ]
        state = {
            str(pr["number"]): {
                "base_ref": "master", "base_sha": self.base,
                "head_ref": pr["head_ref"], "head_sha": pr["head_sha"],
            }
            for pr in prs
        }

        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(AUTOMATION, "assert_live_pr"):
            messages, failed = AUTOMATION.reconcile(
                runner, "owner/repo", prs, state,
                self.root.parent / "state.json",
            )

        self.assertFalse(failed)
        self.assertEqual(messages, ["PR #1: rebased", "PR #2: rebased"])
        for branch in ("feature", "feature-two"):
            new_head = AUTOMATION.observed(runner, branch)
            self.assertEqual(
                AUTOMATION.git(runner, "rev-parse", f"{new_head}^").stdout.strip(),
                self.new_base,
            )

    def test_failed_detached_checkout_does_not_overwrite_or_push(self):
        runner = self.fresh_runner()
        untracked = runner / "feature.txt"
        untracked.write_text("untracked work\n", encoding="utf-8")
        pr = {
            "number": 1, "base_ref": "master", "base_sha": self.new_base,
            "head_ref": "feature", "head_sha": self.head,
        }
        state = {
            "1": {
                "base_ref": "master", "base_sha": self.base,
                "head_ref": "feature", "head_sha": self.head,
            },
        }
        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(AUTOMATION, "assert_live_pr") as live_check:
            messages, failed = AUTOMATION.reconcile(
                runner, "owner/repo", [pr], state,
                self.root.parent / "state.json",
            )

        self.assertTrue(failed)
        self.assertIn("Unable to prepare detached checkout", messages[0])
        self.assertEqual(untracked.read_text(encoding="utf-8"), "untracked work\n")
        self.assertEqual(AUTOMATION.observed(runner, "feature"), self.head)
        live_check.assert_not_called()

    def test_merge_commit_history_is_not_automatically_replayed(self):
        merge = self.git(
            "commit-tree", self.git("rev-parse", f"{self.head}^{{tree}}"),
            "-p", self.head, "-p", self.base, "-m", "Merge fixture",
        )

        with self.assertRaisesRegex(AUTOMATION.RebaseError, "merge commits"):
            AUTOMATION.rebase_branch(self.root, self.base, self.new_base, merge)

    def test_saved_base_boundary_must_be_a_verified_ancestor(self):
        snapshot = {
            "head_ref": "feature",
            "base_ref": "master",
            "base_sha": self.base,
            "head_sha": self.head,
        }
        def is_ancestor(parent: str, child: str) -> bool:
            result = subprocess.run(
                ["git", "merge-base", "--is-ancestor", parent, child],
                cwd=self.root,
                env=self.env,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertIn(result.returncode, (0, 1), result.stderr)
            return result.returncode == 0

        self.assertEqual(
            AUTOMATION.saved_boundary(
                {"head_ref": "feature", "base_ref": "master"},
                snapshot,
                self.head,
                is_ancestor,
                self.new_base,
            ),
            self.base,
        )
        self.assertIsNone(AUTOMATION.saved_boundary(
            {"head_ref": "other", "base_ref": "master"},
            snapshot,
            self.head,
            is_ancestor,
            self.new_base,
        ))
        self.assertIsNone(AUTOMATION.saved_boundary(
            {"head_ref": "feature", "base_ref": "master"},
            snapshot,
            self.new_base,
            is_ancestor,
            self.new_base,
        ))

    def test_unlabeled_pr_is_rebased_and_pushed_to_its_new_base(self):
        messages, failed, state = self.reconcile()
        new_head = AUTOMATION.observed(self.root, "feature")

        self.assertFalse(failed)
        self.assertEqual(messages, ["PR #1: rebased"])
        self.assertNotEqual(new_head, self.head)
        self.assertEqual(self.git("rev-parse", f"{new_head}^"), self.new_base)
        self.assertEqual(self.git("show", f"{new_head}:feature.txt"), "feature")
        self.assertEqual(state["1"]["head_sha"], new_head)

    def test_live_pr_identity_is_rechecked_without_a_label_requirement(self):
        pr = {
            "number": 1,
            "head_ref": "feature",
            "base_ref": "master",
        }
        live_pr = {
            "state": "open",
            "head": {
                "repo": {"full_name": "owner/repo"},
                "ref": "feature",
                "sha": self.head,
            },
            "base": {
                "repo": {"full_name": "owner/repo"},
                "ref": "master",
            },
            "labels": [],
        }

        with mock.patch.object(AUTOMATION, "api", return_value=live_pr):
            AUTOMATION.assert_live_pr("owner/repo", pr, self.head)

    def test_missing_snapshot_skips_stack_but_rebases_independent_pr(self):
        self.git("switch", "--quiet", "--create", "child", self.head)
        self.write("child.txt", "child\n")
        child_head = self.commit("Child")
        self.git("switch", "--quiet", "--create", "independent", self.base)
        self.write("independent.txt", "independent\n")
        independent_head = self.commit("Independent")
        self.git("push", "--quiet", "origin", "child", "independent")
        prs = [
            {"number": 2, "base_ref": "feature", "base_sha": self.head,
             "head_ref": "child", "head_sha": child_head},
            {"number": 3, "base_ref": "master", "base_sha": self.new_base,
             "head_ref": "independent", "head_sha": independent_head},
            {"number": 1, "base_ref": "master", "base_sha": self.new_base,
             "head_ref": "feature", "head_sha": self.head},
        ]
        state = {
            "3": {
                "base_ref": "master", "base_sha": self.base,
                "head_ref": "independent", "head_sha": independent_head,
            },
        }
        reports = []
        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(AUTOMATION, "assert_live_pr"):
            messages, failed = AUTOMATION.reconcile(
                self.root, "owner/repo", prs, state,
                self.root / "runner-temp/auto-rebase/state.json",
                lambda message, level: reports.append((message, level)),
            )

        self.assertFalse(failed)
        self.assertTrue(any("PR #1: skipped" in message
                            and "no trusted previous base snapshot" in message
                            and "manual action required" in message
                            for message in messages))
        self.assertIn(
            "PR #2: skipped because its parent was not updated; manual action required",
            messages,
        )
        self.assertIn("PR #3: rebased", messages)
        self.assertTrue(any("PR #1: skipped" in message and level == "warning"
                            for message, level in reports))
        self.assertTrue(any("PR #2: skipped" in message and level == "warning"
                            for message, level in reports))
        self.assertIn(("PR #3: rebased", None), reports)
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)
        self.assertEqual(AUTOMATION.observed(self.root, "child"), child_head)
        self.assertNotEqual(AUTOMATION.observed(self.root, "independent"), independent_head)

    def test_rewritten_branch_is_reported_without_rewriting_or_failing(self):
        self.git("switch", "--quiet", "feature")
        self.git("commit", "--quiet", "--amend", "-m", "Rewritten feature")
        rewritten_head = self.git("rev-parse", "HEAD")
        self.git("push", "--quiet", "--force", "origin", "feature")
        pr = {
            "number": 1, "base_ref": "master", "base_sha": self.new_base,
            "head_ref": "feature", "head_sha": rewritten_head,
        }
        state = {
            "1": {
                "base_ref": "master", "base_sha": self.base,
                "head_ref": "feature", "head_sha": self.head,
            },
        }
        reports = []

        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(AUTOMATION, "assert_live_pr"):
            _, failed = AUTOMATION.reconcile(
                self.root, "owner/repo", [pr], state,
                self.root / "runner-temp/auto-rebase/state.json",
                lambda message, level: reports.append((message, level)),
            )

        self.assertFalse(failed)
        self.assertEqual(reports, [(
            "PR #1: skipped: previous base boundary cannot be verified; "
            "manual action required",
            "warning",
        )])
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), rewritten_head)

    def test_signed_history_is_reported_without_rewriting_or_failing(self):
        real_git = AUTOMATION.git

        def signed_git(repo, *args, **kwargs):
            result = real_git(repo, *args, **kwargs)
            if args[:2] == ("cat-file", "commit"):
                return subprocess.CompletedProcess(
                    result.args, result.returncode,
                    result.stdout.replace("\n\n", "\ngpgsig fixture\n\n", 1),
                    result.stderr,
                )
            return result

        with mock.patch.object(AUTOMATION, "git", side_effect=signed_git):
            messages, failed, _ = self.reconcile()

        self.assertFalse(failed)
        self.assertTrue(any("signed commits" in message
                            and "manual action required" in message
                            for message in messages))
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)

    def test_real_error_still_fails_when_another_pr_is_safely_skipped(self):
        self.git("switch", "--quiet", "--create", "independent", self.base)
        self.write("independent.txt", "independent\n")
        independent_head = self.commit("Independent")
        self.git("push", "--quiet", "origin", "independent")
        prs = [
            {"number": 1, "base_ref": "master", "base_sha": self.new_base,
             "head_ref": "feature", "head_sha": self.head},
            {"number": 2, "base_ref": "master", "base_sha": self.new_base,
             "head_ref": "independent", "head_sha": independent_head},
        ]
        state = {
            "2": {
                "base_ref": "master", "base_sha": self.base,
                "head_ref": "independent", "head_sha": independent_head,
            },
        }
        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(AUTOMATION, "rebase_branch",
                               side_effect=AUTOMATION.RebaseError("rebase failed")):
            messages, failed = AUTOMATION.reconcile(
                self.root, "owner/repo", prs, state,
                self.root / "runner-temp/auto-rebase/state.json",
            )

        self.assertTrue(failed)
        self.assertTrue(any("no trusted previous base snapshot" in message
                            for message in messages))
        self.assertIn("PR #2: skipped: rebase failed", messages)
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)
        self.assertEqual(AUTOMATION.observed(self.root, "independent"), independent_head)

    def test_failed_parent_keeps_its_child_blocked(self):
        self.git("switch", "--quiet", "--create", "child", self.head)
        self.write("child.txt", "child\n")
        child_head = self.commit("Child")
        self.git("push", "--quiet", "origin", "child")
        prs = [
            {"number": 1, "base_ref": "master", "base_sha": self.new_base,
             "head_ref": "feature", "head_sha": self.head},
            {"number": 2, "base_ref": "feature", "base_sha": self.head,
             "head_ref": "child", "head_sha": child_head},
        ]
        state = {
            "1": {
                "base_ref": "master", "base_sha": self.base,
                "head_ref": "feature", "head_sha": self.head,
            },
        }
        with mock.patch.object(AUTOMATION, "protected", return_value=True):
            messages, failed = AUTOMATION.reconcile(
                self.root, "owner/repo", prs, state,
                self.root / "runner-temp/auto-rebase/state.json",
            )

        self.assertTrue(failed)
        self.assertTrue(any("protected" in message for message in messages))
        self.assertIn("PR #2: skipped because its parent was not updated", messages)
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)
        self.assertEqual(AUTOMATION.observed(self.root, "child"), child_head)

    def run_main(self, state: dict[str, Any]) -> tuple[int, str, str]:
        summary = self.root.parent / "summary.md"
        environment = {
            "GITHUB_ACTIONS": "true", "EXECUTION_ENV": "ci",
            "GITHUB_REPOSITORY": "owner/repo", "REBASE_TOKEN": "fixture",
            "DEFAULT_BRANCH": "master", "GITHUB_RUN_ID": "1",
            "RUNNER_TEMP": str(self.root.parent), "GITHUB_STEP_SUMMARY": str(summary),
        }
        real_git = AUTOMATION.git

        def local_remote(repo, *args, **kwargs):
            if args[:3] == ("remote", "add", "origin"):
                args = ("remote", "add", "origin", str(self.remote))
            return real_git(repo, *args, **kwargs)

        output = StringIO()
        with mock.patch.dict(os.environ, environment), \
             mock.patch.object(AUTOMATION, "GIT_AUTH", None), \
             mock.patch.object(AUTOMATION, "load_state", return_value=state), \
             mock.patch.object(AUTOMATION, "api", return_value=[[
                 pull_request(1, "feature", "master", head_sha=self.head),
             ]]), \
             mock.patch.object(AUTOMATION, "git", side_effect=local_remote), \
             mock.patch("sys.stdout", output):
            result = AUTOMATION.main()

        return result, summary.read_text(encoding="utf-8"), output.getvalue()

    def test_main_writes_skip_summary_and_github_warning(self):
        result, summary, output = self.run_main({})

        self.assertEqual(result, 0)
        self.assertIn("no trusted previous base snapshot", summary)
        self.assertIn("manual action required", summary)
        self.assertIn("::warning::PR #1: skipped:", output)
        self.assertNotIn("::error::", output)
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)

    def test_main_logs_the_reason_of_a_failure_as_github_error(self):
        state = {
            "1": {
                "base_ref": "master", "base_sha": self.base,
                "head_ref": "feature", "head_sha": self.head,
            },
        }

        with mock.patch.object(AUTOMATION, "protected", return_value=True):
            result, summary, output = self.run_main(state)

        self.assertEqual(result, 1)
        self.assertIn("* PR #1: skipped: head branch is protected", summary)
        self.assertIn("::error::PR #1: skipped: head branch is protected", output)
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)

    def test_protected_head_is_never_pushed(self):
        pr = {
            "number": 1,
            "base_ref": "master",
            "base_sha": self.new_base,
            "head_ref": "feature",
            "head_sha": self.head,
        }
        state = {
            "1": {
                "base_ref": "master",
                "base_sha": self.base,
                "head_ref": "feature",
                "head_sha": self.head,
            },
        }
        with mock.patch.object(AUTOMATION, "protected", return_value=True):
            messages, failed = AUTOMATION.reconcile(
                self.root,
                "owner/repo",
                [pr],
                state,
                self.root / "runner-temp/auto-rebase/state.json",
            )

        self.assertTrue(failed)
        self.assertIn("protected", messages[0])
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)

    def test_conflict_aborts_without_publishing_a_partial_rebase(self):
        self.git("switch", "--quiet", "master")
        self.write("feature.txt", "conflicting base\n")
        newer_base = self.commit("Conflicting base")
        self.git("push", "--quiet", "origin", "master")
        pr = {
            "number": 1,
            "base_ref": "master",
            "base_sha": newer_base,
            "head_ref": "feature",
            "head_sha": self.head,
        }
        state = {
            "1": {
                "base_ref": "master",
                "base_sha": self.base,
                "head_ref": "feature",
                "head_sha": self.head,
            },
        }
        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(AUTOMATION, "assert_live_pr"):
            messages, failed = AUTOMATION.reconcile(
                self.root,
                "owner/repo",
                [pr],
                state,
                self.root / "runner-temp/auto-rebase/state.json",
            )

        self.assertTrue(failed)
        self.assertIn("manual conflict resolution", messages[0])
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)
        self.assertFalse((self.root / ".git/rebase-merge").exists())
        self.assertFalse((self.root / ".git/rebase-apply").exists())


if __name__ == "__main__":
    unittest.main()
