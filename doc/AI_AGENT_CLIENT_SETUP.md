# What is this?

This guide covers discovering the repository's Copilot agents and skills in
supported clients and diagnosing missing capabilities. Client support and user
interface details vary by product and version; this guide does not guarantee
that a client supports every repository workflow.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Before you start](#before-you-start)
  * [VS Code](#vs-code)
  * [JetBrains IDEs](#jetbrains-ides)
  * [Tools and MCP](#tools-and-mcp)
  * [Troubleshooting discovery](#troubleshooting-discovery)
  * [Live-client verification](#live-client-verification)

## Before you start [ᐞ](#table-of-contents)

<a id="before-you-start"></a>

Open the repository root in the IDE and sign in to GitHub Copilot with an
account that can access the repository. Update the IDE and Copilot extension or
plugin, then check the current
[Copilot feature matrix](https://docs.github.com/en/copilot/reference/copilot-feature-matrix)
for support in that client and version. Feature status can change; in
particular, custom agents and Agent Skills may be preview or unavailable in
some JetBrains releases.

The repository stores custom agent profiles in `.github/agents/*.agent.md`
and skills in `.github/skills/<skill-name>/SKILL.md`. Use the Copilot
customization or agent interface provided by the selected client to inspect
what it discovered.

## VS Code [ᐞ](#table-of-contents)

<a id="vs-code"></a>

1. Open this repository as the workspace and start a Copilot Agent chat.
2. Run **Chat: Open Customizations** and inspect the workspace agents and
   skills. The [VS Code custom agent guide](https://code.visualstudio.com/docs/agent-customization/custom-agents)
   describes agent discovery and selection; the
   [Agent Skills guide](https://code.visualstudio.com/docs/agent-customization/agent-skills)
   covers skill discovery and use.
3. Confirm that `feature-lead` is available for user selection. Other
   repository agents are intentionally marked non-user-invocable and are
   intended for delegation through their caller.
4. Start a fresh session before relying on changed profiles or skill files.

Follow the client documentation if its current interface differs from these
steps.

## JetBrains IDEs [ᐞ](#table-of-contents)

<a id="jetbrains-ides"></a>

Install or update the GitHub Copilot plugin, sign in, open the repository root,
and select Copilot Agent mode when available. Check the current
[feature matrix](https://docs.github.com/en/copilot/reference/copilot-feature-matrix)
before relying on custom-agent or skill discovery: JetBrains support is
version-dependent and may be marked preview. If the plugin does not expose
these customizations, continue to follow repository instructions directly for
work the client can support; do not claim that the full feature-agent handoff
was verified or bypass a required role. See the
[feature-agent compatibility notes](FEATURE_AGENTS.md#compatibility-and-limitations).

## Tools and MCP [ᐞ](#table-of-contents)

<a id="tools-and-mcp"></a>

Agent profiles list tools using client-specific names. A name in a profile
does not install an MCP server, make a tool available in every client, or
guarantee that the current session can use it. Tool lists are guidance for the
client, not a security boundary.

This repository does not provide a shared MCP server configuration. Do not add
credentials or personal client settings to the repository. If a workflow
depends on a GitHub or IDE MCP tool, configure and authenticate that server
through the intended client's supported settings, then check the actual tool
names and permissions available in the session.

## Troubleshooting discovery [ᐞ](#table-of-contents)

<a id="troubleshooting-discovery"></a>

If an agent or skill is missing:

* Verify that the client opened this repository root and supports the feature
  for its current version.
* Check the Copilot customization interface for profile or skill parsing
  errors. Only `feature-lead` is intended to appear as a user-selectable
  repository agent.
* Reload the project or start a new Copilot session after changing the
  workspace or customization files.
* If a tool is missing, verify its exact identifier in the current client,
  the MCP connection and authentication, repository access, and any
  organization policy. Do not guess new `tools` entries to work around an
  unavailable client capability.
* When reporting a blocker, include the IDE and Copilot versions, selected
  session mode, expected and observed agent/skill/tool, and the relevant
  error. Never include tokens, credentials, or private authentication data.

## Live-client verification [ᐞ](#table-of-contents)

<a id="live-client-verification"></a>

For a bounded check, use a fresh session to select `feature-lead` and request a
read-only explanation of how a small hypothetical frontend change would be
routed. Observe whether the expected role is selectable, the relevant skill is
available, and any delegated response returns through the lead. Do not test
state-changing permissions on a working repository merely to validate the
documentation.

Record the IDE and Copilot versions, session mode, scenario, observed
discovery and handoff, and any gaps. Static checks can validate Markdown and
repository links, but they do not prove live discovery, tool permissions,
delegation, or approval behavior. See
[AI validation evidence](AI_RULES.md#validation-evidence) and the
[feature-agent workflow](FEATURE_AGENTS.md).

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
