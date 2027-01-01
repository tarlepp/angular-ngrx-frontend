#!/usr/bin/env python3
"""
Dependabot Pull Request Consolidation

Usage:
  make EXECUTION_ENV=ci prepare-dependabot-consolidation
  Works only in GitHub Actions, on the default branch.

Inputs:
  No arguments.

Environment:
  GITHUB_ACTIONS           Must be true.
  EXECUTION_ENV            Must be ci.
  GITHUB_REF               Must be the default branch.
  GH_REPO                  Repository as owner/name.
  DEFAULT_BRANCH           Default branch of the repository.
  GH_TOKEN                 Token for reading pull requests.
  DEPENDABOT_ALERTS_TOKEN  Token for reading Dependabot alerts.
  GITHUB_STEP_SUMMARY      File where the report is appended.
  GITHUB_OUTPUT            File for the has-changes and pr-body outputs.

Details:
  Merges open Dependabot pull requests, whose checks have passed, to one local
  branch, and prepares a report and a pull request description. Pull requests
  that changed, conflict or have failing checks are left out with a reason.

Requirements:
  Git, GitHub CLI, and Python 3 with its standard library.

Effects:
  Resets the default branch of this checkout to the latest remote commit, sets
  the Git user, and creates merge commits. Reads GitHub over the network. Does
  not push or open pull requests; later steps of the workflow do that.

Exit Status:
  0  The report and outputs were written, also when there is nothing to merge.
  2  The environment is invalid, or Git or GitHub failed.

Callers:
  Makefile target prepare-dependabot-consolidation, used by
  .github/workflows/dependency-pr-consolidation.yml.
  Regression coverage: make test-dependency-pr-consolidation and
  make test-scripts.
"""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid


PREFIX = "Chore(deps):"
DEPENDABOT = "app/dependabot"
PULL_LIMIT = 1000
ALERT_PAGE_SIZE = 100
ALERT_LIMIT = 1000
REPOSITORY = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\Z")
SHA = re.compile(r"(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})\Z")
GHSA = re.compile(r"GHSA-[23456789cfghjmpqrvwx]{4}-[23456789cfghjmpqrvwx]{4}-[23456789cfghjmpqrvwx]{4}\Z")
UPDATE_TITLE = re.compile(r"\bBump\s+(.+?)\s+from\s+([^\s]+)\s+to\s+([^\s]+)")
BRANCH = re.compile(r"[A-Za-z0-9._/-]+\Z")


class ConsolidationError(Exception):
    pass


def command(arguments, *, cwd=None, check=True, env=None):
    command_env = os.environ.copy()
    if env is not None:
        command_env.update(env)
    try:
        result = subprocess.run(
            arguments,
            cwd=cwd,
            env=command_env,
            text=True,
            capture_output=True,
            check=False,
            timeout=180,
        )
    except (OSError, UnicodeDecodeError, subprocess.TimeoutExpired) as error:
        raise ConsolidationError(f"Command failed: {error}") from error
    if check and result.returncode:
        detail = result.stderr.strip()
        tokens = {os.environ.get("GH_TOKEN")}
        if env is not None:
            tokens.add(env.get("GH_TOKEN"))
        for token in tokens:
            if token:
                detail = detail.replace(token, "[REDACTED]")
        detail = " ".join(detail.split())[:500]
        suffix = f": {detail}" if detail else ""
        raise ConsolidationError(
            f"Command failed (exit {result.returncode}): {arguments[0]}{suffix}"
        )
    return result


def json_command(arguments):
    result = command(arguments)
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise ConsolidationError("GitHub returned invalid JSON") from error


def validate_repository(repository):
    if not REPOSITORY.fullmatch(repository) or any(
        part in (".", "..") for part in repository.split("/")
    ):
        raise ConsolidationError("GH_REPO must identify an owner/repository")


