#!/usr/bin/env python3
"""
Skill Pull Request Conflict Automation Tests

Usage:
  make test-skill-prs

Details:
  Tests scripts/update-skill-prs.py with temporary Git repositories and mocked
  GitHub responses. Nothing is pushed to GitHub.

Callers:
  Makefile targets test-skill-prs and test-scripts.
"""

import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "update-skill-prs.py"
SPEC = importlib.util.spec_from_file_location("update_skill_prs", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load the skill PR update helper")
AUTOMATION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUTOMATION)

INDEX = ".github/skills/README.md"
INTRO = "# Skills\n\n## Available skills [ᐞ](#table-of-contents)\n\n| Skill | Use when |\n| --- | --- |\n"
FOOTER = "\n## Maintaining skills\n\nKeep entries current.\n"


class SkillMergeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="skill-merge-tests-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.write(INDEX, INTRO + "| [existing](existing/SKILL.md) | Existing. |\n" + FOOTER)
        self.write(".github/skills/existing/SKILL.md", "Existing skill\n")
        self.git("add", ".")
        self.git("commit", "-qm", "Initial")
        self.git("switch", "-qc", "feature")
        self.add_skill("alpha")
        self.git("add", ".")
        self.git("commit", "-qm", "Add alpha")
        self.head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        self.add_skill("beta")
        self.git("add", ".")
        self.git("commit", "-qm", "Add beta")
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *args):
        result = subprocess.run(
            ["git", *args], cwd=self.root, text=True, capture_output=True, check=True,
            env={**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"},
        )
        return result.stdout.strip()

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def add_skill(self, name):
        index = self.root / INDEX
        row = f"| [{name}]({name}/SKILL.md) | {name} guidance. |\n"
        index.write_text(index.read_text(encoding="utf-8").replace(INTRO, INTRO + row), encoding="utf-8")
        self.write(f".github/skills/{name}/SKILL.md", f"{name} skill\n")

    def amend_feature(self, name, content):
        self.git("switch", "-q", "feature")
        self.write(name, content)
        self.git("add", ".")
        self.git("commit", "-qm", "Additional feature change")
        self.head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")

    def test_merges_conflicting_index_without_losing_either_skill(self):
        commit = AUTOMATION.prepare_merge(self.root, self.head, self.base)
        self.assertIsNotNone(commit)
        index = self.git("show", f"{commit}:{INDEX}")
        self.assertEqual(index.count("[alpha](alpha/SKILL.md)"), 1)
        self.assertEqual(index.count("[beta](beta/SKILL.md)"), 1)
        self.assertEqual(index.count("[existing](existing/SKILL.md)"), 1)
        self.assertEqual(self.git("rev-list", "--parents", "-n", "1", commit).split()[1:], [self.head, self.base])
        self.assertEqual(
            set(self.git("diff", "--name-only", self.base, commit).splitlines()),
            {INDEX, ".github/skills/alpha/SKILL.md"},
        )

    def test_merges_multiple_new_skills(self):
        self.git("switch", "-q", "feature")
        self.add_skill("gamma")
        self.git("add", ".")
        self.git("commit", "-qm", "Add gamma")
        self.head = self.git("rev-parse", "HEAD")
        commit = AUTOMATION.prepare_merge(self.root, self.head, self.base)
        index = self.git("show", f"{commit}:{INDEX}")
        for name in ("alpha", "beta", "gamma", "existing"):
            self.assertEqual(index.count(f"[{name}]({name}/SKILL.md)"), 1)

    def test_skips_other_pr_changes(self):
        self.amend_feature("other.txt", "Not a skill\n")
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.prepare_merge(self.root, self.head, self.base)

    def test_skips_modified_index_content(self):
        self.git("switch", "-q", "feature")
        index = self.root / INDEX
        index.write_text(index.read_text(encoding="utf-8").replace("Keep entries current.", "Changed policy."), encoding="utf-8")
        self.git("add", INDEX)
        self.git("commit", "-qm", "Change index policy")
        self.head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.prepare_merge(self.root, self.head, self.base)

    def test_skips_when_base_changed_workflows(self):
        self.write(".github/workflows/example.yml", "name: example\n")
        self.git("add", ".")
        self.git("commit", "-qm", "Add workflow")
        self.base = self.git("rev-parse", "HEAD")
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.prepare_merge(self.root, self.head, self.base)

    def test_skips_skill_already_present_on_base(self):
        self.add_skill("alpha")
        self.git("add", ".")
        self.git("commit", "-qm", "Also add alpha")
        self.base = self.git("rev-parse", "HEAD")
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.prepare_merge(self.root, self.head, self.base)

    def test_skips_symlink_skill(self):
        self.git("switch", "-q", "feature")
        skill = self.root / ".github/skills/alpha/SKILL.md"
        skill.unlink()
        skill.symlink_to("../existing/SKILL.md")
        self.git("add", ".")
        self.git("commit", "-qm", "Replace skill with symlink")
        self.head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.prepare_merge(self.root, self.head, self.base)

    def test_skips_index_mode_change(self):
        self.git("switch", "-q", "feature")
        (self.root / INDEX).chmod(0o755)
        self.git("add", INDEX)
        self.git("commit", "-qm", "Change index mode")
        self.head = self.git("rev-parse", "HEAD")
        self.git("switch", "-q", "main")
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.prepare_merge(self.root, self.head, self.base)

    def test_leaves_clean_merge_alone(self):
        ancestor = self.git("merge-base", self.head, self.base)
        self.assertIsNone(AUTOMATION.prepare_merge(self.root, self.head, ancestor))

    def test_publishes_only_a_fast_forward_to_the_expected_head(self):
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
        self.git("remote", "add", "origin", str(remote))
        self.git("push", "-q", "origin", "feature")
        commit = AUTOMATION.prepare_merge(self.root, self.head, self.base)
        AUTOMATION.push_commit(self.root, "feature", self.head, commit)
        self.assertEqual(self.git("ls-remote", "origin", "refs/heads/feature").split()[0], commit)

    def test_rejects_stale_or_non_descendant_updates(self):
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
        self.git("remote", "add", "origin", str(remote))
        self.git("push", "-q", "origin", "feature")
        commit = AUTOMATION.prepare_merge(self.root, self.head, self.base)
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.push_commit(self.root, "feature", self.head, self.base)
        newer = self.git("commit-tree", f"{commit}^{{tree}}", "-p", commit, "-m", "Newer")
        self.git("push", "-q", "origin", f"{newer}:refs/heads/feature")
        with self.assertRaises(subprocess.CalledProcessError):
            AUTOMATION.push_commit(self.root, "feature", self.head, commit)

    def test_does_not_recreate_deleted_branch(self):
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], check=True)
        self.git("remote", "add", "origin", str(remote))
        self.git("push", "-q", "origin", "feature")
        commit = AUTOMATION.prepare_merge(self.root, self.head, self.base)
        self.git("push", "-q", "origin", ":refs/heads/feature")
        with self.assertRaises(subprocess.CalledProcessError):
            AUTOMATION.push_commit(self.root, "feature", self.head, commit)
        self.assertEqual(self.git("ls-remote", "origin", "refs/heads/feature"), "")


