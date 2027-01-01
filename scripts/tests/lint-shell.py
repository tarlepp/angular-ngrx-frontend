#!/usr/bin/env python3
"""
Standalone Shell Lint Tests

Usage:
  make test-shell

Details:
  Tests scripts/lint-shell.sh in a temporary directory. Downloads, ShellCheck
  and Docker are replaced with stubs, so the network is not used.

Callers:
  Makefile targets test-shell and test-scripts.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class ShellLintTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="shell-lint-tests-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "scripts").mkdir()
        for name in ("lint-shell.sh", "shellcheck-lib.sh"):
            source = ROOT / "scripts" / name
            if source.exists():
                shutil.copy(source, self.root / "scripts" / name)
        shutil.copy(ROOT / "scripts/workflow-validator-pins.py", self.root / "scripts")
        self.inventory = self.root / "scripts/workflow-validator-pins.json"
        shutil.copy(ROOT / "scripts/workflow-validator-pins.json", self.inventory)
        shutil.copy(ROOT / "Makefile", self.root / "Makefile")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "calls.jsonl"
        self.env = {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "TEST_BIN": str(self.bin),
            "TEST_LOG": str(self.log),
        }
        self.git("init", "--quiet")
        self.stub("uname", """
import os
import sys
print(os.environ.get("TEST_OS", "Linux") if sys.argv[1] == "-s"
      else os.environ.get("TEST_ARCH", "x86_64"))
""")
        self.stub("curl", """
import json
import os
from pathlib import Path
import sys
args = sys.argv[1:]
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["curl", *args]) + "\\n")
if os.environ.get("FAIL_DOWNLOAD"):
    sys.exit(22)
Path(args[args.index("--output") + 1]).write_text("archive")
""")
        self.stub("sha256sum", """
import json
import os
import sys
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["sha256sum", sys.stdin.read()]) + "\\n")
sys.exit(1 if os.environ.get("FAIL_CHECKSUM") else 0)
""")
        self.stub("tar", """
import json
import os
from pathlib import Path
import shutil
import sys
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["tar", *sys.argv[1:]]) + "\\n")
shutil.copy(Path(os.environ["TEST_BIN"]) / "shellcheck-stub",
            Path(sys.argv[sys.argv.index("-C") + 1]) / "shellcheck")
""")
        self.stub("shellcheck-stub", """
import json
import os
import sys
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["shellcheck", *sys.argv[1:]]) + "\\n")
print("shell lint fixture")
sys.exit(int(os.environ.get("SHELLCHECK_EXIT", "0")))
""")
        self.stub("docker", """
import json
import os
import sys
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["docker", *sys.argv[1:]]) + "\\n")
if sys.argv[1:] == ["compose", "ps", "--status", "running", "--services"]:
    if os.environ.get("TEST_RUNNING"):
        print("node")
    sys.exit(0)
if sys.argv[1:3] != ["compose", "exec"] or sys.argv[-4:] != ["node", "make", "--no-print-directory", "lint-shell"]:
    sys.exit(99)
