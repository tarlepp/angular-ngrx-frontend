#!/usr/bin/env python3
"""
Dependabot Pull Request Status Tests

Usage:
  make test-dependabot-pr-status

Details:
  Tests scripts/dependabot-pr-status.py through its Make target. GitHub CLI is
  replaced with a stub, so the network is not used.

Callers:
  Makefile targets test-dependabot-pr-status and test-scripts.
"""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


def pull_request(number, state):
    return {
        "number": number,
        "author": {"login": "app/dependabot", "is_bot": True},
        "mergeStateStatus": state,
        "url": f"https://github.com/example/project/pull/{number}",
    }


class DependabotPrStatusTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.log = root / "calls.json"
        self.fixture = root / "response.json"
        gh = root / "gh"
        gh.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, pathlib, sys\n"
            "pathlib.Path(os.environ['TEST_LOG']).write_text(json.dumps(sys.argv[1:]))\n"
            "print(pathlib.Path(os.environ['TEST_OUTPUT_PATH']).read_text())\n"
            "sys.exit(int(os.environ.get('TEST_EXIT', '0')))\n",
            encoding="utf-8",
        )
        gh.chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": f"{root}{os.pathsep}{os.environ['PATH']}",
            "GH_REPO": "example/project",
            "GH_TOKEN": "fixture-token",
            "TEST_LOG": str(self.log),
            "TEST_OUTPUT_PATH": str(self.fixture),
        }

    def report(self, output="[]", **env):
        self.fixture.write_text(output, encoding="utf-8")
        return subprocess.run(
            ["make", "--no-print-directory", "dependabot-pr-status"],
            cwd=ROOT,
            env={**self.env, **env},
            text=True,
            capture_output=True,
            check=False,
        )

    def test_lists_open_bot_prs_and_github_merge_states(self):
        result = self.report(json.dumps([
            pull_request(42, "BEHIND"),
            pull_request(17, "BLOCKED"),
            pull_request(3, "UNKNOWN"),
        ]))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("3 open Dependabot pull requests", result.stdout)
        for number, state in ((42, "BEHIND"), (17, "BLOCKED"), (3, "UNKNOWN")):
            self.assertIn(f"[#{number}](https://github.com/example/project/pull/{number})",
                          result.stdout)
            self.assertIn(state, result.stdout)
        self.assertIn("snapshot", result.stdout.lower())
        arguments = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertEqual(arguments, [
            "pr", "list", "--repo", "example/project", "--state", "open",
            "--author", "app/dependabot", "--limit", "1000",
            "--json", "number,author,mergeStateStatus,url",
        ])
        self.assertNotIn("fixture-token", arguments)

    def test_empty_result_is_reported(self):
        result = self.report()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 open Dependabot pull requests", result.stdout)

    def test_api_failure_malformed_data_and_truncation_fail_without_report(self):
        invalid = [
            ("[]", {"TEST_EXIT": "1"}),
            ("not json", {}),
            ("{}", {}),
            (json.dumps([pull_request(1, "CLEAN")] * 1000), {}),
            (json.dumps([{**pull_request(1, "CLEAN"), "number": 0}]), {}),
            (json.dumps([{**pull_request(1, "CLEAN"), "number": True}]), {}),
            (json.dumps([{**pull_request(1, "CLEAN"), "url": "https://evil.invalid/"}]), {}),
            (json.dumps([{**pull_request(1, "CLEAN"), "mergeStateStatus": "bad|state"}]), {}),
            (json.dumps([{**pull_request(1, "CLEAN"), "author": {"login": "someone"}}]), {}),
            (json.dumps([pull_request(1, "CLEAN"), pull_request(1, "BEHIND")]), {}),
        ]
        for output, env in invalid:
            with self.subTest(output=output[:100], env=env):
                result = self.report(output, **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("Dependabot PR status:", result.stderr)

    def test_invalid_repository_is_rejected_before_github_access(self):
        result = self.report(GH_REPO="other/../repo")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertFalse(self.log.exists())

    def test_scheduled_workflow_uses_the_read_only_report(self):
        workflow = (ROOT / ".github/workflows/dependabot-pr-status.yml").read_text(
            encoding="utf-8",
        )
        self.assertIn("schedule:", workflow)
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("pull-requests: read", workflow)
        self.assertNotIn(": write", workflow)
        self.assertIn('if [ "$SELECTED_REF" != "$DEFAULT_REF" ]; then', workflow)
        self.assertIn("persist-credentials: false", workflow)
        self.assertLess(workflow.index("Require the default branch"),
                        workflow.index("uses: actions/checkout@"))
        self.assertIn("GH_TOKEN: ${{ github.token }}", workflow)
        self.assertIn("GH_REPO: ${{ github.repository }}", workflow)
        self.assertIn('>> "$GITHUB_STEP_SUMMARY"', workflow)
        self.assertIn("make EXECUTION_ENV=ci dependabot-pr-status", workflow)


if __name__ == "__main__":
    unittest.main()