def list_pull_requests(repository):
    pulls = json_command([
        "gh", "pr", "list", "--repo", repository, "--state", "open",
        "--limit", str(PULL_LIMIT),
        "--json",
        "number,title,author,baseRefName,headRefName,headRefOid,url,body,statusCheckRollup",
    ])
    if not isinstance(pulls, list):
        raise ConsolidationError("GitHub returned an invalid pull request list")
    if len(pulls) >= PULL_LIMIT:
        raise ConsolidationError("Pull request list reached the limit; report may be incomplete")
    return pulls


def list_dependabot_alerts(repository, token):
    endpoint = (
        f"repos/{repository}/dependabot/alerts"
        f"?state=open&per_page={ALERT_PAGE_SIZE}"
    )
    result = command([
        "gh", "api", "--paginate", "--jq", ".[] | @json", endpoint,
    ], env={"GH_TOKEN": token})
    alerts = []
    for line in result.stdout.splitlines():
        try:
            alerts.append(json.loads(line))
        except json.JSONDecodeError as error:
            raise ConsolidationError("GitHub returned invalid Dependabot alert metadata") from error
        if len(alerts) >= ALERT_LIMIT:
            raise ConsolidationError(
                "Dependabot alert list reached the limit; report may be incomplete"
            )
    return [validate_alert(alert) for alert in alerts]


def validate_alert(alert):
    if not isinstance(alert, dict):
        raise ConsolidationError("GitHub returned invalid Dependabot alert metadata")
    dependency = alert.get("dependency")
    package = dependency.get("package") if isinstance(dependency, dict) else None
    advisory = alert.get("security_advisory")
    vulnerability = alert.get("security_vulnerability")
    if not isinstance(package, dict) or not isinstance(advisory, dict):
        raise ConsolidationError("GitHub returned incomplete Dependabot alert metadata")
    name = package.get("name")
    ghsa = advisory.get("ghsa_id")
    severity = advisory.get("severity")
    patched = vulnerability.get("first_patched_version") if isinstance(
        vulnerability, dict
    ) else None
    patched_version = patched.get("identifier") if isinstance(patched, dict) else None
    if (
        not isinstance(name, str) or not name
        or not isinstance(ghsa, str) or not GHSA.fullmatch(ghsa)
        or severity not in ("critical", "high", "medium", "moderate", "low")
        or (patched_version is not None and not isinstance(patched_version, str))
    ):
        raise ConsolidationError("GitHub returned invalid Dependabot alert metadata")
    return {
        "package": name,
        "ghsa": ghsa,
        "severity": severity,
        "patched_version": patched_version,
    }


def parse_updates(title, body):
    updates = []
    for line in body.splitlines():
        if not line.startswith("| ["):
            continue
        columns = [column.strip() for column in line.strip().strip("|").split("|")]
        if len(columns) < 3:
            continue
        package_match = re.match(r"\[([^\]]+)\]", columns[0])
        if package_match:
            updates.append({
                "package": package_match.group(1),
                "from": columns[1].strip("`"),
                "to": columns[2].strip("`"),
            })
    if updates:
        return updates
    match = UPDATE_TITLE.search(title)
    if match:
        return [{"package": match.group(1), "from": match.group(2), "to": match.group(3)}]
    return []


def normalized_check(check):
    if not isinstance(check, dict):
        return None
    check_type = check.get("__typename")
    if check_type == "CheckRun":
        name = check.get("name")
        state = (
            check.get("conclusion")
            if check.get("status") == "COMPLETED"
            else check.get("status")
        )
    elif check_type == "StatusContext":
        name = check.get("context")
        state = check.get("state")
    else:
        return None
    if not isinstance(name, str) or not name or not isinstance(state, str):
        return None
    return name, state.upper()


def check_failure_reason(pull):
    raw_checks = pull.get("statusCheckRollup")
    if not isinstance(raw_checks, list) or not raw_checks:
        return "security and quality checks are unavailable"
    checks = []
    for raw_check in raw_checks:
        check = normalized_check(raw_check)
        if check is None:
            return "GitHub returned an unrecognized check result"
        checks.append(check)
    if not checks:
        return "security and quality checks are unavailable"
    if not any(name == "dependency-review" for name, _ in checks):
        return "dependency-review result is unavailable"
    failures = [
        f"{name}: {state}"
        for name, state in checks if state != "SUCCESS"
    ]
    return f"checks are not all passing ({'; '.join(failures)})" if failures else None


