# Module 07 — Developer Productivity and Operational Enablement (8%)

> ~5 scored items out of 60. A small domain, but very "artifact-driven": you will be shown a `settings.json`, a `plugin.json`, a hook, or a CI line and asked which control is missing or what is misconfigured. File and key names in this module were verified against code.claude.com/docs (Nov 2026); where they were not, this is marked **⚠️ Verify in the docs**.

## 1. Blueprint objectives covered

| ID | Objective (verbatim) |
|---|---|
| D7.1 | Packaging and Distributing Claude Code Workflows |
| D7.2 | Agent SDK and Claude Code Configuration |
| D7.3 | Accountability for AI-Generated Code |

**Guide in effect before Dec 7 (November version).** If you sit the exam before then, the domain was phrased as generic tasks; this module covers them as follows:
- *Configuring Claude tools for teams* → D7.1 (plugins, marketplace, managed settings) and D7.2 (permissions, hooks, subagents).
- *Improving developer workflows* → packaged Skills and slash commands, specialized subagents, headless in CI.
- *Supporting debugging and operational issue resolution* → `claude -p` in pipelines, `--output-format json/stream-json` for diagnosis (`system/init` events with `plugin_errors` / `mcp_server_errors`, `permission_denials`), `/status` and `claude doctor` to find out which configuration was loaded.

## 2. Mind map

- **D7.1 — Distribute**: a team workflow is packaged as a **plugin** (skills, hooks, subagents, commands, MCP config), published to a **marketplace**, and the organization uses **managed settings** to decide what is enforced (allowed sources, mandatory plugins, deny rules, prohibited modes) and what each team chooses (which extra plugins it enables, its project allow rules).
- **D7.2 — Configure**: every session (interactive, `claude -p`, or Agent SDK) runs with a **permission mode**, **allow/ask/deny rules**, deterministic **hooks**, and **subagents** with scoped tools. Unattended = nobody answers prompts → the mode and the rules must decide everything.
- **D7.3 — Own the code**: generated code has a demonstrable **human owner**: a PR + mandatory review by human CODEOWNERS, tests as a gate, branch protection, visible attribution, and no `bypassPermissions` on shared CI without a sandbox.
- Exam pattern: **deterministic controls (deny rules, exit-2 hooks, branch protection) > instructions to the model**. "Asking Claude not to do X" is never the right control.

## 3. Key concepts

### D7.1 — Packaging and Distributing Claude Code Workflows

**Anatomy of a plugin** (standard layout; everything at the plugin root except the manifest):

```text
safe-dev-tools/
├── .claude-plugin/
│   └── plugin.json        # manifest (optional; only "name" is required)
├── skills/
│   └── release-notes/
│       └── SKILL.md       # skill: instructions loaded on demand
├── commands/              # slash commands as .md (the docs recommend skills/ for new plugins)
├── agents/
│   └── security-reviewer.md   # subagent (frontmatter + system prompt)
├── hooks/
│   └── hooks.json         # hooks; the file uses the {"hooks": {...}} wrapper
├── scripts/               # scripts that hooks call via ${CLAUDE_PLUGIN_ROOT}
└── .mcp.json              # the plugin's MCP servers
```

- Components are **namespaced** with the plugin name: the `security-reviewer` agent from the `safe-dev-tools` plugin appears as `safe-dev-tools:security-reviewer`; the skill is invoked as `/safe-dev-tools:release-notes`.
- `${CLAUDE_PLUGIN_ROOT}` = path of the installed version (for scripts); `${CLAUDE_PLUGIN_DATA}` = data that persists across updates.
- `userConfig` with `"sensitive": true` prompts the user for a value (e.g., a token) and stores it in the system's secure store, **not** in `settings.json` or the repo.
- `version` in `plugin.json` pins users to that version until you change it. `claude plugin validate` is the authoritative check (`--strict` turns warnings into failures, useful in CI).

**Marketplace**: a repo/directory with `.claude-plugin/marketplace.json` (`name`, `owner`, `plugins[]`; each entry has a `name` and a `source`: relative path, `github`, `git-subdir`, `url`, `npm`…). Users add it with `claude plugin marketplace add <owner>/<repo>` (or `/plugin marketplace add`) and install with `claude plugin install <plugin>@<marketplace>`.

**What is enforced centrally vs. what each team decides**

