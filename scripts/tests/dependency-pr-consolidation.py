#!/usr/bin/env python3
"""
Dependabot Pull Request Consolidation Tests

Usage:
  make test-dependency-pr-consolidation

Details:
  Tests scripts/dependency-pr-consolidation.py with made-up pull requests and
  alerts, and with temporary Git repositories. Does not contact GitHub.

Callers:
  Makefile targets test-dependency-pr-consolidation and test-scripts.
"""

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "dependency_pr_consolidation",
    ROOT / "scripts/dependency-pr-consolidation.py",
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load the consolidation helper")
consolidation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(consolidation)


def check_run(name, conclusion="SUCCESS", status="COMPLETED"):
    return {
        "__typename": "CheckRun",
        "name": name,
        "status": status,
        "conclusion": conclusion,
    }


def status_context(context, state="SUCCESS"):
    return {"__typename": "StatusContext", "context": context, "state": state}


def pull(number, sha, checks=None):
    return {
        "number": number,
        "head_sha": sha,
        "title": f"Chore(deps): Bump package-{number} from 1.0.0 to 1.1.0",
        "url": f"https://github.com/example/project/pull/{number}",
        "updates": [{"package": f"package-{number}", "from": "1.0.0", "to": "1.1.0"}],
        "checks": checks or [
            check_run("dependency-review"),
            check_run("Run unit tests"),
            status_context("security/snyk"),
        ],
    }


