#!/usr/bin/env python3
"""
Make Entrypoint Tests

Usage:
  make test-make-entrypoints

Details:
  Tests routing, execution modes and argument forwarding with a copy of the
  Makefile in a temporary directory. Docker and project tools are replaced
  with stubs that record their calls.

Callers:
  Makefile targets test-make-entrypoints and test-scripts.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
MAKE = shutil.which("make")
if MAKE is None:
    raise RuntimeError("make is required to run the Make entrypoint tests")
MAKE_COMMAND = MAKE


class MakeEntrypointTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="make entrypoints ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.bin = self.root / "bin"
        self.bin.mkdir()
        (self.root / "scripts").mkdir()
        shutil.copyfile(ROOT / "Makefile", self.root / "Makefile")
        self.log = self.root / "calls.jsonl"
        self.env = {
            key: value for key, value in os.environ.items()
            if key not in (
                "MAKEFLAGS", "MAKELEVEL", "MFLAGS", "EXECUTION_ENV",
                "GITHUB_ACTIONS", "APP_IMAGE_BUILD", "ZIZMOR_MIN_SEVERITY",
                "CI_NEEDS_JSON", "SPEC",
            )
        }
        self.env.update({
            "PATH": f"{self.bin}:{os.environ['PATH']}",
            "CALL_LOG": str(self.log), "DOCKER_RUNNING": "1", "TEST_STATUS": "0",
        })
        stub = f"""#!{sys.executable}
import json, os, sys
from pathlib import Path
tool = Path(sys.argv[0]).name
arguments = sys.argv[1:]
record = {{
    "tool": tool, "arguments": arguments,
    "env": {{key: os.environ[key] for key in
        ("CI_NEEDS_JSON", "CI_BASE_SHA", "ZIZMOR_MIN_SEVERITY", "EXECUTION_ENV")
        if key in os.environ}},
}}
with open(os.environ["CALL_LOG"], "a") as stream:
    stream.write(json.dumps(record) + "\\n")
if tool == "docker" and arguments[:2] == ["compose", "ps"]:
    if os.environ.get("DOCKER_RUNNING") == "1":
        print("node")
    sys.exit(0)
if os.environ.get("EXPECT_JSON") == "1":
    print('{{"report_only": true}}')
