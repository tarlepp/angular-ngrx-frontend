#!/usr/bin/env python3
"""
Yarn Upgrade Tests

Usage:
  make test-yarn-upgrade

Details:
  Tests scripts/yarn-upgrade.sh and scripts/update-yarn.sh in a temporary
  directory. Yarn, Corepack and curl are replaced with stubs, so the pins of
  this project are not changed and the network is not used.

Callers:
  Makefile targets test-yarn-upgrade and test-scripts.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1]

STUB = """#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

name = Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ["CALL_LOG"], "a") as log:
    log.write(json.dumps([name, *args]) + "\\n")

command = name + (":" + args[0] if name == "yarn" and args else "")
if os.environ.get("FAIL_COMMAND") == command:
    sys.exit(7)

if name == "curl":
    if args != ["-fsSL", "https://api.github.com/repos/yarnpkg/berry/releases/latest"]:
        sys.exit(2)
    print(json.dumps({"tag_name": os.environ.get("LATEST_TAG", "@yarnpkg/cli/4.99.0")}))
elif name == "yarn" and len(args) == 3 and args[:2] == ["set", "version"]:
    version = args[2]
    package = json.loads(Path("package.json").read_text())
    package["packageManager"] = "yarn@" + version
    Path("package.json").write_text(json.dumps(package) + "\\n")
    releases = Path(".yarn/releases")
    releases.mkdir(parents=True, exist_ok=True)
    (releases / ("yarn-" + version + ".cjs")).write_text("fixture\\n")
    Path(".yarnrc.yml").write_text("yarnPath: .yarn/releases/yarn-" + version + ".cjs\\n")
elif name == "yarn" and args == ["--version"]:
    package = json.loads(Path("package.json").read_text())
    print(os.environ.get("ACTIVE_VERSION", package["packageManager"].removeprefix("yarn@")))
elif name == "corepack" and len(args) == 3 and args[0] == "prepare" and args[2] == "--activate":
    pass
else:
    sys.exit(2)
"""


class YarnUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="yarn-upgrade-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("output-lib.sh", "yarn-lib.sh", "yarn-upgrade.sh", "update-yarn.sh"):
            shutil.copy2(SCRIPTS / name, scripts / name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        for name in ("curl", "yarn", "corepack"):
            stub = self.bin / name
            stub.write_text(STUB, encoding="utf-8")
            stub.chmod(0o755)
        self.log = self.root / "calls.jsonl"
        (self.root / "package.json").write_text('{"packageManager":"yarn@4.1.0"}\n', encoding="utf-8")
        (self.root / ".yarnrc.yml").write_text("yarnPath: .yarn/releases/yarn-4.1.0.cjs\n", encoding="utf-8")
        self.env = {
            **os.environ,
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "CALL_LOG": str(self.log),
            "NO_COLOR": "1",
        }
        for name in ("FAIL_COMMAND", "LATEST_TAG", "ACTIVE_VERSION"):
            self.env.pop(name, None)

    def run_script(self, name, *args, **env):
        return subprocess.run(
            ["bash", str(self.root / "scripts" / name), *args],
            cwd=self.root,
            env={**self.env, **env},
            text=True,
            capture_output=True,
            check=False,
        )

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def assert_version_files(self, version):
        package = json.loads((self.root / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(package["packageManager"], f"yarn@{version}")
        self.assertEqual(
            (self.root / ".yarnrc.yml").read_text(encoding="utf-8"),
            f"yarnPath: .yarn/releases/yarn-{version}.cjs\n",
        )
        self.assertTrue((self.root / f".yarn/releases/yarn-{version}.cjs").is_file())

    def test_explicit_version_updates_all_pins_in_order_without_network(self):
        result = self.run_script("yarn-upgrade.sh", "4.20.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [
            ["yarn", "set", "version", "4.20.0"],
            ["corepack", "prepare", "yarn@4.20.0", "--activate"],
            ["yarn", "--version"],
        ])
        self.assert_version_files("4.20.0")
        self.assertIn(".yarn/releases/yarn-4.20.0.cjs", result.stdout)
        self.assertIn("Review and commit", result.stdout)

    def test_latest_release_is_used_when_no_version_is_given(self):
        result = self.run_script("yarn-upgrade.sh", LATEST_TAG="@yarnpkg/cli/4.21.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[0][0], "curl")
        self.assert_version_files("4.21.0")

    def test_unknown_release_stops_before_mutating(self):
        result = self.run_script("yarn-upgrade.sh", FAIL_COMMAND="curl")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("latest stable could not be determined", result.stderr)
        self.assertEqual([call[0] for call in self.calls()], ["curl"])
        self.assertEqual(
            json.loads((self.root / "package.json").read_text(encoding="utf-8"))["packageManager"],
            "yarn@4.1.0",
        )
        self.assertFalse((self.root / ".yarn").exists())

    def test_wrapper_rejects_missing_or_invalid_version_before_mutating(self):
        for args in ((), ("not-a-version",)):
            with self.subTest(args=args):
                result = self.run_script("update-yarn.sh", *args)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.calls())
        self.assertFalse((self.root / ".yarn").exists())

    def test_wrapper_passes_valid_version_to_upgrade(self):
        result = self.run_script("update-yarn.sh", "4.20.0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_version_files("4.20.0")
        self.assertEqual(self.calls()[0], ["yarn", "set", "version", "4.20.0"])

    def test_activation_mismatch_does_not_report_success(self):
        result = self.run_script("yarn-upgrade.sh", "4.20.0", ACTIVE_VERSION="4.1.0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Expected active Yarn 4.20.0, got 4.1.0", result.stderr)
        self.assertNotIn("is configured and active", result.stdout)

    def test_failed_upgrade_step_stops_later_commands(self):
        result = self.run_script("yarn-upgrade.sh", "4.20.0", FAIL_COMMAND="yarn:set")
        self.assertEqual(result.returncode, 7)
        self.assertEqual([call[0] for call in self.calls()], ["yarn"])
        self.assertNotIn("is configured and active", result.stdout)


if __name__ == "__main__":
    unittest.main()
