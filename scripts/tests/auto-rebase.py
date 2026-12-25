#!/usr/bin/env python3

import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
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

    def test_only_same_repository_prs_are_tracked_and_label_controls_opt_in(self):
        page = [[
            pull_request(1, "opted-in", "master", labels=["auto-rebase"]),
            pull_request(2, "not-opted-in", "master"),
            pull_request(3, "fork", "master", head_repository="contributor/repo"),
            pull_request(4, "foreign-base", "master", base_repository="other/repo"),
        ]]

        prs = AUTOMATION.normalize_prs("owner/repo", page, "auto-rebase")

        self.assertEqual([pr["number"] for pr in prs], [1, 2])
        self.assertTrue(prs[0]["opted_in"])
        self.assertFalse(prs[1]["opted_in"])

    def test_label_match_is_exact_and_case_sensitive(self):
        page = [[pull_request(1, "feature", "master", labels=["Auto-Rebase"])]]

        prs = AUTOMATION.normalize_prs("owner/repo", page, "auto-rebase")

        self.assertFalse(prs[0]["opted_in"])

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
        self.root = Path(temporary.name)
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
        self.remote = self.root / "remote.git"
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
        *,
        opted_in: bool,
    ) -> tuple[list[str], bool, dict[str, dict[str, str]]]:
        pr = {
            "number": 1,
            "base_ref": "master",
            "base_sha": self.new_base,
            "head_ref": "feature",
            "head_sha": self.head,
            "opted_in": opted_in,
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
                "auto-rebase",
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

    def test_unlabeled_pr_is_never_rebased_or_pushed(self):
        messages, failed, state = self.reconcile(opted_in=False)

        self.assertEqual(messages, [])
        self.assertFalse(failed)
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)
        self.assertEqual(state["1"]["base_sha"], self.base)

    def test_opted_in_pr_is_rebased_and_pushed_to_its_new_base(self):
        messages, failed, state = self.reconcile(opted_in=True)
        new_head = AUTOMATION.observed(self.root, "feature")

        self.assertFalse(failed)
        self.assertEqual(messages, ["PR #1: rebased"])
        self.assertNotEqual(new_head, self.head)
        self.assertEqual(self.git("rev-parse", f"{new_head}^"), self.new_base)
        self.assertEqual(self.git("show", f"{new_head}:feature.txt"), "feature")
        self.assertEqual(state["1"]["head_sha"], new_head)

    def test_removed_opt_in_label_prevents_publication(self):
        with mock.patch.object(AUTOMATION, "protected", return_value=False), \
             mock.patch.object(
                 AUTOMATION,
                 "assert_live_pr",
                 side_effect=AUTOMATION.RebaseError("opt-in label changed"),
             ):
            messages, failed = AUTOMATION.reconcile(
                self.root,
                "owner/repo",
                [{
                    "number": 1,
                    "base_ref": "master",
                    "base_sha": self.new_base,
                    "head_ref": "feature",
                    "head_sha": self.head,
                    "opted_in": True,
                }],
                {
                    "1": {
                        "base_ref": "master",
                        "base_sha": self.base,
                        "head_ref": "feature",
                        "head_sha": self.head,
                    },
                },
                self.root / "runner-temp/auto-rebase/state.json",
                "auto-rebase",
            )

        self.assertTrue(failed)
        self.assertIn("opt-in label changed", messages[0])
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)

    def test_protected_head_is_never_pushed(self):
        pr = {
            "number": 1,
            "base_ref": "master",
            "base_sha": self.new_base,
            "head_ref": "feature",
            "head_sha": self.head,
            "opted_in": True,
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
                "auto-rebase",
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
            "opted_in": True,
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
                "auto-rebase",
            )

        self.assertTrue(failed)
        self.assertIn("manual conflict resolution", messages[0])
        self.assertEqual(AUTOMATION.observed(self.root, "feature"), self.head)
        self.assertFalse((self.root / ".git/rebase-merge").exists())
        self.assertFalse((self.root / ".git/rebase-apply").exists())


if __name__ == "__main__":
    unittest.main()