def validate_pull(pull, repository, default_branch):
    if not isinstance(pull, dict):
        raise ConsolidationError("GitHub returned invalid pull request metadata")
    number = pull.get("number")
    author = pull.get("author")
    title = pull.get("title")
    body = pull.get("body") or ""
    head_sha = pull.get("headRefOid")
    url = pull.get("url")
    if (
        type(number) is not int or number <= 0
        or not isinstance(author, dict)
        or not isinstance(author.get("login"), str)
        or not isinstance(author.get("is_bot"), bool)
        or not isinstance(title, str) or not title.startswith(PREFIX)
        or not isinstance(body, str)
        or not isinstance(head_sha, str) or not SHA.fullmatch(head_sha)
        or not isinstance(url, str)
        or url.lower() != f"https://github.com/{repository}/pull/{number}".lower()
    ):
        raise ConsolidationError("GitHub returned invalid matching pull request metadata")
    return {
        "number": number,
        "title": title,
        "url": url,
        "author": author,
        "head_sha": head_sha,
        "base": pull.get("baseRefName"),
        "body": body,
        "updates": parse_updates(title, body),
        "checks": pull.get("statusCheckRollup"),
        "default_branch": default_branch,
    }


def summarize_alerts(updates, alerts):
    names = {update["package"] for update in updates}
    return sorted(
        (alert for alert in alerts if alert["package"] in names),
        key=lambda alert: (
            alert["package"], alert["severity"], alert["ghsa"],
        ),
    )


def markdown_cell(value):
    return str(value).replace("|", r"\|").replace("\r", " ").replace("\n", " ").strip()


def update_description(updates):
    if not updates:
        return "package updates not identified"
    return "; ".join(
        f"{markdown_cell(item['package'])} "
        f"{markdown_cell(item['from'])} -> {markdown_cell(item['to'])}"
        for item in updates
    )


def alert_description(alerts):
    if not alerts:
        return "None matched"
    return "; ".join(
        f"{alert['severity'].upper()} {alert['ghsa']}"
        + (
            f" (patched in {markdown_cell(alert['patched_version'])})"
            if alert["patched_version"] else " (no patched version reported)"
        )
        for alert in alerts
    )


def report_rows(pulls, alerts):
    lines = []
    for pull in pulls:
        matched = summarize_alerts(pull["updates"], alerts)
        lines.append(
            f"| [#{pull['number']}]({pull['url']}) "
            f"| {markdown_cell(pull['title'])} "
            f"| {update_description(pull['updates'])} "
            f"| {alert_description(matched)} |"
        )
    return lines


def render_report(included, excluded, alerts):
    lines = [
        "# Dependabot consolidation review",
        "",
        "Open Dependabot alerts were read from the default branch.",
        "Every included source PR has a successful `dependency-review` result and all named",
        "check runs/status contexts completed successfully. The aggregate PR runs its own checks.",
        "",
        f"## Included source PRs ({len(included)})",
        "",
    ]
    if included:
        lines.extend([
            "| Source PR | Title | Proposed updates | Matching open alerts |",
            "| --- | --- | --- | --- |",
            *report_rows(included, alerts),
        ])
    else:
        lines.append("No eligible source PRs.")
    lines.extend(["", f"## Excluded source PRs ({len(excluded)})", ""])
    if excluded:
        lines.extend([
            "| Source PR | Title | Reason | Matching open alerts |",
            "| --- | --- | --- | --- |",
        ])
        for pull, reason in excluded:
            matched = summarize_alerts(pull["updates"], alerts)
            lines.append(
                f"| [#{pull['number']}]({pull['url']}) "
                f"| {markdown_cell(pull['title'])} "
                f"| {markdown_cell(reason)} "
                f"| {alert_description(matched)} |"
            )
    else:
        lines.append("No matching PRs were excluded.")
    lines.extend([
        "",
        "Alerts are current default-branch findings; their presence here does not by itself",
        "prove that a proposed update fixes them. Source PR check results are snapshots.",
        "Source PRs are not modified or closed by this workflow.",
        "",
    ])
    return "\n".join(lines)


