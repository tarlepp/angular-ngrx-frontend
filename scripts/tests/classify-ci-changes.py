#!/usr/bin/env python3
"""
CI Change Classification Tests

Usage:
  make test-ci-classification

Details:
  Tests scripts/classify-ci-changes.py in a temporary Git repository. Does not
  use the network.

Callers:
  Makefile targets test-ci-classification and test-scripts.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "classify-ci-changes.py"
GIT = shutil.which("git")
if GIT is None:
    raise RuntimeError("git is required to run the CI classification tests")
GIT_COMMAND = GIT


class CiChangeClassificationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = {
            key: value for key, value in os.environ.items()
            if not key.startswith("GIT_")
        }
        self.env.update({
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_AUTHOR_NAME": "CI fixture",
            "GIT_AUTHOR_EMAIL": "ci@example.invalid",
            "GIT_COMMITTER_NAME": "CI fixture",
            "GIT_COMMITTER_EMAIL": "ci@example.invalid",
        })
        self.git("init", "--quiet", "--initial-branch=fixture")
        for path in ("README.md", "CLAUDE.md", "doc/guide.md"):
            self.write(path, "Original documentation\n")
        self.base = self.commit()

    def git(self, *arguments):
        return subprocess.run(
            [GIT_COMMAND, "-c", "core.hooksPath=/dev/null", "-c",
             "commit.gpgSign=false", *arguments],
            cwd=self.repo, env=self.env, text=True, capture_output=True,
            check=True,
        ).stdout.strip()

    def write(self, name, content="Changed documentation\n"):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "Fixture change")
        return self.git("rev-parse", "HEAD")

    def classify(self, head, *, base=None, event="pull_request", env=None):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--event", event,
             "--base", self.base if base is None else base, "--head", head],
            cwd=self.repo, env=self.env if env is None else env,
            text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("\x1b[", result.stdout)
        report = json.loads(result.stdout)
        self.assertIs(report["report_only"], True)
        self.assertEqual(report["event"], event)
        self.assertEqual(report["base_sha"], self.base if base is None else base)
        self.assertEqual(report["head_sha"], head)
        self.assertTrue(report["reason"])
        return report

    def test_allowlisted_regular_documentation_is_only_a_candidate(self):
        paths = [
            "README.md", "CLAUDE.md", "doc/guide.md",
            "doc/nested/-space | and\nnewline.md",
        ]
        for path in paths:
            self.write(path)
        head = self.commit()
        report = self.classify(head)
        self.assertEqual(report["classification"], "docs-only-candidate")
        self.assertCountEqual(report["changed_paths"], paths)
        self.assertEqual(report["merge_base_sha"], self.base)

    def test_nonallowlisted_or_mixed_inputs_require_full_ci(self):
        for name in (
            "src/assets/guide.md", "src/app/example.ts", "src/app/example.html",
            "src/assets/i18n/en.json", "other/style.scss", "package.json",
            "yarn.lock", ".yarnrc.yml", ".yarn/patches/example.patch",
            "angular.json", "tsconfig.json", "tsconfig.spec.json", "Dockerfile",
            ".dockerignore", ".github/workflows/main.yml", "scripts/helper.py",
            "AGENTS.md", "SECURITY.md", "other.md", "doc/example.MD",
        ):
            with self.subTest(path=name):
                base = self.git("rev-parse", "HEAD")
                self.write("README.md", f"Documentation for {name}\n")
                self.write(name)
                report = self.classify(self.commit(), base=base)
                self.assertEqual(report["classification"], "full")
                self.assertCountEqual(report["changed_paths"], ["README.md", name])
                self.assertIn("allowlist", report["reason"])

    def test_pushes_and_unknown_events_never_recommend_selection(self):
        self.write("README.md")
        head = self.commit()
        for event in ("push", "merge_group", "workflow_dispatch", ""):
            with self.subTest(event=event):
                report = self.classify(head, event=event)
                self.assertEqual(report["classification"], "full")
                self.assertIsNone(report["merge_base_sha"])
                self.assertIn("event", report["reason"])

    def test_empty_diff_requires_full_ci(self):
        report = self.classify(self.base)
        self.assertEqual(report["classification"], "full")
        self.assertEqual(report["changed_paths"], [])
        self.assertIn("empty", report["reason"])

    def test_symbolic_missing_and_noncommit_revisions_require_full_ci(self):
        blob = self.git("rev-parse", "HEAD:README.md")
        for base, head in (
            ("HEAD", self.base), (self.base, "HEAD"),
            ("", self.base), (self.base, "0" * 40),
            (blob, self.base), (self.base, blob),
        ):
            with self.subTest(base=base, head=head):
                report = self.classify(head, base=base)
                self.assertEqual(report["classification"], "full")

    def test_missing_sha_arguments_report_full_ci(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--event", "pull_request"],
            cwd=self.repo, env=self.env, text=True, capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["classification"], "full")
        self.assertIsNone(report["base_sha"])
        self.assertIsNone(report["head_sha"])
        self.assertIn("SHA", report["reason"])

    def test_sha256_commit_prefixes_are_not_accepted_as_full_shas(self):
        self.repo = self.root / "sha256"
        self.repo.mkdir()
        self.git("init", "--quiet", "--object-format=sha256")
        self.write("README.md", "Original\n")
        self.base = self.commit()
        self.write("README.md")
        head = self.commit()
        report = self.classify(head)
        self.assertEqual(report["classification"], "docs-only-candidate")
        for base, head_sha in ((self.base[:40], head), (self.base, head[:40])):
            with self.subTest(base=base, head=head_sha):
                report = self.classify(head_sha, base=base)
                self.assertEqual(report["classification"], "full")

    def test_target_branch_advances_do_not_become_pr_changes(self):
        self.git("switch", "--quiet", "--create", "nondefault-target")
        self.write("src/app/target-only.ts")
        target = self.commit()
        self.git("switch", "--quiet", "--create", "pr-head", self.base)
        self.write("doc/guide.md")
        report = self.classify(self.commit(), base=target)
        self.assertEqual(report["classification"], "docs-only-candidate")
        self.assertEqual(report["merge_base_sha"], self.base)
        self.assertEqual(report["changed_paths"], ["doc/guide.md"])

    def test_multiple_merge_bases_require_full_ci(self):
        self.write("README.md", "Left branch\n")
        left = self.commit()
        self.git("switch", "--quiet", "--create", "right", self.base)
        self.write("doc/guide.md", "Right branch\n")
        right = self.commit()
        left_merge = self.git(
            "commit-tree", self.git("rev-parse", f"{left}^{{tree}}"),
            "-p", left, "-p", right, "-m", "Left merge fixture",
        )
        right_merge = self.git(
            "commit-tree", self.git("rev-parse", f"{right}^{{tree}}"),
            "-p", right, "-p", left, "-m", "Right merge fixture",
        )
        report = self.classify(right_merge, base=left_merge)
        self.assertEqual(report["classification"], "full")
        self.assertIn("unique", report["reason"])

    def test_replacement_objects_cannot_hide_application_changes(self):
        self.write("src/app/example.ts")
        application_head = self.commit()
        self.git("switch", "--quiet", "--create", "docs", self.base)
        self.write("README.md")
        documentation_head = self.commit()
        self.git("replace", application_head, documentation_head)
        report = self.classify(application_head)
        self.assertEqual(report["classification"], "full")
        self.assertEqual(report["changed_paths"], ["src/app/example.ts"])

    def test_unrelated_or_shallow_history_requires_full_ci(self):
        self.git("switch", "--quiet", "--orphan", "unrelated")
        self.write("README.md")
        report = self.classify(self.commit())
        self.assertEqual(report["classification"], "full")
        self.assertIn("Git merge-base", report["reason"])
        (self.repo / ".git" / "shallow").write_text(
            report["head_sha"] + "\n", encoding="ascii",
        )
        report = self.classify(report["head_sha"])
        self.assertEqual(report["classification"], "full")
        self.assertIn("history", report["reason"])

    def test_documentation_deletions_and_renames_require_full_ci(self):
        self.git("mv", "doc/guide.md", "doc/renamed.md")
        renamed_head = self.commit()
        report = self.classify(renamed_head)
        self.assertEqual(report["classification"], "full")
        self.assertIn("change status", report["reason"])
        self.assertIn("doc/guide.md", report["changed_paths"])
        self.assertIn("doc/renamed.md", report["changed_paths"])
        (self.repo / "README.md").unlink()
        report = self.classify(self.commit(), base=renamed_head)
        self.assertEqual(report["classification"], "full")
        self.assertEqual(report["changed_paths"], ["README.md"])

    def test_symlinks_submodules_and_mode_changes_require_full_ci(self):
        path = self.repo / "doc" / "link.md"
        path.symlink_to("../README.md")
        report = self.classify(self.commit())
        self.assertEqual(report["classification"], "full")
        self.assertIn("mode", report["reason"])
        path.unlink()
        path.write_text("Regular file\n", encoding="utf-8")
        regular_base = self.commit()
        path.chmod(0o755)
        report = self.classify(self.commit(), base=regular_base)
        self.assertEqual(report["classification"], "full")
        self.git("update-index", "--add", "--cacheinfo",
                 f"160000,{self.base},doc/submodule.md")
        self.git("commit", "--quiet", "-m", "Gitlink fixture")
        report = self.classify(self.git("rev-parse", "HEAD"))
        self.assertEqual(report["classification"], "full")

    def test_git_failures_and_unavailable_executable_are_reported_as_full(self):
        bin_path = self.root / "bin"
        bin_path.mkdir()
        env = {**self.env, "PATH": str(bin_path)}
        report = self.classify(self.base, env=env)
        self.assertEqual(report["classification"], "full")
        self.assertIn("Git", report["reason"])
        stub = bin_path / "git"
        stub.write_text("#!/bin/sh\nexit 27\n", encoding="ascii")
        stub.chmod(0o755)
        report = self.classify(self.base, env=env)
        self.assertEqual(report["classification"], "full")
        self.assertIn("27", report["reason"])

    def test_unreadable_or_truncated_diff_is_not_a_documentation_candidate(self):
        bin_path = self.root / "bin"
        bin_path.mkdir()
        stub = bin_path / "git"
        env = {**self.env, "PATH": str(bin_path)}
        for raw in (
            b"malformed",
            b":100644 100644 " + b"0" * 40 + b" " + b"1" * 40 + b" M\0",
            b":100644 100644 " + b"0" * 40 + b" " + b"1" * 40
            + b" M\0doc/\xff.md\0",
        ):
            with self.subTest(raw=raw):
                stub.write_text(
                    f"#!{sys.executable}\n"
                    "import os, sys\n"
                    "assert os.environ.get('GIT_NO_LAZY_FETCH') == '1'\n"
                    "if 'diff' in sys.argv[1:]:\n"
                    f"    os.write(1, {raw!r})\n"
                    "else:\n"
                    f"    os.execv({GIT!r}, [{GIT!r}, *sys.argv[1:]])\n",
                    encoding="ascii",
                )
                stub.chmod(0o755)
                report = self.classify(self.base, env=env)
                self.assertEqual(report["classification"], "full")
                self.assertIn("diff", report["reason"])

    def test_classifier_does_not_modify_checkout_or_report_uncommitted_changes(self):
        self.write("doc/guide.md")
        head = self.commit()
        self.write("src/app/uncommitted.ts")
        before = (
            self.git("symbolic-ref", "HEAD"), self.git("rev-parse", "HEAD"),
            self.git("status", "--porcelain"),
        )
        report = self.classify(head)
        self.assertEqual(report["classification"], "docs-only-candidate")
        self.assertEqual(report["changed_paths"], ["doc/guide.md"])
        self.assertEqual(before, (
            self.git("symbolic-ref", "HEAD"), self.git("rev-parse", "HEAD"),
            self.git("status", "--porcelain"),
        ))

    def test_invalid_cli_usage_fails_without_a_partial_report(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--unexpected"],
            cwd=self.repo, env=self.env, text=True, capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("usage:", result.stderr)


if __name__ == "__main__":
    unittest.main()