class DependencyPrConsolidationTests(unittest.TestCase):
    def test_extracts_single_and_grouped_dependabot_updates(self):
        single = consolidation.parse_updates(
            "Chore(deps): Bump probe-image-size from 7.4.0 to 7.5.0",
            "",
        )
        self.assertEqual(single, [{
            "package": "probe-image-size",
            "from": "7.4.0",
            "to": "7.5.0",
        }])

        grouped = consolidation.parse_updates(
            "Chore(deps): Bump npm dependencies",
            "| Package | From | To |\n"
            "| --- | --- | --- |\n"
            "| [@scope/pkg](https://example.test) | `1.2.0` | `1.3.0` |",
        )
        self.assertEqual(grouped, [{
            "package": "@scope/pkg",
            "from": "1.2.0",
            "to": "1.3.0",
        }])

    def test_requires_dependency_review_and_every_named_check_to_pass(self):
        self.assertIsNone(consolidation.check_failure_reason({
            "statusCheckRollup": [
                check_run("dependency-review"),
                check_run("Run unit tests"),
                status_context("security/snyk"),
            ],
        }))
        self.assertIn(
            "dependency-review result is unavailable",
            consolidation.check_failure_reason({
                "statusCheckRollup": [check_run("Run unit tests")],
            }),
        )
        self.assertIn(
            "Lint application code: FAILURE",
            consolidation.check_failure_reason({
                "statusCheckRollup": [
                    check_run("dependency-review"),
                    check_run("Lint application code", "FAILURE"),
                ],
            }),
        )
        self.assertIn(
            "Run unit tests: IN_PROGRESS",
            consolidation.check_failure_reason({
                "statusCheckRollup": [
                    check_run("dependency-review"),
                    check_run("Run unit tests", status="IN_PROGRESS"),
                ],
            }),
        )

    def test_matches_open_alerts_to_proposed_package_updates(self):
        alerts = [
            {
                "package": "cross-spawn",
                "ghsa": "GHSA-ghv9-86vm-4v8m",
                "severity": "critical",
                "patched_version": "7.1.0",
            },
            {
                "package": "unrelated",
                "ghsa": "GHSA-2345-6789-cfgh",
                "severity": "low",
                "patched_version": None,
            },
        ]
        matched = consolidation.summarize_alerts(
            [{"package": "cross-spawn", "from": "7.0.6", "to": "7.1.2"}],
            alerts,
        )
        self.assertEqual(len(matched), 1)
        self.assertIn("CRITICAL GHSA-ghv9-86vm-4v8m", consolidation.alert_description(matched))
        self.assertIn("patched in 7.1.0", consolidation.alert_description(matched))

    def test_reads_alerts_from_all_cursor_paginated_api_pages(self):
        source_alert = {
            "dependency": {"package": {"name": "cross-spawn"}},
            "security_advisory": {
                "ghsa_id": "GHSA-ghv9-86vm-4v8m",
                "severity": "high",
            },
            "security_vulnerability": {
                "first_patched_version": {"identifier": "7.1.0"},
            },
        }
        output = "\n".join(
            json.dumps(source_alert)
            for _ in range(2)
        )
        with patch.object(
            consolidation,
            "command",
            return_value=SimpleNamespace(stdout=output),
        ) as command_mock:
            alerts = consolidation.list_dependabot_alerts(
                "example/project",
                "alerts-token",
            )

        self.assertEqual(len(alerts), 2)
        self.assertEqual(alerts[0]["package"], "cross-spawn")
        command_mock.assert_called_once_with([
            "gh",
            "api",
            "--paginate",
            "--jq",
            ".[] | @json",
            "repos/example/project/dependabot/alerts?state=open&per_page=100",
        ], env={"GH_TOKEN": "alerts-token"})

    def test_report_uses_template_and_lists_excluded_source_reason(self):
        template = (ROOT / ".github/pull_request_template.md").read_text(
            encoding="utf-8",
        )
        included = [pull(42, "a" * 40)]
        excluded = [(pull(17, "b" * 40), "dependency-review result is unavailable")]
        body = consolidation.render_pr_body(template, included, excluded, [])
        self.assertIn("# Summary", body)
        self.assertIn("## Source PR review", body)
        self.assertIn("## Validation", body)
        self.assertIn("## Repository architecture checklist", body)
        self.assertIn("[#42]", body)
        self.assertIn("[#17]", body)
        self.assertIn("dependency-review result is unavailable", body)
        self.assertNotIn("Describe the change", body)

    def test_combines_clean_changes_and_excludes_conflicting_source_pr(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repository = root / "repo"
            remote = root / "remote.git"
            repository.mkdir()
            subprocess.run(
                ["git", "init", "-b", "master"],
                cwd=repository,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.git(repository, "config", "user.name", "Test")
            self.git(repository, "config", "user.email", "test@example.com")
            (repository / "base.txt").write_text("base\n", encoding="utf-8")
            self.git(repository, "add", "base.txt")
            self.git(repository, "commit", "-m", "base")
            self.git(repository, "remote", "add", "origin", str(remote))
            self.git(repository, "push", "origin", "master")
            base_sha = self.git(repository, "rev-parse", "HEAD")

            first_sha = self.create_source_pr(repository, 101, "first.txt", "first\n")
            second_sha = self.create_source_pr(repository, 102, "second.txt", "second\n")
            empty_sha = self.create_empty_source_pr(repository, 103)
            self.git(repository, "switch", "master")
            candidates = [
                pull(101, first_sha),
                pull(102, second_sha),
                pull(103, empty_sha),
            ]
            self.active_candidates = {item["number"]: item for item in candidates}

            with patch.object(
                consolidation,
                "json_command",
                side_effect=self.fresh_pr_metadata,
            ):
                included, excluded, has_changes = consolidation.merge_candidates(
                    "example/project",
                    "master",
                    candidates,
                    [],
                    cwd=repository,
                )

            self.assertEqual([item["number"] for item in included], [101, 102])
            self.assertEqual([item[0]["number"] for item in excluded], [103])
            self.assertIn("already included", excluded[0][1])
            self.assertTrue(has_changes)
            self.assertEqual(self.git(repository, "branch", "--show-current"), "master")
            self.assertEqual(self.git(repository, "rev-parse", "refs/remotes/origin/master"), base_sha)
            self.assertTrue((repository / "first.txt").is_file())
            self.assertTrue((repository / "second.txt").is_file())

    def test_conflict_is_reported_and_does_not_discard_prior_candidate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repository = root / "repo"
            remote = root / "remote.git"
            repository.mkdir()
            subprocess.run(
                ["git", "init", "-b", "master"],
                cwd=repository,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                ["git", "init", "--bare", str(remote)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.git(repository, "config", "user.name", "Test")
            self.git(repository, "config", "user.email", "test@example.com")
            (repository / "dependency.txt").write_text("1.0.0\n", encoding="utf-8")
            self.git(repository, "add", "dependency.txt")
            self.git(repository, "commit", "-m", "base")
            self.git(repository, "remote", "add", "origin", str(remote))
            self.git(repository, "push", "origin", "master")

            first_sha = self.create_source_pr(
                repository, 201, "dependency.txt", "1.1.0\n",
            )
            second_sha = self.create_source_pr(
                repository, 202, "dependency.txt", "1.2.0\n",
            )
            self.git(repository, "switch", "master")
            candidates = [pull(201, first_sha), pull(202, second_sha)]
            self.active_candidates = {item["number"]: item for item in candidates}

            with patch.object(
                consolidation,
                "json_command",
                side_effect=self.fresh_pr_metadata,
            ):
                included, excluded, has_changes = consolidation.merge_candidates(
                    "example/project",
                    "master",
                    candidates,
                    [],
                    cwd=repository,
                )

            self.assertEqual([item["number"] for item in included], [201])
            self.assertEqual([item[0]["number"] for item in excluded], [202])
            self.assertIn("merge conflict", excluded[0][1])
            self.assertTrue(has_changes)
            self.assertEqual(
                (repository / "dependency.txt").read_text(encoding="utf-8"),
                "1.1.0\n",
            )
            self.assertEqual(
                self.git(repository, "status", "--porcelain"),
                "",
            )

    def test_workflow_is_scheduled_manual_default_branch_and_write_scoped(self):
        workflow = (ROOT / ".github/workflows/dependency-pr-consolidation.yml").read_text(
            encoding="utf-8",
        )
        self.assertIn("schedule:", workflow)
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("DEFAULT_REF: refs/heads/${{ github.event.repository.default_branch }}", workflow)
        self.assertIn("persist-credentials: false", workflow)
        permission_block = workflow.split("permissions:", 1)[1].split("concurrency:", 1)[0]
        self.assertIn("contents: read", permission_block)
        self.assertNotIn("contents: write", permission_block)
        self.assertNotIn("security-events: read", permission_block)
        self.assertIn("permission-vulnerability-alerts: read", workflow)
        self.assertNotIn("permission-security-events: read", workflow)
        self.assertIn(
            "DEPENDABOT_ALERTS_TOKEN: ${{ steps.report-token.outputs.token }}",
            workflow,
        )
        self.assertIn("permission-contents: write", workflow)
        self.assertIn("permission-pull-requests: write", workflow)
        self.assertIn("permission-workflows: write", workflow)
        self.assertIn("vars.DOCKER_IMAGE_UPDATE_APP_CLIENT_ID", workflow)
        self.assertIn("secrets.DOCKER_IMAGE_UPDATE_APP_PRIVATE_KEY", workflow)
        self.assertIn("gh auth setup-git", workflow)
        self.assertNotIn("pull_request_target:", workflow)
        report_token_step = workflow.split(
            "- name: Create read-only security report token",
            1,
        )[1].split("- name: Review and combine eligible source PRs", 1)[0]
        self.assertNotIn("permission-contents: write", report_token_step)
        self.assertNotIn("permission-pull-requests: write", report_token_step)
        self.assertNotIn("permission-workflows: write", report_token_step)

    def fresh_pr_metadata(self, arguments):
        number = int(arguments[3])
        pull = self.active_candidates[number]
        return {
            "state": "OPEN",
            "baseRefName": "master",
            "headRefOid": pull["head_sha"],
            "statusCheckRollup": pull["checks"],
        }

    def create_source_pr(self, repository, number, path, content):
        branch = f"source-{number}"
        self.git(repository, "switch", "-c", branch, "master")
        (repository / path).write_text(content, encoding="utf-8")
        self.git(repository, "add", path)
        self.git(repository, "commit", "-m", f"update {number}")
        sha = self.git(repository, "rev-parse", "HEAD")
        self.git(repository, "push", "origin", f"HEAD:refs/pull/{number}/head")
        return sha

    def create_empty_source_pr(self, repository, number):
        branch = f"source-{number}"
        self.git(repository, "switch", "-c", branch, "master")
        self.git(repository, "commit", "--allow-empty", "-m", f"empty {number}")
        sha = self.git(repository, "rev-parse", "HEAD")
        self.git(repository, "push", "origin", f"HEAD:refs/pull/{number}/head")
        return sha

    @staticmethod
    def git(repository, *arguments):
        result = subprocess.run(
            ["git", *arguments],
            cwd=repository,
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()


if __name__ == "__main__":
    unittest.main()