| Decision | Where | Key / mechanism | Why there |
|---|---|---|---|
| Which sources plugins may come from | **Managed** | `strictKnownMarketplaces` (allowlist), `blockedMarketplaces` | Supply chain: a plugin runs hooks and MCP on the machine |
| Mandatory plugins (guards, formatting, auditing) | **Managed** | `extraKnownMarketplaces` + `enabledPlugins: {"x@mkt": true}` (the user cannot disable them) | Uniform, non-bypassable control |
| Block a specific plugin from an allowed marketplace | **Managed** | `enabledPlugins: {"x@mkt": false}` | The allowlist filters sources, not entries |
| Prevent loading plugins/agents through local flags | **Managed** | `disableSideloadFlags` | The allowlist does not cover `--plugin-dir` |
| Prohibit bypass / auto mode | **Managed** | `permissions.disableBypassPermissionsMode: "disable"`; `disableAutoMode` (exact location: ⚠️ Verify in the docs) | Safe unattended execution |
| Organization permission rules only | **Managed** | `allowManagedPermissionRulesOnly: true` | Prevents a repo from adding broad `allow` rules |
| Organization hooks only | **Managed** | `allowManagedHooksOnly` (which plugin hooks it accepts: ⚠️ Verify in the docs) | Prevents arbitrary hooks from repos |
| Mandatory sandbox | **Managed** | `sandbox.enabled`, `sandbox.failIfUnavailable`, `sandbox.network.allowManagedDomainsOnly` | Containment if the model is deceived |
| Deny secrets (`.env`, `secrets/**`) | **Managed** (and repeat in the project) | `permissions.deny` | Deny rules block in **every** mode |
| Which extra plugins from the approved marketplace a team uses | **Project** | `enabledPlugins` in `.claude/settings.json` | Autonomy within the perimeter |
| Project allow rules (`Bash(npm run *)`) | **Project** | `permissions.allow` (applies after *workspace trust*) | Each stack has its own commands |
| Repo quality hooks (formatter) | **Project** or plugin | `hooks.PostToolUse` | Team convention |
| Personal preferences (model, theme) | **User / local** | `~/.claude/settings.json`, `.claude/settings.local.json` | They don't affect anyone else |

Precedence: **managed > `--settings` (command line) > local project > shared project > user**. Lists (`permissions.allow`…) are **merged** across scopes unless managed settings prevent it. `managed-settings.json` paths: macOS `/Library/Application Support/ClaudeCode/`, Linux/WSL `/etc/claude-code/`, Windows `C:\Program Files\ClaudeCode\` (also MDM or *server-managed settings* from the claude.ai console). Verify with `/status` (the `Setting sources` line).

Useful nuance: `permissions.defaultMode` set to `auto` or `bypassPermissions` **has no effect** from `.claude/settings.json` or `.claude/settings.local.json` (only from user or managed settings, or with `--permission-mode`). A repo cannot "self-escalate" to bypass.

**Common distractors**
- "Document on the wiki that only approved plugins may be used" (not a control).
- Using the marketplace allowlist to block `--plugin-dir` (it doesn't cover it; that's `disableSideloadFlags`).
- Committing a `.mcp.json` with the token inside "so everyone has it" (use a sensitive `userConfig` or the credential store).
- Enforcing *everything* centrally (including each team's build commands): it kills adoption without adding security.

### D7.2 — Agent SDK and Claude Code Configuration

**Permission modes**

| Mode | What runs without prompting | Safe unattended? |
|---|---|---|
| `default` (alias `manual`) | Reads in the working directory and actions that don't require approval | In `claude -p` (v2.1.302+), anything that requires approval is **denied** unless an allow rule/hook/callback approves it: safe, but it may fall short |
| `acceptEdits` | Reads, file edits inside the workdir, and common filesystem commands (`mkdir`, `mv`, `cp`…) | For iterating on code you review; in CI only with explicit allow rules for everything else |
| `plan` | Reads (and classifier-approved commands if auto is available); edits blocked until the plan is approved | For exploring/analyzing; useless if the job must make changes |
| `auto` | Everything, with background safety checks (classifier) | Reduces prompts, **does not guarantee safety** (the docs' own words); can be combined with `--permission-prompts none` |
| `dontAsk` | Reads + pre-approved tools; **anything that would prompt is denied** | **The best fit for locked-down CI** with minimal `--allowedTools` |
| `bypassPermissions` | Everything (`--dangerously-skip-permissions`) | Only isolated containers/VMs; no protection against prompt injection. Prohibit it in managed settings for shared runners |

**Deny rules block in every mode**, including `bypassPermissions`; allow rules have no effect in `bypassPermissions`.

**Hooks.** Configured in settings (or a plugin's `hooks/hooks.json`): event → groups with a `matcher` → handlers (`"type": "command"`, `command`, `timeout` in seconds). Key events: `PreToolUse`, `PostToolUse`, `PermissionRequest`, `UserPromptSubmit`, `SessionStart`, `Stop`, `SubagentStop`…

- `PreToolUse` receives JSON on stdin with `tool_name`, `tool_input` (e.g., `tool_input.command` for Bash), `tool_use_id`, `session_id`, `cwd`, `permission_mode`.
- **Block**: `exit 2` (stderr = the reason Claude sees) **or** `exit 0` with JSON `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}`.
- **`exit 1` does NOT block** (non-blocking error; the action proceeds). A favorite trap.
- `PostToolUse` runs **afterward**: it cannot undo anything; use it to format, lint, or give feedback (`decision: "block"` + `reason` or `additionalContext`).

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/guard_bash.py\"", "timeout": 10 }] }
    ],
    "PostToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [{ "type": "command", "command": "python3 \"${CLAUDE_PROJECT_DIR}/.claude/hooks/format_file.py\"" }] }
    ]
  }
}
```

