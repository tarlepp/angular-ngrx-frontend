#!/usr/bin/env python3
"""
Skill Pull Request Conflict Automation

Usage:
  make EXECUTION_ENV=ci update-skill-prs
  Publishes commits. Do not run it locally without an explicit permission.

Inputs:
  No arguments. Uses the Git repository in the current working directory.

Environment:
  GITHUB_REPOSITORY  Repository as owner/name. Must match the origin remote.
  DEFAULT_BRANCH     Branch that the pull requests target.
  GH_TOKEN           Used by GitHub CLI, unless it is already authenticated.
  GIT_CONFIG_GLOBAL  Git configuration that is used for network access.
                     Defaults to ~/.gitconfig.

Details:
  Resolves conflicts in .github/skills/README.md for open pull requests of
  this repository that only add new skills. Every other change or conflict is
  skipped and reported. See scripts/README.md for the exact scope.

Requirements:
  Git, GitHub CLI, and Python 3 with its standard library.

Effects:
  Fetches branches, creates merge commits without changing the working tree,
  and pushes those to the pull request branches, if the branches have not
  changed. Uses the network.

Exit Status:
  0  Every eligible pull request was updated or did not need it.
  1  A pull request needs attention, or the run could not be completed.

Callers:
  Makefile target update-skill-prs, used by
  .github/workflows/skill-pr-conflicts.yml.
  Regression coverage: make test-skill-prs and make test-scripts.
"""

import difflib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any
from urllib.parse import quote


INDEX = ".github/skills/README.md"
SKILL_PATH = re.compile(r"^\.github/skills/([a-z0-9]+(?:-[a-z0-9]+)*)/SKILL\.md$")
SKILL_ROW = re.compile(r"^\| \[([a-z0-9]+(?:-[a-z0-9]+)*)\]\(\1/SKILL\.md\) \| [^|\n]+ \|\n$")
TABLE_HEADER = "| Skill | Use when |\n"
TABLE_SEPARATOR = "| --- | --- |\n"


class UnsafeMerge(Exception):
    pass


def git(repo, *args, input_text=None, extra_env=None, check=True):
    env = {
        **os.environ,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_TERMINAL_PROMPT": "0",
    }
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "core.hooksPath=/dev/null", *args],
        input=input_text, text=True, capture_output=True, env=env, check=check,
    )


