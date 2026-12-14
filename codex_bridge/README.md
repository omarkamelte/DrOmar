# DrOmar for Codex Desktop and CLI

Follow the [main README](../README.md#quick-start--codex-desktop--cli-local-windows)
for installation and upgrade from the preview. No Hermes installation is needed.
The adapter uses Python's standard library and local Codex hooks, not a paid
API client. The MCP server exposes read-only bundled registry and formula tools.

## Activate and trust hooks

Run `python codex_bridge/usage_probe.py setup` from the installed DrOmar
checkout with Codex closed. This registers three user-level command hooks in
`$CODEX_HOME/hooks.json` (default on Windows:
`%USERPROFILE%\.codex\hooks.json`). Registration alone is not approval.

1. Open Codex Desktop. Select **Review hooks** in the composer when offered,
   or open **Settings → Hooks**.
2. Inspect each DrOmar hook and its source. The command must invoke your
   Python executable and the absolute path to the installed
   `codex_bridge/usage_probe.py`, with the corresponding argument:

   | Event | Argument | Expected behavior |
   |---|---|---|
   | `UserPromptSubmit` | `start` | Activate/deactivate the session and start task tracking |
   | `PostModelRequest` | `record` | Record host-reported model usage |
   | `Stop` | `finish` | Finish the mission and display the summary |

3. Review and trust each matching definition; ensure all three are enabled.
   Never approve unknown commands or bypass hook trust.
4. If the Desktop controls are unavailable, open PowerShell, run `codex`,
   then type `/hooks` inside the interactive Codex session. Review and trust
   the same three entries there. Exit CLI and restart Desktop.

Codex enables hooks by default. If disabled, inspect the user
`config.toml` and set the following in the existing features table (do not
duplicate the table or replace unrelated settings):

```toml
[features]
hooks = true
```

To inspect registration locally without using model tokens, run in PowerShell:

```powershell
$homePath = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
Get-Content (Join-Path $homePath 'hooks.json')
```

This checks registration, not trust. Use the hook browser to confirm trust.
Codex records approval for the current hook definition; review new or changed
entries after updates. If a hook is missing, rerun setup, check that the same
CODEX_HOME is used by Desktop and CLI, and review again. If the feature is
unavailable or restricted by administrator policy, do not bypass the policy;
use a supported configuration.

**Acceptance:** in a new local thread, type `Ask DrOmar`, then
`Calculate 27 × 13.` Expect 351 and an automatic usage notification with
Principal, model and input/output counts. This live check uses model quota;
the registration inspection above does not. If activation works but there is
no usage notification, verify both PostModelRequest and Stop are trusted and
enabled. If activation does not work, check UserPromptSubmit and the local
project directory.

Official reference: [Codex hook review and trust](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks).

## Daily use

1. In a local project, open a new Codex thread and type `Ask DrOmar`.
2. Ask normally. No special prompts, mark, report, or manual delegation is needed.
3. Read the automatic usage notification after each completed task.
4. Type `Close DrOmar` to deactivate. New sessions are inactive by default.

Activation and deactivation are literal, case-insensitive control commands.
They may trigger a short model acknowledgment; those control turns are excluded
from the task ledger. Session and working-directory scope are pinned when
activated. If you move to another working directory outside that scope,
reactivate explicitly. Only one root turn per session is supported; finish
delegated work before ending the turn.

A simple question stays with the principal. Substantial work may use a short
plan and useful native delegation. The bundled custom Reader uses focused
instructions, requests GPT-6.2 Sol/low effort and returns relevant evidence.
Other available native agents can be used if justified. The 17-role catalog
is bundled metadata, not 17 installed Codex custom profiles. No automatic
model switch of the principal, skill downloads, or context-size guarantees.

## What is measured

PostModelRequest delivers model-request attempt counts and token usage when
the host exposes them. UserPromptSubmit opens a mission, Stop closes it and
returns a UI-only system notification. Every identified agent/model group
has its own total, input, cached/uncached input, output, reasoning and effort
(if reported). Multiple agents with the same role have distinct short IDs.
Root requests matching the root turn with no agent ID are labeled Principal;
unidentified requests outside the root turn are not guessed. The raw report
retains null identities. Child requests must share the session and arrive
within the mission window. Late or unrelated background work, duplicate hook
registrations, incomplete host fields or other hooks continuing a turn may
affect coverage. Counts are observed deliveries, not billing or quota.
Cached and reasoning tokens are subsets, never added a second time.

Data stays in a separate SQLite database at
`%LOCALAPPDATA%/DrOmar-Codex-smoke/usage.sqlite3` on Windows.
Prompts, transcripts, assistant answers and credentials are not stored.
The installer preserves unrelated hooks and backs up modified definitions.
With lifecycle hooks installed, inactive sessions do not record requests.
No shared Hermes memory, configuration overrides or evolution builder yet.

## Verify and troubleshoot

Use the following in PowerShell from the installed checkout:

```powershell
python -m unittest discover -s tests -p "test_codex*.py" -v
codex mcp list
```

In a fresh local thread, type Ask DrOmar, then ask "What is 15 multiplied by
12?" Expect 180, no subagent, and a usage notification. For a delegation
check ask "Use Reader to retrieve its assigned skill from DrOmar MCP."
Verify native child activity, the actual MCP receipt, and a separate child
usage line. If hooks do not appear, review Settings > Hooks or CLI /hooks,
trust PostModelRequest, UserPromptSubmit and Stop, and restart. Confirm the
project is local and the Python executable and script paths still exist.
Do not create duplicate hook registrations from multiple sources.
If the model is unavailable, review the custom Reader TOML and use an
available supported model; this is an explicit user configuration change.

## Optional efficiency tools

### Matched benchmark

Use two fresh local threads, the same root model and effort, same enabled tools,
same cwd. In each thread first type `Ask DrOmar` and wait for activation, then send exactly one of the following prompts (including newline):

```text
[DrOmar benchmark direct]
Retrieve Reader's assigned skill from dromar-smoke MCP dromar_catalog (section skills, role reader). Return the skill ID and actual tool receipt.
```

```text
[DrOmar benchmark delegated]
Retrieve Reader's assigned skill from dromar-smoke MCP dromar_catalog (section skills, role reader). Return the skill ID and actual tool receipt.
```

The first is native direct execution with measurement enabled; the second
forces one Reader. This isolates the delegation decision, not the full cost of
disabling the entire plugin. Verify both returned research and a real receipt
from an actual MCP call; record root effort and comparable cache conditions
manually. Repeat in reversed order for a stronger comparison. No auto-run:
the desktop model calls are real user quota.

```powershell
python codex_bridge/usage_probe.py missions
python codex_bridge/usage_probe.py compare
python codex_bridge/usage_probe.py analyze
```

Compare refuses mismatched root model, same-session pairs, missing full total
coverage or missing/extra Reader. It reports observed delta, not causal proof
or API dollars. Automatic analysis uses the latest 20 completed missions,
excludes forced benchmarks, and proposes separate review items only when
three distinct normal missions meet a threshold: average input >=20k per
attempt, child share >=50% of total, unreported effort, or observed failed model requests. Proposals are
persisted separately as evidence-linked advisory records; no automatic
changes to policies, models, skills or code. Analyze returns current evidence.
Thresholds are initial experimental heuristics, not optimal settings.

## Uninstall or deactivate

Close DrOmar is session-only. To unregister all DrOmar usage hooks, close
Codex and run:

```powershell
python codex_bridge/usage_probe.py remove-lifecycle
python codex_bridge/usage_probe.py remove
codex mcp remove dromar-smoke
```

Remove the DrOmar Reader TOML from your CODEX_HOME/agents directory if desired
(after checking it is yours). If MCP was installed via the UI, remove it there.
Restart Codex. Local records are retained. Removing lifecycle alone restores
the old explicitly scoped diagnostic probe if its PostModelRequest hook is
still registered. The optional legacy commands allow-cwd, mark and report
are for diagnostic measurements, not normal operation.

References: [Hooks](https://learn.chatgpt.com/docs/hooks),
[Custom agents](https://developers.openai.com/codex/subagents),
[MCP](https://developers.openai.com/codex/mcp).