sys.exit(int(os.environ.get("DOCKER_EXIT", "0")))
""")

    def stub(self, name, body):
        path = self.bin / name
        path.write_text("#!/usr/bin/env python3\n" + body.lstrip(), encoding="utf-8")
        path.chmod(0o755)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, env=self.env,
            text=True, capture_output=True, check=True,
        )

    def run_lint(self, *args, **env):
        return subprocess.run(
            ["bash", str(self.root / "scripts/lint-shell.sh"), *args],
            cwd=self.bin, env={**self.env, **env},
            text=True, capture_output=True, check=False,
        )

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_discovers_literal_tracked_and_untracked_paths_without_ignored_or_deleted_files(self):
        for name in ("tracked file.sh", "removed.sh", "untracked\nfile.sh"):
            (self.root / name).write_text("#!/bin/sh\ntrue\n", encoding="utf-8")
        (self.root / ".gitignore").write_text("ignored/\n", encoding="utf-8")
        (self.root / "ignored").mkdir()
        (self.root / "ignored/tool.sh").write_text("ignored\n", encoding="utf-8")
        (self.root / "link.sh").symlink_to("ignored/tool.sh")
        self.git("add", "tracked file.sh", "removed.sh", "link.sh")
        (self.root / "removed.sh").unlink()
        result = self.run_lint()
        self.assertEqual(result.returncode, 0, result.stderr)
        call = self.calls()[-1]
        self.assertEqual(call[:4], [
            "shellcheck", "--external-sources", "--source-path=SCRIPTDIR", "--",
        ])
        self.assertEqual(set(call[4:]), {
            "tracked file.sh", "untracked\nfile.sh",
            "scripts/lint-shell.sh", "scripts/shellcheck-lib.sh",
        })

    def test_downloads_verified_existing_pin_for_each_supported_architecture(self):
        for arch, asset, checksum in (
            ("x86_64", "x86_64", "b7af85e41cc99489dcc21d66c6d5f3685138f06d34651e6d34b42ec6d54fe6f6"),
            ("aarch64", "aarch64", "68a8133197a50beb8803f8d42f9908d1af1c5540d4bb05fdfca8c1fa47decefc"),
            ("arm64", "aarch64", "68a8133197a50beb8803f8d42f9908d1af1c5540d4bb05fdfca8c1fa47decefc"),
        ):
            with self.subTest(arch=arch):
                if self.log.exists():
                    self.log.unlink()
                result = self.run_lint(TEST_ARCH=arch)
                self.assertEqual(result.returncode, 0, result.stderr)
                calls = self.calls()
                self.assertEqual([call[0] for call in calls], [
                    "curl", "sha256sum", "tar", "shellcheck",
                ])
                self.assertIn(
                    f"https://github.com/koalaman/shellcheck/releases/download/v0.11.0/shellcheck-v0.11.0.linux.{asset}.tar.gz",
                    calls[0],
                )
                self.assertTrue(calls[1][1].startswith(checksum + "  "))

    def test_download_and_checksum_errors_prevent_extraction_and_execution(self):
        for failure, status in (("FAIL_DOWNLOAD", 22), ("FAIL_CHECKSUM", 1)):
            with self.subTest(failure=failure):
                if self.log.exists():
                    self.log.unlink()
                result = self.run_lint(**{failure: "1"})
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertFalse(any(call[0] in ("tar", "shellcheck") for call in self.calls()))

    def test_missing_inventory_stops_before_downloading_shellcheck(self):
        self.inventory.unlink()

        result = self.run_lint()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_preserves_shellcheck_findings_and_tool_errors(self):
        for status in (1, 2):
            with self.subTest(status=status):
                result = self.run_lint(SHELLCHECK_EXIT=str(status))
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertIn("shell lint fixture", result.stdout)

    def test_git_failure_and_empty_inventory_fail_before_downloading(self):
        self.git("config", "core.excludesFile", str(self.root / "excludes"))
        (self.root / "excludes").write_text("*.sh\n", encoding="utf-8")
        if self.log.exists():
            self.log.unlink()
        result = self.run_lint()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No shell scripts", result.stderr)
        self.assertEqual(self.calls(), [])
        self.stub("git", "import sys\nsys.exit(23)\n")
        result = self.run_lint()
        self.assertEqual(result.returncode, 23)
        self.assertEqual(self.calls(), [])

    def test_unsupported_platforms_and_arguments_fail_before_downloading(self):
        for env in ({"TEST_OS": "Darwin"}, {"TEST_ARCH": "riscv64"}):
            with self.subTest(env=env):
                result = self.run_lint(**env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("ShellCheck", result.stderr)
                self.assertEqual(self.calls(), [])
        result = self.run_lint("--exclude=SC2034")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stderr)
        self.assertEqual(self.calls(), [])

    def run_make(self, inside, running="fixture", **env):
        return subprocess.run(
            ["make", "--no-print-directory", "lint-shell",
             f"INSIDE_DOCKER={inside}", "EXECUTION_ENV=development"],
            cwd=self.root, env={**self.env, "TEST_RUNNING": running, **env},
            text=True, capture_output=True, check=False,
        )

    def test_make_delegates_to_running_container(self):
        result = self.run_make(0)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(self.calls()[0],
                         ["docker", "compose", "ps", "--status", "running", "--services"])
        self.assertEqual(self.calls()[1][-4:],
                         ["node", "make", "--no-print-directory", "lint-shell"])

    def test_make_stops_without_a_container_and_does_not_hide_failures(self):
        result = self.run_make(0, running="")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [
            ["docker", "compose", "ps", "--status", "running", "--services"],
        ])
        result = self.run_make(0, DOCKER_EXIT="1")
        self.assertNotEqual(result.returncode, 0)
        result = self.run_make(1, SHELLCHECK_EXIT="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("shell lint fixture", result.stdout)


if __name__ == "__main__":
    unittest.main()