def skill_table(text):
    lines = text.splitlines(keepends=True)
    if lines.count("## Available skills [ᐞ](#table-of-contents)\n") != 1:
        raise UnsafeMerge("Missing or ambiguous skill section")
    section = lines.index("## Available skills [ᐞ](#table-of-contents)\n")
    end = next((i for i in range(section + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    headers = [i for i in range(section, end) if lines[i] == TABLE_HEADER]
    if len(headers) != 1 or headers[0] + 1 >= end or lines[headers[0] + 1] != TABLE_SEPARATOR:
        raise UnsafeMerge("Missing or ambiguous skill table")
    start = headers[0] + 2
    stop = start
    rows = {}
    while stop < end and lines[stop].startswith("|"):
        match = SKILL_ROW.fullmatch(lines[stop])
        if not match or match[1] in rows:
            raise UnsafeMerge("Invalid or duplicate skill row")
        rows[match[1]] = lines[stop]
        stop += 1
    if any(line.startswith("|") for line in lines[stop:end]):
        raise UnsafeMerge("Unexpected extra table in skill section")
    return lines, rows, stop


def prepare_merge(repo, head, base):
    ancestor = git(repo, "merge-base", head, base).stdout.strip()
    changes = git(repo, "diff", "--name-status", "-z", "--no-renames", ancestor, head).stdout.split("\0")
    changes = [value for value in changes if value]
    if len(changes) % 2:
        raise UnsafeMerge("Unexpected branch change listing")
    skills = {}
    index_modified = False
    for status, path in zip(changes[::2], changes[1::2]):
        match = SKILL_PATH.fullmatch(path)
        if status == "M" and path == INDEX:
            index_modified = True
        elif status == "A" and match:
            skills[match[1]] = path
        else:
            raise UnsafeMerge("PR changes files outside the supported skill scope")
    if not index_modified or not skills:
        raise UnsafeMerge("PR must only add indexed skill files")
    for revision in (ancestor, head, base):
        metadata = git(repo, "ls-tree", revision, "--", INDEX).stdout.strip()
        if not metadata.startswith("100644 blob "):
            raise UnsafeMerge("Skill index is not a regular file")

    workflow_changes = git(repo, "diff", "--name-only", head, base, "--", ".github/workflows").stdout
    if workflow_changes:
        raise UnsafeMerge("Workflow files differ from the base branch")

    merge = git(repo, "merge-tree", "--write-tree", "--name-only", "-z", head, base, check=False)
    if merge.returncode == 0:
        return None
    if merge.returncode != 1:
        raise RuntimeError(f"Unable to calculate merge: {merge.stderr.strip()}")
    fields = merge.stdout.split("\0")
    conflict_paths = fields[1:fields.index("", 1)]
    if conflict_paths != [INDEX]:
        raise UnsafeMerge("Merge has conflicts outside the skill index")

    old_index = git(repo, "show", f"{ancestor}:{INDEX}").stdout
    head_index = git(repo, "show", f"{head}:{INDEX}").stdout
    base_index = git(repo, "show", f"{base}:{INDEX}").stdout
    old_lines, old_rows, _ = skill_table(old_index)
    head_lines, head_rows, _ = skill_table(head_index)
    base_lines, base_rows, insertion = skill_table(base_index)
    if set(head_rows) - set(old_rows) != set(skills) or set(old_rows) - set(head_rows):
        raise UnsafeMerge("Index additions do not match added skill files")
    if set(skills) & set(base_rows):
        raise UnsafeMerge("A new skill already exists in the base index")
    additions = []
    for operation, old_start, old_end, new_start, new_end in difflib.SequenceMatcher(
        a=old_lines, b=head_lines, autojunk=False,
    ).get_opcodes():
        if operation == "equal":
            continue
        if operation != "insert":
            raise UnsafeMerge("PR changes existing index content")
        additions.extend(head_lines[new_start:new_end])
    if len(additions) != len(skills) or set(additions) != {head_rows[name] for name in skills}:
        raise UnsafeMerge("PR has non-skill index changes")

    objects = {}
    for name, path in skills.items():
        metadata = git(repo, "ls-tree", head, "--", path).stdout.strip()
        if not metadata.startswith("100644 blob "):
            raise UnsafeMerge(f"Skill is not a regular file: {path}")
        if git(repo, "cat-file", "-e", f"{base}:{path}", check=False).returncode == 0:
            raise UnsafeMerge(f"Skill already exists on the base: {name}")
        objects[path] = metadata.split()[2]

    resolved = "".join(base_lines[:insertion] + additions + base_lines[insertion:])
    with tempfile.TemporaryDirectory(prefix="skill-index-") as directory:
        env = {"GIT_INDEX_FILE": str(Path(directory) / "index")}
        git(repo, "read-tree", base, extra_env=env)
        blob = git(repo, "hash-object", "-w", "--stdin", input_text=resolved).stdout.strip()
        objects[INDEX] = blob
        for path, oid in objects.items():
            git(repo, "update-index", "--add", "--cacheinfo", f"100644,{oid},{path}", extra_env=env)
        tree = git(repo, "write-tree", extra_env=env).stdout.strip()
    author = {
        "GIT_AUTHOR_NAME": "github-actions[bot]",
        "GIT_AUTHOR_EMAIL": "41898282+github-actions[bot]@users.noreply.github.com",
        "GIT_COMMITTER_NAME": "github-actions[bot]",
        "GIT_COMMITTER_EMAIL": "41898282+github-actions[bot]@users.noreply.github.com",
    }
    return git(
        repo, "-c", "commit.gpgsign=false", "commit-tree", tree, "-p", head, "-p", base,
        input_text="Merge base branch into skill PR\n\nCo-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>\n",
        extra_env=author,
    ).stdout.strip()


def push_commit(repo, branch, expected_head, commit):
    ref = f"refs/heads/{branch}"
    if git(repo, "check-ref-format", ref, check=False).returncode != 0:
        raise UnsafeMerge("Invalid branch name")
    parents = git(repo, "rev-list", "--parents", "-n", "1", commit).stdout.split()
    if len(parents) != 3 or parents[1] != expected_head:
        raise UnsafeMerge("Prepared commit does not preserve the expected PR head")
    if git(repo, "merge-base", "--is-ancestor", expected_head, commit, check=False).returncode != 0:
        raise UnsafeMerge("Prepared commit is not a fast-forward")
    git(
        repo, "push", f"--force-with-lease={ref}:{expected_head}", "origin", f"{commit}:{ref}",
        extra_env=network_env(),
    )


def network_env():
    return {"GIT_CONFIG_GLOBAL": os.environ.get("GIT_CONFIG_GLOBAL", str(Path.home() / ".gitconfig"))}


def gh_api(path, paginate=False) -> Any:
    args = ["gh", "api"]
    if paginate:
        args.extend(["--paginate", "--slurp"])
    result = subprocess.run([*args, path], text=True, capture_output=True, check=True)
    data = json.loads(result.stdout)
    if paginate:
        if not isinstance(data, list) or not all(isinstance(page, list) for page in data):
            raise RuntimeError("Unexpected paginated GitHub API response")
        return [item for page in data for item in page]
    return data


def eligible_pr(pr, repository, base):
    head = pr.get("head") or {}
    source = head.get("repo") or {}
    target = pr.get("base") or {}
    return (
        pr.get("state") == "open"
        and source.get("full_name", "").lower() == repository.lower()
        and target.get("ref") == base
        and head.get("ref") != base
        and isinstance(head.get("ref"), str)
        and re.fullmatch(r"[0-9a-f]{40,64}", head.get("sha", "")) is not None
        and isinstance(pr.get("number"), int)
        and pr["number"] > 0
    )


def supported_files(files: list[dict[str, Any]]) -> bool:
    if not any(item.get("filename") == INDEX for item in files):
        return False
    if not any(
        SKILL_PATH.fullmatch(item.get("filename", "")) and item.get("status") == "added"
        for item in files
    ):
        return False
    paths = [item.get("filename") for item in files]
    if len(paths) != len(set(paths)):
        raise UnsafeMerge("Duplicate paths in PR file listing")
    for item in files:
        path = item.get("filename", "")
        status = item.get("status")
        if path == INDEX and status == "modified":
            continue
        if SKILL_PATH.fullmatch(path) and status == "added":
            continue
        raise UnsafeMerge("PR changes files outside the supported skill scope")
    return True


def run(repo, repository, base):
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", repository) or ".." in repository:
        raise RuntimeError("Invalid repository name")
    if git(repo, "check-ref-format", f"refs/heads/{base}", check=False).returncode != 0:
        raise RuntimeError("Invalid base branch")
    remote = git(repo, "remote", "get-url", "origin").stdout.strip().removesuffix(".git")
    if remote.lower() != f"https://github.com/{repository}".lower():
        raise RuntimeError("Origin does not match the GitHub repository")
    base_ref = f"refs/heads/{base}"
    git(repo, "fetch", "--no-tags", "--no-recurse-submodules", "origin",
        f"+{base_ref}:refs/remotes/skill-update/base", extra_env=network_env())
    base_sha = git(repo, "rev-parse", "refs/remotes/skill-update/base").stdout.strip()
    prs = gh_api(f"repos/{repository}/pulls?state=open&base={quote(base, safe='')}&per_page=100", paginate=True)
    failures = 0
    for pr in prs:
        if not eligible_pr(pr, repository, base):
            continue
        number = pr["number"]
        branch = pr["head"]["ref"]
        expected = pr["head"]["sha"]
        try:
            files = gh_api(f"repos/{repository}/pulls/{number}/files?per_page=100", paginate=True)
            if not supported_files(files):
                continue
            if git(repo, "check-ref-format", f"refs/heads/{branch}", check=False).returncode != 0:
                raise UnsafeMerge("Invalid PR branch")
            git(repo, "fetch", "--no-tags", "--no-recurse-submodules", "origin",
                f"+refs/heads/{branch}:refs/remotes/skill-update/pr-{number}", extra_env=network_env())
            actual = git(repo, "rev-parse", f"refs/remotes/skill-update/pr-{number}").stdout.strip()
            if actual != expected:
                raise UnsafeMerge("PR head changed; retry with fresh metadata")
            commit = prepare_merge(repo, expected, base_sha)
            if commit is None:
                print(f"#{number}: already mergeable; unchanged")
                continue
            fresh = gh_api(f"repos/{repository}/pulls/{number}")
            if not eligible_pr(fresh, repository, base) or fresh["head"]["sha"] != expected or fresh["head"]["ref"] != branch:
                raise UnsafeMerge("PR changed before publication")
            remote_base = git(repo, "ls-remote", "--heads", "origin", base_ref, extra_env=network_env()).stdout.split()
            if not remote_base or remote_base[0] != base_sha:
                raise UnsafeMerge("Base changed; retry with the latest base")
            push_commit(repo, branch, expected, commit)
            print(f"#{number}: resolved skill-index conflict")
        except UnsafeMerge as error:
            failures += 1
            print(f"#{number}: skipped: {error}", file=sys.stderr)
        except subprocess.CalledProcessError:
            failures += 1
            print(f"#{number}: failed to inspect or update the PR", file=sys.stderr)
    if failures:
        raise RuntimeError(f"{failures} PR(s) require attention; see the messages above")


if __name__ == "__main__":
    try:
        run(Path.cwd(), os.environ["GITHUB_REPOSITORY"], os.environ["DEFAULT_BRANCH"])
    except (KeyError, RuntimeError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        print(f"Skill PR update failed: {error}", file=sys.stderr)
        sys.exit(1)
