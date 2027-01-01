#!/usr/bin/env python3
"""
Workflow Security Audit Tests

Usage:
  make test-workflow-audit

Details:
  Tests scripts/audit-workflows.sh in a temporary directory. Downloads, zizmor
  and Docker are replaced with stubs, so the network is not used.

Callers:
  Makefile targets test-workflow-audit and test-scripts.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/audit-workflows.sh"


class WorkflowAuditTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="workflow-audit-tests-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "scripts").mkdir()
        if SCRIPT.exists():
            shutil.copy(SCRIPT, self.root / "scripts" / SCRIPT.name)
        self.inventory = self.root / "scripts" / "workflow-validator-pins.json"
        shutil.copy(ROOT / "scripts/workflow-validator-pins.json", self.inventory)
        pins_helper = ROOT / "scripts/workflow-validator-pins.py"
        shutil.copy(pins_helper, self.root / "scripts" / pins_helper.name)
        shutil.copy(ROOT / "Makefile", self.root / "Makefile")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.log = self.root / "calls.jsonl"
        self.env = {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "TEST_BIN": str(self.bin),
            "TEST_LOG": str(self.log),
        }
        self.env.pop("ZIZMOR_MIN_SEVERITY", None)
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
shutil.copy(Path(os.environ["TEST_BIN"]) / "zizmor-stub",
            Path(sys.argv[sys.argv.index("-C") + 1]) / "zizmor")
""")
        self.stub("zizmor-stub", """
import json
import os
import sys
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["zizmor", *sys.argv[1:]]) + "\\n")
print("audit finding fixture")
sys.exit(int(os.environ.get("AUDIT_EXIT", "0")))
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
if sys.argv[1:3] != ["compose", "exec"] or sys.argv[-4:] != ["node", "make", "--no-print-directory", "audit-workflows"]:
    sys.exit(99)
sys.exit(int(os.environ.get("DOCKER_EXIT", "0")))
""")

    def stub(self, name, body):
        path = self.bin / name
        path.write_text("#!/usr/bin/env python3\n" + body.lstrip(), encoding="utf-8")
        path.chmod(0o755)

    def run_audit(self, *args, **env):
        return subprocess.run(
            ["bash", str(self.root / "scripts" / SCRIPT.name), *args],
            cwd=self.bin, env={**self.env, **env},
            text=True, capture_output=True, check=False,
        )

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_selects_verified_platform_archive_and_audits_workflows_and_actions_offline(self):
        for arch, asset, checksum in (
            ("x86_64", "x86_64", "3e6a301c7a820a2501915f5a9de8c0486da82bdec7965f068477538a98743d43"),
            ("aarch64", "aarch64", "aa487c792a7cbbe86e4f8dccd3b66de33b3b51813c090aaa0842d7ea08a3fc35"),
            ("arm64", "aarch64", "aa487c792a7cbbe86e4f8dccd3b66de33b3b51813c090aaa0842d7ea08a3fc35"),
        ):
            with self.subTest(arch=arch):
                if self.log.exists():
                    self.log.unlink()
                result = self.run_audit(TEST_ARCH=arch)
                self.assertEqual(result.returncode, 0, result.stderr)
                calls = self.calls()
                self.assertIn(
                    f"https://github.com/zizmorcore/zizmor/releases/download/v1.33.1/zizmor-{asset}-unknown-linux-gnu.tar.gz",
                    calls[0],
                )
                self.assertTrue(calls[1][1].startswith(checksum + "  "))
                self.assertEqual([call[0] for call in calls], [
                    "curl", "sha256sum", "tar", "zizmor",
                ])
                self.assertEqual(calls[-1][1:], [
                    "--offline", "--no-progress", "--min-severity", "low", "--",
                    ".github/workflows", ".github/actions",
                ])

    def test_selected_paths_are_literal_and_do_not_override_audit_options(self):
        result = self.run_audit(".github/workflows/a workflow.yml", "--no-exit-codes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[-1][-3:], [
            "--", ".github/workflows/a workflow.yml", "--no-exit-codes",
        ])

    def test_configures_minimum_severity_without_changing_paths(self):
        for severity in ("low", "medium", "high"):
            with self.subTest(severity=severity):
                result = self.run_audit(
                    ".github/workflows/a workflow.yml", "--no-exit-codes",
                    ZIZMOR_MIN_SEVERITY=severity,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.calls()[-1][1:], [
                    "--offline", "--no-progress", "--min-severity", severity, "--",
                    ".github/workflows/a workflow.yml", "--no-exit-codes",
                ])

    def test_rejects_invalid_severity_before_downloading(self):
        for severity in ("", "critical", "MEDIUM", "--no-exit-codes"):
            with self.subTest(severity=severity):
                if self.log.exists():
                    self.log.unlink()
                result = self.run_audit(ZIZMOR_MIN_SEVERITY=severity)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("ZIZMOR_MIN_SEVERITY", result.stderr)
                self.assertEqual(self.calls(), [])

    def test_download_and_checksum_failures_prevent_execution(self):
        for failure, status in (("FAIL_DOWNLOAD", 22), ("FAIL_CHECKSUM", 1)):
            with self.subTest(failure=failure):
                if self.log.exists():
                    self.log.unlink()
                result = self.run_audit(**{failure: "1"})
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertFalse(any(call[0] in ("tar", "zizmor") for call in self.calls()))

    def test_missing_inventory_stops_before_download(self):
        self.inventory.unlink()

        result = self.run_audit()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_preserves_finding_and_tool_error_exit_codes(self):
        for severity in ("low", "medium", "high"):
            for status in (13, 14, 2):
                with self.subTest(severity=severity, status=status):
                    result = self.run_audit(
                        AUDIT_EXIT=str(status), ZIZMOR_MIN_SEVERITY=severity,
                    )
                    self.assertEqual(result.returncode, status, result.stderr)
                    self.assertIn("audit finding fixture", result.stdout)

    def test_rejects_unsupported_platforms_before_download(self):
        for env in ({"TEST_OS": "Darwin"}, {"TEST_ARCH": "riscv64"}):
            with self.subTest(env=env):
                result = self.run_audit(**env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("workflow audit", result.stderr.lower())
                self.assertEqual(self.calls(), [])

    def run_make(self, inside, running="fixture", **env):
        return subprocess.run(
            ["make", "--no-print-directory", "audit-workflows",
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
                         ["node", "make", "--no-print-directory", "audit-workflows"])

    def test_make_stops_without_a_running_container_and_propagates_failures(self):
        result = self.run_make(0, running="")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [
            ["docker", "compose", "ps", "--status", "running", "--services"],
        ])
        result = self.run_make(0, DOCKER_EXIT="13")
        self.assertNotEqual(result.returncode, 0)
        result = self.run_make(1, AUDIT_EXIT="13")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("audit finding fixture", result.stdout)


if __name__ == "__main__":
    unittest.main()