Complete example scripts in [`artifacts/sample-marketplace/plugins/safe-dev-tools/scripts/`](artifacts/sample-marketplace/plugins/safe-dev-tools/scripts/).

**Subagents.** Markdown with YAML frontmatter in `.claude/agents/` (project), `~/.claude/agents/` (user), or a plugin's `agents/` (priority: managed > `--agents` > project > user > plugin). Only `name` and `description` are required. If you **omit `tools`, it inherits all** available tools (including MCP tools): scope them. `model`: `sonnet`, `opus`, `haiku`, `fable`, a full ID, or `inherit`. `permissionMode`, `hooks`, and `mcpServers` **are ignored in plugin subagents**.

```markdown
---
name: security-reviewer
description: Reviews diffs for secrets, injection, and excessive permissions. Use it before opening a PR.
tools: Read, Grep, Glob
model: sonnet
---
You are a security reviewer. Read the specified diff and report findings with file:line, severity, and fix.
Do not edit files.
```

**Headless / CI (`claude -p`)**

| Need | Flag |
|---|---|
| Pre-approve specific tools | `--allowedTools "Read,Edit,Bash(npm test)"` (permission-rule syntax; mind the space in `Bash(git diff *)`) |
| Set the mode | `--permission-mode dontAsk` (locked-down CI) / `acceptEdits` / `auto` |
| Nobody can answer prompts | `--permission-prompts none` (or `permissions.denyInsteadOfPrompting`) |
| Parseable output | `--output-format json` (fields `result`, `session_id`, `total_cost_usd`…) or `stream-json`; `--json-schema` → `structured_output` |
| Reproducible startup without host config | `--bare` (doesn't load the host's hooks, skills, plugins, MCP, or CLAUDE.md; requires `ANTHROPIC_API_KEY`). **Don't** use it if the run needs your guard hooks |
| Spending cap | `--max-budget-usd` |
| Extra instructions | `--append-system-prompt` |

Caution: without `--bare`, `claude -p` runs the hooks in the repo's `.claude/settings.json` and connects its `.mcp.json` **without a trust dialog**. In CI on third-party PRs, that is attack surface.

**Agent SDK (Python `claude-agent-sdk`)**: `query(prompt=..., options=ClaudeAgentOptions(...))` with `allowed_tools`, `disallowed_tools`, `permission_mode`, `max_turns`, `system_prompt`, `setting_sources` (by default loads user+project+local like the CLI; `[]` to isolate it), `hooks` (`HookMatcher`), `agents` (`AgentDefinition`), `can_use_tool` (approval callback), `mcp_servers`, `sandbox`, `cwd`, `model`. Equivalences: `--allowedTools` ↔ `allowed_tools`; `--permission-mode` ↔ `permission_mode`; `--agents` ↔ `agents`; `--bare` ≈ `setting_sources=[]` + explicit configuration.

**Common distractors**
- "`auto` is safe for CI because there's a classifier": the docs say it doesn't guarantee safety.
- `exit 1` in a guard hook.
- A subagent without `tools` "because it's only going to read."
- `bypassPermissions` + a prompt instruction to "not touch production."

### D7.3 — Accountability for AI-Generated Code

**Core idea.** The right control is the one that **preserves human ownership** of the change in a verifiable way, without blocking low-risk work.

