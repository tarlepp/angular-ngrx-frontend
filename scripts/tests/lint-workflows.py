#!/usr/bin/env python3
"""
Workflow Validation Tests

Usage:
  make test-workflows

Details:
  Tests scripts/lint-workflows.sh in a temporary directory. Downloads,
  actionlint and ShellCheck are replaced with stubs, so the network is not
  used.

Callers:
  Makefile targets test-workflows and test-scripts.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/lint-workflows.sh"


class WorkflowLintTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="workflow-lint-tests-")
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name)
        scripts = root / "scripts"
        scripts.mkdir()
        shutil.copy(SCRIPT, scripts / SCRIPT.name)
        shutil.copy(SCRIPT.with_name("shellcheck-lib.sh"), scripts / "shellcheck-lib.sh")
        shutil.copy(ROOT / "scripts/workflow-validator-pins.json",
                    scripts / "workflow-validator-pins.json")
        pins_helper = ROOT / "scripts/workflow-validator-pins.py"
        shutil.copy(pins_helper, scripts / pins_helper.name)
        self.bin = root / "bin"
        self.bin.mkdir()
        self.log = root / "calls.jsonl"
        self.env = {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "TEST_BIN": str(self.bin),
            "TEST_LOG": str(self.log),
        }
        self.stub("uname", """
import os
import sys
print("Linux" if sys.argv[1] == "-s" else os.environ.get("TEST_ARCH", "x86_64"))
""")
        self.stub("curl", """
import json
import os
from pathlib import Path
import sys
args = sys.argv[1:]
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["curl", *args]) + "\\n")
if os.environ.get("FAIL_DOWNLOAD") and "shellcheck" in args[args.index("--output") + 1]:
    sys.exit(22)
Path(args[args.index("--output") + 1]).write_text("archive")
""")
        self.stub("sha256sum", """
import json
import os
import sys
line = sys.stdin.read()
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["sha256sum", line]) + "\\n")
if os.environ.get("FAIL_CHECKSUM") and "shellcheck" in line:
    sys.exit(1)
""")
        self.stub("tar", """
import json
import os
from pathlib import Path
import shutil
import sys
args = sys.argv[1:]
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["tar", *args]) + "\\n")
archive = args[args.index("-xzf") + 1]
name = "shellcheck" if "shellcheck" in archive else "actionlint"
shutil.copy(Path(os.environ["TEST_BIN"]) / (name + "-stub"),
            Path(args[args.index("-C") + 1]) / name)
""")
        self.stub("actionlint-stub", """
import json
import os
import sys
with open(os.environ["TEST_LOG"], "a") as log:
    log.write(json.dumps(["actionlint", *sys.argv[1:]]) + "\\n")
sys.exit(int(os.environ.get("ACTIONLINT_EXIT", "0")))
""")
        self.stub("shellcheck-stub", "pass\n")

    def stub(self, name, body):
        path = self.bin / name
        path.write_text("#!/usr/bin/env python3\n" + body.lstrip(), encoding="utf-8")
        path.chmod(0o755)

    def run_lint(self, *args, **env):
        return subprocess.run(
            ["bash", str(self.bin.parent / "scripts" / SCRIPT.name), *args],
            env={**self.env, **env},
            text=True,
            capture_output=True,
            check=False,
        )

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def test_runs_actionlint_with_verified_shellcheck_and_selected_workflow(self):
        for arch, shellcheck_asset, shellcheck_sum, actionlint_arch, actionlint_sum in (
            ("x86_64", "x86_64", "b7af85e41cc99489dcc21d66c6d5f3685138f06d34651e6d34b42ec6d54fe6f6",
             "amd64", "8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8"),
            ("aarch64", "aarch64", "68a8133197a50beb8803f8d42f9908d1af1c5540d4bb05fdfca8c1fa47decefc",
             "arm64", "325e971b6ba9bfa504672e29be93c24981eeb1c07576d730e9f7c8805afff0c6"),
            ("arm64", "aarch64", "68a8133197a50beb8803f8d42f9908d1af1c5540d4bb05fdfca8c1fa47decefc",
             "arm64", "325e971b6ba9bfa504672e29be93c24981eeb1c07576d730e9f7c8805afff0c6"),
        ):
            with self.subTest(arch=arch):
                if self.log.exists():
                    self.log.unlink()
                result = self.run_lint(".github/workflows/main.yml", TEST_ARCH=arch)
                self.assertEqual(result.returncode, 0, result.stderr)
                calls = self.calls()
                downloads = [call for call in calls if call[0] == "curl"]
                self.assertTrue(any(
                    f"shellcheck-v0.11.0.linux.{shellcheck_asset}.tar.gz" in str(call)
                    for call in downloads
                ))
                self.assertTrue(any(
                    f"actionlint_1.7.12_linux_{actionlint_arch}.tar.gz" in str(call)
                    for call in downloads
                ))
                checksums = [call for call in calls if call[0] == "sha256sum"]
                self.assertTrue(any(call[1].startswith(shellcheck_sum + "  ") and
                                    "shellcheck.tar.gz" in call[1] for call in checksums))
                self.assertTrue(any(call[1].startswith(actionlint_sum + "  ") and
                                    "actionlint.tar.gz" in call[1] for call in checksums))
                tar_calls = [call for call in calls if call[0] == "tar"]
                self.assertIn("actionlint", tar_calls[0])
                self.assertIn("shellcheck-v0.11.0/shellcheck", tar_calls[1])
                actionlint = next(call for call in calls if call[0] == "actionlint")
                self.assertEqual(actionlint[1], "-shellcheck")
                self.assertTrue(actionlint[2].endswith("/shellcheck"))
                self.assertIn("-pyflakes=", actionlint)
                self.assertIn(".github/workflows/main.yml", actionlint)

    def test_checksum_failure_prevents_validation(self):
        result = self.run_lint(FAIL_CHECKSUM="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(call[0] == "actionlint" for call in self.calls()))

    def test_missing_inventory_stops_before_download(self):
        (self.bin.parent / "scripts" / "workflow-validator-pins.json").unlink()

        result = self.run_lint()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [])

    def test_download_failure_prevents_validation(self):
        result = self.run_lint(FAIL_DOWNLOAD="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(call[0] == "actionlint" for call in self.calls()))

    def test_propagates_actionlint_failure(self):
        result = self.run_lint(ACTIONLINT_EXIT="17")
        self.assertEqual(result.returncode, 17)


if __name__ == "__main__":
    unittest.main()
