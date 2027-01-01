#!/usr/bin/env python3
"""
GitHub Actions Update Checker Tests

Usage:
  make test-action-updates

Details:
  Tests scripts/check-action-updates.sh with temporary workflow files and a Git
  stub, so the network is not used.

Callers:
  Makefile targets test-action-updates and test-scripts.
"""

import os
import pty
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "check-action-updates.sh"
OLD_SHA = "a" * 40
NEW_SHA = "b" * 40


class ActionUpdateCheckerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="action-update-tests-")
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        self.workflows = root / "workflows"
        self.actions = root / "actions"
        self.workflows.mkdir()
        (self.actions / "setup").mkdir(parents=True)
        self.workflow = self.workflows / "ci.yml"
        self.action = self.actions / "setup" / "action.yml"
        self.log = root / "git-calls"
        git = root / "git"
        git.write_text(
            """#!/usr/bin/env python3
import os
import sys
with open(os.environ["GIT_CALL_LOG"], "a") as log:
    log.write(" ".join(sys.argv[1:]) + "\\n")
args = sys.argv[1:]
url = "https://github.com/actions/checkout.git"
scenario = os.environ["SCENARIO"]
old = "a" * 40
new = "b" * 40
if args == ["ls-remote", "--tags", "--refs", url]:
    if scenario == "list-failure":
        print("simulated tag listing failure", file=sys.stderr)
        sys.exit(1)
    if scenario == "one-version-fails":
        with open(os.environ["GIT_CALL_LOG"]) as log:
            listings = sum("--refs " in line for line in log)
        if listings == 2:
            sys.exit(1)
    if scenario == "list-empty":
        sys.exit(0)
    if scenario == "list-nonversion":
        print(old + "\\trefs/tags/latest")
        sys.exit(0)
    print(old + "\\trefs/tags/v1.2.3")
    if scenario in ("update", "one-version-fails"):
        print(new + "\\trefs/tags/v1.3.0")
elif args == ["ls-remote", "--tags", url, "refs/tags/v1.3.0^{}"] and scenario in ("update", "one-version-fails"):
    print(new + "\\trefs/tags/v1.3.0^{}")
elif args == ["ls-remote", "--tags", url, "refs/tags/v1.2.3^{}"]:
    if scenario == "peeled-failure":
        print("simulated peeled tag failure", file=sys.stderr)
        sys.exit(1)
    if scenario == "refresh":
        print(new + "\\trefs/tags/v1.2.3^{}")
elif args == ["ls-remote", "--tags", url, "refs/tags/v1.2.3"]:
    if scenario == "direct-failure":
        print("simulated direct tag failure", file=sys.stderr)
        sys.exit(1)
    if scenario == "direct-empty":
        sys.exit(0)
    if scenario == "invalid-sha":
        print("invalid\\trefs/tags/v1.2.3")
        sys.exit(0)
    print(old + "\\trefs/tags/v1.2.3")
else:
    sys.exit(1)
""",
            encoding="utf-8",
        )
        git.chmod(0o755)
        self.env = {
            **os.environ,
            "ACTIONS_DIR": str(self.actions),
            "WORKFLOW_DIR": str(self.workflows),
            "GIT_BIN": str(git),
            "GIT_CALL_LOG": str(self.log),
            "NO_COLOR": "1",
            "SCENARIO": "current",
        }

    def run_checker(self, *args, scenario="current", env=None):
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            env={**self.env, **(env or {}), "SCENARIO": scenario},
            text=True,
            capture_output=True,
            check=False,
        )

    def run_checker_in_terminal(self, *args, term="xterm"):
        master, slave = pty.openpty()
        env = {**self.env, "TERM": term}
        env.pop("NO_COLOR", None)
        try:
            result = subprocess.run(
                ["bash", str(SCRIPT), *args],
                env=env,
                stdout=slave,
                stderr=subprocess.PIPE,
                check=False,
                timeout=10,
            )
        finally:
            os.close(slave)

        output = bytearray()
        try:
            while True:
                try:
                    chunk = os.read(master, 4096)
                except OSError:
                    break
                if not chunk:
                    break
                output.extend(chunk)
        finally:
            os.close(master)

        return result, output.decode("utf-8")

    def test_colors_require_a_supported_terminal(self):
        for term, expect_color in (("xterm", True), ("dumb", False)):
            with self.subTest(term=term):
                result, output = self.run_checker_in_terminal(term=term)
                self.assertEqual(result.returncode, 0, result.stderr.decode())
                self.assertEqual("\x1b[" in output, expect_color)
                self.assertEqual(result.stderr, b"")

    def test_colors_are_disabled_when_stdout_is_not_a_terminal(self):
        result = self.run_checker(env={"NO_COLOR": "", "TERM": "xterm"})

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("\x1b[", result.stdout)

    def test_markdown_mode_keeps_diagnostics_off_stdout(self):
        self.workflow.write_text("steps:\n  - uses: other/action@v2.0.0\n", encoding="utf-8")

        result, output = self.run_checker_in_terminal("--current-pins-md")

        self.assertEqual(result.returncode, 2, result.stderr.decode())
        self.assertIn("| Action | Version | Ref | Source |", output)
        self.assertNotIn("\x1b[", output)
        self.assertIn(b"Unpinned action reference", result.stderr)
        self.assertNotIn("Unpinned action reference", output)

    def test_inventory_discovers_workflows_and_composite_actions_offline(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n"
            "  - uses: ./local/action\n",
            encoding="utf-8",
        )
        self.action.write_text(
            f"runs:\n  steps:\n    - uses: actions/checkout@{OLD_SHA} # v1.2.3\n",
            encoding="utf-8",
        )

        result = self.run_checker("--current-pins-md")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| actions/checkout@v1.2.3 | v1.2.3 | `aaaaaaaa` |", result.stdout)
        self.assertIn(str(self.workflow), result.stdout)
        self.assertIn(str(self.action), result.stdout)
        self.assertNotIn("./local/action", result.stdout)
        self.assertFalse(self.log.exists(), "Inventory mode must not query Git")

    def test_self_repository_references_are_not_external_actions(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n"
            "  - uses: $/.github/actions/local\n"
            "  - uses: $/another-action # v1.2.3\n",
            encoding="utf-8",
        )
        self.action.write_text(
            "runs:\n  steps:\n"
            "    - uses: $/.github/actions/nested\n"
            "    - uses: $/another-nested-action # v1.2.3\n",
            encoding="utf-8",
        )

        for args in (("--current-pins-md",), ()):
            with self.subTest(args=args):
                result = self.run_checker(*args)

                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertIn("actions/checkout", result.stdout)
                self.assertNotIn("$/", result.stdout)
                if args:
                    self.assertFalse(self.log.exists(), "Inventory mode must not query Git")
                else:
                    calls = self.log.read_text(encoding="utf-8")
                    self.assertIn("https://github.com/actions/checkout.git", calls)
                    self.assertNotIn("https://github.com/$/", calls)

    def test_unpinned_and_conflicting_references_fail_discovery(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n"
            "  - uses: other/action@v2.0.0\n",
            encoding="utf-8",
        )
        self.action.write_text(
            f"runs:\n  steps:\n    - uses: actions/checkout@{NEW_SHA} # v1.2.3\n",
            encoding="utf-8",
        )

        result = self.run_checker("--current-pins-md")

        self.assertEqual(result.returncode, 2)
        self.assertIn("Unpinned action reference", result.stderr)
        self.assertIn("Conflicting pinned refs", result.stderr)

    def test_reports_new_release_using_peeled_tag_commit(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n",
            encoding="utf-8",
        )

        result = self.run_checker(scenario="update")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("v1.2.3 -> v1.3.0", result.stdout)
        self.assertIn(NEW_SHA, result.stdout)
        self.assertIn("refs/tags/v1.3.0^{}", self.log.read_text(encoding="utf-8"))

    def test_reports_a_changed_pin_for_the_same_release(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n",
            encoding="utf-8",
        )

        result = self.run_checker(scenario="refresh")

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("v1.2.3 -> v1.2.3 (pin SHA refresh)", result.stdout)
        self.assertIn(OLD_SHA, result.stdout)
        self.assertIn(NEW_SHA, result.stdout)

    def test_accepts_current_lightweight_tag(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n",
            encoding="utf-8",
        )

        result = self.run_checker()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("v1.2.3 (up-to-date)", result.stdout)
        self.assertIn("refs/tags/v1.2.3^{}", self.log.read_text(encoding="utf-8"))
        self.assertIn("refs/tags/v1.2.3\n", self.log.read_text(encoding="utf-8"))

    def test_failed_or_missing_tag_list_is_an_incomplete_check(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n",
            encoding="utf-8",
        )
        for scenario in ("list-failure", "list-empty", "list-nonversion"):
            with self.subTest(scenario=scenario):
                result = self.run_checker(scenario=scenario)
                self.assertEqual(result.returncode, 3)
                self.assertIn("Unable to retrieve a release tag for actions/checkout", result.stderr)
                self.assertIn("Lookup failures:         1", result.stdout)
                self.assertNotIn("All actions are up-to-date!", result.stdout)
                if scenario == "list-failure":
                    self.assertIn("simulated tag listing failure", result.stderr)

    def test_failed_or_missing_tag_resolution_is_an_incomplete_check(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n",
            encoding="utf-8",
        )
        for scenario in ("peeled-failure", "direct-failure", "direct-empty", "invalid-sha"):
            with self.subTest(scenario=scenario):
                result = self.run_checker(scenario=scenario)
                self.assertEqual(result.returncode, 3)
                self.assertIn("Unable to resolve the commit SHA for actions/checkout", result.stderr)
                self.assertIn("Lookup failures:         1", result.stdout)
                self.assertNotIn("All actions are up-to-date!", result.stdout)
                if scenario == "peeled-failure":
                    calls = self.log.read_text(encoding="utf-8").splitlines()
                    self.assertFalse(any(line.endswith("refs/tags/v1.2.3") for line in calls))

    def test_lookup_failure_takes_precedence_over_updates_and_discovery_warnings(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n"
            "  - uses: other/action@v2.0.0\n",
            encoding="utf-8",
        )

        result = self.run_checker(scenario="update")

        self.assertEqual(result.returncode, 3)
        self.assertIn("v1.2.3 -> v1.3.0", result.stdout)
        self.assertIn("Unpinned action reference", result.stderr)
        self.assertIn("Unable to retrieve a release tag for other/action", result.stderr)
        self.assertNotIn("All actions are up-to-date!", result.stdout)

    def test_update_and_lookup_failure_for_versions_of_the_same_action(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n"
            f"  - uses: actions/checkout@{NEW_SHA} # v1.1.0\n",
            encoding="utf-8",
        )

        result = self.run_checker(scenario="one-version-fails")

        self.assertEqual(result.returncode, 3)
        self.assertIn("UPDATE AVAILABLE: actions/checkout", result.stdout)
        self.assertIn("(unable to fetch)", result.stdout)
        self.assertIn("Unable to retrieve a release tag for actions/checkout", result.stderr)
        self.assertIn("Updates available:       1", result.stdout)
        self.assertNotIn("All actions are up-to-date!", result.stdout)

    def test_make_target_propagates_lookup_failures(self):
        self.workflow.write_text(
            f"steps:\n  - uses: actions/checkout@{OLD_SHA} # v1.2.3\n",
            encoding="utf-8",
        )

        result = subprocess.run(
            ["make", "-C", str(SCRIPT.parents[1]), "INSIDE_DOCKER=1", "check-action-updates"],
            env={**self.env, "SCENARIO": "list-failure"},
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unable to retrieve a release tag for actions/checkout", result.stderr)
        self.assertNotIn("All actions are up-to-date!", result.stdout)


if __name__ == "__main__":
    unittest.main()