sys.exit(int(os.environ["TEST_STATUS"]))
"""
        for tool in (
            "docker", "python3", "yarn", "node", "bash", "make", "ruff", "pyright",
        ):
            path = self.bin / tool
            path.write_text(stub, encoding="utf-8")
            path.chmod(0o755)
        path = self.root / "scripts/check-action-updates.sh"
        path.write_text(stub, encoding="utf-8")
        path.chmod(0o755)

    def run_make(self, target, *variables, env=None, inside=False):
        return subprocess.run(
            [MAKE_COMMAND, "--no-print-directory", f"INSIDE_DOCKER={int(inside)}",
             *variables, target],
            cwd=self.root, env={**self.env, **(env or {})},
            text=True, capture_output=True, check=False,
        )

    def calls(self):
        return [
            json.loads(line)
            for line in self.log.read_text().splitlines()
        ] if self.log.exists() else []

    def test_missing_container_fails_instead_of_running_on_host(self):
        result = self.run_make("lint-ts", env={"DOCKER_RUNNING": "0"})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("make start", result.stderr)
        self.assertTrue(all(call["tool"] == "docker" for call in self.calls()))

    def test_local_command_delegates_to_node_and_propagates_failure(self):
        result = self.run_make("test-ci-summary", env={"TEST_STATUS": "9"})
        self.assertNotEqual(result.returncode, 0)
        calls = self.calls()
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["arguments"],
                         ["compose", "ps", "--status", "running", "--services"])
        self.assertEqual(calls[1]["tool"], "docker")
        self.assertEqual(calls[1]["arguments"][-4:],
                         ["node", "make", "--no-print-directory", "test-ci-summary"])

    def test_ci_and_image_modes_require_their_explicit_context(self):
        for mode, marker in (("ci", "GITHUB_ACTIONS"), ("image", "APP_IMAGE_BUILD")):
            with self.subTest(mode=mode):
                result = self.run_make("lint-ts", f"EXECUTION_ENV={mode}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(marker, result.stderr)
                self.assertEqual(self.calls(), [])
                result = self.run_make(
                    "lint-ts", f"EXECUTION_ENV={mode}",
                    env={marker: "true" if mode == "ci" else "1"},
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.calls()[-1]["tool"], "yarn")
                self.log.unlink()

    def test_container_execution_is_native_and_failure_is_not_hidden(self):
        result = self.run_make("test-ci-summary", inside=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[0]["arguments"], ["scripts/tests/ci-summary.py"])
        self.log.unlink()
        result = self.run_make("test-ci-summary", inside=True, env={"TEST_STATUS": "7"})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.calls()), 1)

    def test_automatic_rebase_is_blocked_outside_guarded_ci(self):
        result = self.run_make("auto-rebase", inside=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("CI-only", result.stderr)
        self.assertEqual(self.calls(), [])

        result = self.run_make(
            "auto-rebase",
            "EXECUTION_ENV=ci",
            inside=True,
            env={"GITHUB_ACTIONS": "true"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[0]["arguments"], ["scripts/ci/auto-rebase.py"])

    def test_python_lint_target_runs_ruff_in_the_container(self):
        result = self.run_make("lint-python", inside=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            [(call["tool"], call["arguments"]) for call in self.calls()],
            [("ruff", ["check", "scripts"])],
        )

    def test_python_typecheck_target_runs_pyright_in_the_container(self):
        result = self.run_make("typecheck-python", inside=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            [(call["tool"], call["arguments"]) for call in self.calls()],
            [("pyright", [])],
        )

    def test_script_regression_inventory_covers_helper_tests_not_host_tests(self):
        result = subprocess.run(
            [
                MAKE_COMMAND,
                "--no-print-directory",
                "--silent",
                "-f",
                str(ROOT / "Makefile"),
                "INSIDE_DOCKER=1",
                "--eval",
                "print-script-test-inventory:;@printf 'suite:%s\\n' "
                "$(SCRIPT_REGRESSION_TESTS); printf 'tool:%s\\n' "
                "$(TOOL_TARGETS); printf 'host:%s\\n' $(HOST_TARGETS)",
                "print-script-test-inventory",
            ],
            cwd=ROOT,
            env=self.env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        suite = {
            line.removeprefix("suite:")
            for line in result.stdout.splitlines()
            if line.startswith("suite:")
        }
        tools = {
            line.removeprefix("tool:")
            for line in result.stdout.splitlines()
            if line.startswith("tool:")
        }
        host = {
            line.removeprefix("host:")
            for line in result.stdout.splitlines()
            if line.startswith("host:")
        }
        expected = {
            target for target in tools
            if target.startswith("test-") and target not in ("test-scripts", "test-headless")
        }
        self.assertEqual(suite, expected)
        self.assertIn("test-docker-images", host)
        self.assertNotIn("test-docker-images", suite)

    def test_json_and_severity_are_forwarded_as_environment_not_shell_source(self):
        payload = '{"build": {"result": "success"}}'
        result = self.run_make(
            "ci-summary", f"CI_NEEDS_JSON={payload}", env={"EXPECT_JSON": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"report_only": True})
        call = self.calls()[-1]
        self.assertEqual(call["env"]["CI_NEEDS_JSON"], payload)
        self.assertIn("CI_NEEDS_JSON", call["arguments"])
        self.assertNotIn(payload, call["arguments"])
        self.log.unlink()
        for value in (None, "", "medium"):
            with self.subTest(severity=value):
                variables = [] if value is None else [f"ZIZMOR_MIN_SEVERITY={value}"]
                result = self.run_make("audit-workflows", *variables)
                self.assertEqual(result.returncode, 0, result.stderr)
                call = self.calls()[-1]
                self.assertEqual("ZIZMOR_MIN_SEVERITY" in call["arguments"],
                                 value is not None)
                if value is not None:
                    self.assertEqual(call["env"]["ZIZMOR_MIN_SEVERITY"], value)
                self.log.unlink()

    def test_script_arguments_are_literal_and_not_executed_by_shell(self):
        value = '"; touch injected; printf "'
        result = self.run_make(
            "classify-ci-changes", f"CI_BASE_SHA={value}",
            "CI_EVENT_NAME=pull_request", "CI_HEAD_SHA=head", inside=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(value, self.calls()[0]["arguments"])
        self.assertFalse((self.root / "injected").exists())

    def test_make_metacharacters_in_data_remain_literal(self):
        value = '{"literal": "$(subst x,y,x) ${HOME}"}'
        result = self.run_make("ci-summary", f"CI_NEEDS_JSON={value}", inside=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[0]["env"]["CI_NEEDS_JSON"], value)

    def test_unit_test_spec_is_optional_and_passed_as_one_literal_argument(self):
        for target, arguments in (
            ("test", ["run", "test", "--watch"]),
            ("test-headless", ["run", "test", "--watch=false"]),
        ):
            for spec in (None, "", "src/**/*.spec.ts", '"; touch injected; "'):
                with self.subTest(target=target, spec=spec):
                    variables = [] if spec is None else [f"SPEC={spec}"]
                    result = self.run_make(target, *variables, inside=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    expected = arguments + ([f"--include={spec}"] if spec else [])
                    self.assertEqual(self.calls()[0]["arguments"], expected)
                    self.assertFalse((self.root / "injected").exists())
                    self.log.unlink()

    def test_unit_test_spec_is_forwarded_to_the_container(self):
        result = self.run_make("test-headless", "SPEC=src/example.spec.ts")
        self.assertEqual(result.returncode, 0, result.stderr)
        arguments = self.calls()[-1]["arguments"]
        self.assertEqual(arguments[arguments.index("SPEC") - 1], "-e")

    def test_host_only_helpers_are_not_run_inside_container(self):
        result = self.run_make("test-docker-images", inside=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(), [])
        result = self.run_make("test-docker-images")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls()[0]["arguments"],
                         ["scripts/tests/docker-images.sh"])

    def test_devcontainer_local_production_task_starts_server_without_docker(self):
        config = json.loads((ROOT / ".devcontainer/devcontainer.json").read_text())
        tasks = config["customizations"]["vscode"]["tasks"]["tasks"]
        task = next(task for task in tasks
                    if task["label"] == "Dev Container: Start Angular (local prod)")
        self.assertEqual(task["command"], "make")
        result = subprocess.run(
            [MAKE_COMMAND, "--no-print-directory", "INSIDE_DOCKER=1", *task["args"]],
            cwd=self.root, env=self.env,
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            [(call["tool"], call["arguments"]) for call in self.calls()],
            [("yarn", ["run", "start-prod"])],
        )

    def test_audit_evidence_records_native_exit_not_make_recipe_status(self):
        result = self.run_make(
            "cve-yarn-audit", inside=True, env={"TEST_STATUS": "1"},
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(
            (self.root / "build/cve-evidence/yarn/exit-code.txt").read_text(), "1\n",
        )

    def test_development_entrypoint_uses_make_and_preserves_command_arguments(self):
        for immutable, target in (("0", "install"), ("1", "install-immutable")):
            with self.subTest(immutable=immutable):
                result = subprocess.run(
                    ["/bin/bash", str(ROOT / "docker-entrypoint-dev.sh"),
                     "node", "argument with spaces"],
                    env={**self.env, "APP_YARN_IMMUTABLE": immutable},
                    text=True, capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    [(call["tool"], call["arguments"]) for call in self.calls()],
                    [("make", [target]), ("node", ["argument with spaces"])],
                )
                self.log.unlink()

    def test_development_entrypoint_does_not_start_after_failed_install(self):
        result = subprocess.run(
            ["/bin/bash", str(ROOT / "docker-entrypoint-dev.sh"), "node"],
            env={**self.env, "TEST_STATUS": "7"},
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 7)
        self.assertEqual([call["tool"] for call in self.calls()], ["make"])

    def test_action_update_findings_remain_informational_but_errors_fail(self):
        for status in ("0", "1", "2", "7"):
            with self.subTest(status=status):
                result = self.run_make(
                    "check-action-updates", inside=True, env={"TEST_STATUS": status},
                )
                self.assertEqual(result.returncode == 0, status in ("0", "1", "2"))

    def test_help_and_dry_run_do_not_contact_docker_or_run_scripts(self):
        result = self.run_make("help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])
        result = self.run_make("test-ci-summary", "-n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [])


if __name__ == "__main__":
    unittest.main()