def render_pr_body(template, included, excluded, alerts):
    placeholder = "* Describe the change\n* Explain why it is needed"
    summary = (
        "* Combine eligible Dependabot updates into one reviewable pull request.\n"
        "* Keep source PRs unchanged; include only updates with successful dependency-review "
        "and all named source checks."
    )
    if placeholder not in template:
        raise ConsolidationError("Pull request template summary placeholders changed")
    body = template.replace(placeholder, summary, 1)
    marker = "## Validation\n"
    if marker not in body:
        raise ConsolidationError("Pull request template validation heading is missing")
    source_report = render_report(included, excluded, alerts)
    source_report = source_report.replace(
        "# Dependabot consolidation review",
        "## Source PR review",
        1,
    )
    body = body.replace(marker, f"{source_report}\n{marker}", 1)
    return body


def git_output(arguments, *, cwd=None):
    return command(["git", *arguments], cwd=cwd).stdout.strip()


def merge_candidates(repository, default_branch, eligible, excluded, *, cwd=None):
    command([
        "git", "fetch", "--no-tags", "origin",
        f"+refs/heads/{default_branch}:refs/remotes/origin/{default_branch}",
    ], cwd=cwd)
    base_sha = git_output(
        ["rev-parse", f"refs/remotes/origin/{default_branch}"],
        cwd=cwd,
    )
    command([
        "git", "switch", "--force-create", default_branch, base_sha,
    ], cwd=cwd)
    command(["git", "config", "user.name", "github-actions[bot]"], cwd=cwd)
    command([
        "git", "config", "user.email",
        "41898282+github-actions[bot]@users.noreply.github.com",
    ], cwd=cwd)
    included = []
    for pull in eligible:
        number = pull["number"]
        local_ref = f"refs/remotes/origin/dependabot-pr/{number}"
        command([
            "git", "fetch", "--no-tags", "origin",
            f"+refs/pull/{number}/head:{local_ref}",
        ], cwd=cwd)
        fetched_sha = git_output(["rev-parse", local_ref], cwd=cwd)
        if fetched_sha.lower() != pull["head_sha"].lower():
            excluded.append((pull, "source PR changed after its check results were read"))
            continue
        fresh = json_command([
            "gh", "pr", "view", str(number), "--repo", repository,
            "--json", "state,baseRefName,headRefOid,statusCheckRollup",
        ])
        if not isinstance(fresh, dict):
            raise ConsolidationError(f"GitHub returned invalid metadata for PR #{number}")
        if fresh.get("state") != "OPEN":
            excluded.append((pull, "source PR is no longer open"))
            continue
        fresh_sha = fresh.get("headRefOid")
        if not isinstance(fresh_sha, str) or not SHA.fullmatch(fresh_sha):
            raise ConsolidationError(f"GitHub returned invalid head SHA for PR #{number}")
        if fresh_sha.lower() != fetched_sha.lower():
            excluded.append((pull, "source PR changed after its check results were read"))
            continue
        if fresh.get("baseRefName") != default_branch:
            excluded.append((pull, "source PR no longer targets the default branch"))
            continue
        reason = check_failure_reason(fresh)
        if reason:
            excluded.append((pull, f"latest source status: {reason}"))
            continue
        before_tree = git_output(["rev-parse", "HEAD^{tree}"], cwd=cwd)
        merge = command(
            ["git", "merge", "--no-ff", "--no-edit", local_ref],
            check=False,
            cwd=cwd,
        )
        if merge.returncode:
            conflicts = command(
                ["git", "diff", "--name-only", "--diff-filter=U"],
                check=False,
                cwd=cwd,
            )
            if conflicts.returncode or not conflicts.stdout.strip():
                raise ConsolidationError(
                    f"Could not merge source PR #{number}; inspect the workflow log"
                )
            command(["git", "merge", "--abort"], cwd=cwd)
            excluded.append((pull, "merge conflict against the latest default branch"))
            continue
        after_tree = git_output(["rev-parse", "HEAD^{tree}"], cwd=cwd)
        if after_tree == before_tree:
            excluded.append((pull, "source PR changes are already included"))
            continue
        included.append(pull)
    diff = command(
        ["git", "diff", "--quiet", base_sha, "HEAD"],
        check=False,
        cwd=cwd,
    )
    if diff.returncode not in (0, 1):
        raise ConsolidationError("Could not compare the aggregate branch with its base")
    has_changes = diff.returncode == 1
    return included, excluded, has_changes