class CandidateTests(unittest.TestCase):
    def test_rejects_forks_closed_prs_and_wrong_base(self):
        pr = {
            "number": 42, "state": "open",
            "head": {"repo": {"full_name": "owner/repo"}, "ref": "feature", "sha": "a" * 40},
            "base": {"ref": "main"},
        }
        self.assertTrue(AUTOMATION.eligible_pr(pr, "owner/repo", "main"))
        for field, value in (("state", "closed"), ("number", 0)):
            with self.subTest(field=field):
                self.assertFalse(AUTOMATION.eligible_pr({**pr, field: value}, "owner/repo", "main"))
        self.assertFalse(AUTOMATION.eligible_pr({**pr, "base": {"ref": "other"}}, "owner/repo", "main"))
        self.assertFalse(AUTOMATION.eligible_pr(
            {**pr, "head": {**pr["head"], "repo": {"full_name": "fork/repo"}}}, "owner/repo", "main",
        ))

    def test_only_accepts_new_skills_and_index(self):
        files = [
            {"filename": INDEX, "status": "modified"},
            {"filename": ".github/skills/alpha/SKILL.md", "status": "added"},
        ]
        self.assertTrue(AUTOMATION.supported_files(files))
        self.assertFalse(AUTOMATION.supported_files([files[1]]))
        self.assertFalse(AUTOMATION.supported_files([
            files[0], {"filename": ".github/workflows/main.yml", "status": "modified"},
        ]))
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.supported_files(files + [{"filename": ".github/workflows/main.yml", "status": "modified"}])
        with self.assertRaises(AUTOMATION.UnsafeMerge):
            AUTOMATION.supported_files(files + [files[0]])


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.head = "a" * 40
        self.base = "b" * 40
        self.commit = "c" * 40
        self.pr = {
            "number": 42, "state": "open",
            "head": {"repo": {"full_name": "owner/repo"}, "ref": "feature", "sha": self.head},
            "base": {"ref": "main"},
        }
        self.files = [
            {"filename": INDEX, "status": "modified"},
            {"filename": ".github/skills/alpha/SKILL.md", "status": "added"},
        ]
        self.remote_base = self.base

    def fake_git(self, repo, *args, **kwargs):
        if args[:2] == ("remote", "get-url"):
            output = "https://github.com/owner/repo\n"
        elif args[:2] == ("rev-parse", "refs/remotes/skill-update/base"):
            output = self.base + "\n"
        elif args[:2] == ("rev-parse", "refs/remotes/skill-update/pr-42"):
            output = self.head + "\n"
        elif args[0] == "ls-remote":
            output = self.remote_base + "\trefs/heads/main\n"
        else:
            output = ""
        return subprocess.CompletedProcess(args, 0, stdout=output, stderr="")

    def fake_api(self, path, paginate=False):
        if "/pulls?" in path:
            return [self.pr]
        if "/files?" in path:
            return self.files
        return self.pr

    def test_updates_a_verified_candidate(self):
        with mock.patch.object(AUTOMATION, "git", side_effect=self.fake_git), \
             mock.patch.object(AUTOMATION, "gh_api", side_effect=self.fake_api), \
             mock.patch.object(AUTOMATION, "prepare_merge", return_value=self.commit), \
             mock.patch.object(AUTOMATION, "push_commit") as push:
            AUTOMATION.run(Path("."), "owner/repo", "main")
        push.assert_called_once_with(Path("."), "feature", self.head, self.commit)

    def test_does_not_push_after_base_or_pr_changes(self):
        with mock.patch.object(AUTOMATION, "git", side_effect=self.fake_git), \
             mock.patch.object(AUTOMATION, "gh_api", side_effect=self.fake_api), \
             mock.patch.object(AUTOMATION, "prepare_merge", return_value=self.commit), \
             mock.patch.object(AUTOMATION, "push_commit") as push:
            self.remote_base = "d" * 40
            with self.assertRaises(RuntimeError):
                AUTOMATION.run(Path("."), "owner/repo", "main")
            push.assert_not_called()
            self.remote_base = self.base
            original = self.pr
            def changed_pr(path, paginate=False):
                result = self.fake_api(path, paginate)
                if path.endswith("/pulls/42"):
                    return {**original, "state": "closed"}
                return result
            with mock.patch.object(AUTOMATION, "gh_api", side_effect=changed_pr):
                with self.assertRaises(RuntimeError):
                    AUTOMATION.run(Path("."), "owner/repo", "main")
            push.assert_not_called()


if __name__ == "__main__":
    unittest.main()