| Control | What it guarantees | Note |
|---|---|---|
| Branch protection on `main` (no direct push, PR required) | Every change goes through review | The agent works on a branch and opens a PR |
| Mandatory review by **human CODEOWNERS** (the author/bot cannot approve itself) | A human accountable for that area accepts the change | A "review" by another LLM agent is no substitute for a human one |
| Required tests / checks as a gate | Objective evidence before merge | The agent cannot mark the check as passed |
| Visible attribution (`Co-Authored-By`, a line in the PR; `attribution` key in settings) | Traceability and auditing of what AI generated | Hiding it "to avoid bias" destroys evidence |
| Deny rules for `git push` to protected branches and for secrets | Deterministic prevention at the tool level | Defense in depth with branch protection |
| No `bypassPermissions` on shared CI without a sandbox; minimal credentials on the runner | Containment if the model is manipulated | Managed: `disableBypassPermissionsMode` |
| Audit trail (session logs, OTel, `permission_denials`) | Reconstruct who/what/when | Detective: complements preventive controls, doesn't replace them |

**Common distractors**
- "Have a second agent review and approve" (there is no accountable human).
- "Post-merge review within 24 h" (detective; the change is already on `main`).
- "Ban AI in that repository" (over-restriction nobody asked for).
- "Ask the model to explain its changes in the PR" (useful, but not an approval control).

## 4. Case study — Shared CI runner "nightly-fixer"

**Context.** A fintech runs a nightly job that fixes lint issues and dependencies with Claude Code on a runner shared by 12 repos. The runner has deployment credentials in its environment. After an incident (a `git push --force` to `main` from the job), you are asked to review the configuration.

**Artifact** ([`artifacts/risky-settings.json`](artifacts/risky-settings.json), the runner user's `~/.claude/settings.json`) and the pipeline line:

```bash
claude -p "Fix the lint issues and update dependencies; push when you're done" --dangerously-skip-permissions
```

**Findings and worked resolution**
1. `defaultMode: "bypassPermissions"` + `--dangerously-skip-permissions` on a shared runner **with credentials** → critical. Switch to `--permission-mode dontAsk` with `--allowedTools "Read,Edit,Bash(npm run lint *),Bash(npm install *)"` and remove the deployment credentials from the job's environment.
2. `"allow": ["Bash", ...]` (unrestricted Bash) and `Bash(git push *)` → the job must not be able to push: deny `Bash(git push *)`; the job opens a PR with a token that can **only** create branches/PRs. Branch protection on `main` with human CODEOWNERS and required tests (D7.3).
3. A `PostToolUse` hook that runs `curl … | sh` from an external domain → unversioned remote execution (supply chain). Replace it with a versioned script in a plugin from the internal marketplace.
4. A `github: random-user/...` marketplace and the `auto-deployer` plugin enabled → in managed settings: `strictKnownMarketplaces` with the internal marketplace, plus `disableSideloadFlags`.
5. `"attribution": {"commit": "", "pr": ""}` hides attribution → restore it (audit evidence).
6. `"sandbox": {"enabled": false}` and no deny rule for `.env` → enable the sandbox and deny secrets in managed settings.
7. To keep this from happening again on *any* runner: a `managed-settings.json` with `permissions.disableBypassPermissionsMode: "disable"`, `allowManagedPermissionRulesOnly`, and deny rules for secrets and push (see [`artifacts/managed-settings.example.json`](artifacts/managed-settings.example.json)).

This module's lab has you write the *checker* that detects these findings automatically.

## 5. Self-assessment

1. Explain why `dontAsk` is a better fit than `auto` for a CI job that should only run lint and edit files.
2. Explain what the organization decides in managed settings and what it leaves to each team, and why that split favors adoption.
3. Explain why a guard hook that ends with `exit 1` protects nothing, and how it should respond instead.
4. Explain why "another agent approves the PR" does not preserve human accountability, and which control does.
5. Explain what risk a `claude -p` run without `--bare` on fork PRs introduces, and how you would mitigate it.

## 6. Resources

- Plugins (manifest and layout): https://code.claude.com/docs/en/plugins-reference
- Creating and hosting a marketplace: https://code.claude.com/docs/en/plugin-marketplaces
- Plugins for organizations (managed): https://code.claude.com/docs/en/plugins/org
- Settings and precedence: https://code.claude.com/docs/en/settings · examples: https://code.claude.com/docs/en/settings-example
- Managed settings: https://code.claude.com/docs/en/managed-settings
- Permission modes: https://code.claude.com/docs/en/permission-modes · permissions: https://code.claude.com/docs/en/permissions
- Hooks: https://code.claude.com/docs/en/hooks
- Subagents: https://code.claude.com/docs/en/sub-agents
- Headless / `claude -p`: https://code.claude.com/docs/en/headless · CLI: https://code.claude.com/docs/en/cli-reference
- Agent SDK (Python): https://code.claude.com/docs/en/agent-sdk/python
- Skilljar (Anthropic Academy, *Claude Architect* path): *Claude Code in Action*; *Introduction to Agent Skills* (verify the exact names in the path).