def set_output(name, value, output_path):
    delimiter = f"COPILOT_{uuid.uuid4().hex}"
    with open(output_path, "a", encoding="utf-8") as output:
        output.write(f"{name}<<{delimiter}\n{value}\n{delimiter}\n")


def prepare():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("EXECUTION_ENV") != "ci":
        raise ConsolidationError("This publishing helper is restricted to GitHub Actions CI")
    repository = os.environ.get("GH_REPO", "")
    validate_repository(repository)
    default_branch = os.environ.get("DEFAULT_BRANCH", "")
    if (
        not isinstance(default_branch, str)
        or not BRANCH.fullmatch(default_branch)
        or default_branch.startswith("-")
        or any(part in ("", ".", "..") for part in default_branch.split("/"))
    ):
        raise ConsolidationError("DEFAULT_BRANCH is invalid")
    if os.environ.get("GITHUB_REF") != f"refs/heads/{default_branch}":
        raise ConsolidationError("Run this workflow on the default branch")
    if not os.environ.get("GH_TOKEN"):
        raise ConsolidationError("GH_TOKEN is required to read GitHub reports")
    alerts_token = os.environ.get("DEPENDABOT_ALERTS_TOKEN")
    if not alerts_token:
        raise ConsolidationError("DEPENDABOT_ALERTS_TOKEN is required to read Dependabot alerts")

    raw_pulls = list_pull_requests(repository)
    alerts = list_dependabot_alerts(repository, alerts_token)
    eligible = []
    excluded = []
    matching = [
        pull for pull in raw_pulls
        if isinstance(pull, dict)
        and isinstance(pull.get("title"), str)
        and pull["title"].startswith(PREFIX)
    ]
    for raw_pull in matching:
        pull = validate_pull(raw_pull, repository, default_branch)
        if (
            pull["author"].get("login") != DEPENDABOT
            or pull["author"].get("is_bot") is not True
        ):
            excluded.append((pull, "source PR is not authored by Dependabot"))
            continue
        if pull["base"] != default_branch:
            excluded.append((pull, "source PR does not target the default branch"))
            continue
        if not pull["updates"]:
            excluded.append((pull, "could not identify package updates in the PR title/body"))
            continue
        reason = check_failure_reason({"statusCheckRollup": pull["checks"]})
        if reason:
            excluded.append((pull, reason))
            continue
        eligible.append(pull)

    included, excluded, has_changes = merge_candidates(
        repository, default_branch, eligible, excluded,
    )
    report = render_report(included, excluded, alerts)
    template = (Path(__file__).resolve().parents[1] / ".github/pull_request_template.md").read_text(
        encoding="utf-8",
    )
    body = render_pr_body(template, included, excluded, alerts)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not summary_path or not output_path:
        raise ConsolidationError("GitHub Actions output paths are unavailable")
    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write(report)
    set_output("has-changes", str(has_changes).lower(), output_path)
    set_output("pr-body", body, output_path)
    print(report)


def main():
    try:
        prepare()
    except (ConsolidationError, OSError) as error:
        print(f"Dependabot consolidation: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
