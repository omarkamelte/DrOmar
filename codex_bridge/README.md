# Codex Desktop smoke test (Windows)

This experimental branch adds read-only local STDIO MCP tools. The calculation tool calls the
existing DrOmar Core independent-events formula and returns a fresh execution
receipt. It does not start Hermes, access its database, use an API key, install
dependencies, change routing or invoke any paid model from the server.

## Setup

Use a local Windows Codex host, not a cloud project. In PowerShell:

```powershell
git clone --branch feat/codex-native-integration --single-branch https://github.com/omarkamelte/DrOmar.git "$env:USERPROFILE\DrOmar-Codex"
$python = (Get-Command python.exe -CommandType Application -ErrorAction Stop).Source
$server = Join-Path $env:USERPROFILE 'DrOmar-Codex\codex_bridge\server.py'
codex mcp add dromar-smoke -- $python $server
codex mcp list
```

If Codex CLI is not installed, use the Desktop app's Settings > MCP servers >
Add server > STDIO. Set name to dromar-smoke, command to the full python.exe
path and arguments to the full server.py path (one argument). Save and restart.
For CLI configuration, restart Desktop too. Open a new local Codex thread.

Send: "Use the dromar-smoke MCP tool dromar_calculate with p=0.37 and q=0.81.
Return the full tool receipt; do not calculate manually or use the terminal."

Pass only if the actual MCP call is shown and the tool result contains
source DrOmar Core, formula independent-events, value approximately 0.2997,
and a 32-character random hexadecimal receipt. Repeat with other probabilities
if desired. A model-written answer without the MCP call is not a pass.

## Automated check and removal

```powershell
cd "$env:USERPROFILE\DrOmar-Codex"
python -m unittest discover -s tests -p test_codex_bridge.py -v
codex mcp remove dromar-smoke
```

Removal is optional and unregisters only this test MCP. Restart Desktop after
removal. If registered through the UI, remove the entry there.

Scope: minimal protocol smoke server, not a full production MCP implementation.
A project-scoped native Reader agent and bundled catalog are also included for
stage two. Actual native delegation, automatic hooks, token accounting and shared
memory integration are not yet qualified. Windows CI exercises the subprocess protocol, not the
actual Codex Desktop executable. Desktop acceptance is still a separate test.

Reference: https://developers.openai.com/codex/mcp

## Stage two: native Reader + bundled catalog

Update the existing checkout; the MCP registration is unchanged.

```powershell
cd "$env:USERPROFILE\DrOmar-Codex"
git pull --ff-only
python -m unittest discover -s tests -p test_codex_bridge.py -v
```

Restart Codex Desktop, open the **DrOmar-Codex folder as a local project**,
trust the project configuration after reviewing it, and create a new thread.
The custom agent is defined in .codex/agents/dromar-reader.toml. It requests
the configured GPT-6.2 Sol model and requests low reasoning for the measurement test; actual runtime settings must be verified from host receipts. If project discovery fails, copy the agent TOML to the user's CODEX_HOME/agents directory and restart.

1. Ask: "Use dromar-smoke MCP dromar_catalog with section agents and role reader,
   then section skills and role reader. Return both tool receipts and the data."
2. Ask: "Spawn exactly one native custom agent named dromar_reader. Have it
   call dromar_catalog through dromar-smoke MCP for reader's agent metadata
   and skills. Wait for its result and return both actual receipts and a
   short summary. Do not perform the calls in the parent or use terminal.
   If the custom agent is unavailable, stop and report that."

Accept stage two only if Codex shows actual MCP calls and a native child
thread named dromar_reader (not a generic role-play response). Inspect the
child's activity to verify its MCP calls. The catalog only exposes bundled
defaults, not the user's Hermes database, learned skills or overrides.
No writes to the registry or shared state. Token accounting is a separate
qualification stage.

Custom agents reference: https://developers.openai.com/codex/subagents

## Stage three: observed per-agent token usage

This is an opt-in smoke probe using the documented PostModelRequest command
hook, not a model-generated estimate. It records metadata and reported counts
only in a separate SQLite database under LOCALAPPDATA/DrOmar-Codex-smoke.
No transcript, prompt, credentials or Hermes database is read or stored.

From the test checkout on Windows (close Desktop before setup):

```powershell
git pull --ff-only
python codex_bridge/usage_probe.py install
$homePath = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$env:USERPROFILE\.codex" }
Copy-Item .codex/agents/dromar-reader.toml "$homePath/agents/dromar-reader.toml"
```

Review and trust only the new PostModelRequest hook in Codex (CLI /hooks
if needed), then restart Desktop. The installer preserves other hooks and
backs up an existing hooks.json. The hook ignores working directories outside
this test checkout and explicitly registered directories. Use allow-cwd with the actual Desktop project directory if different. Before a fresh local thread, run:

```powershell
python codex_bridge/usage_probe.py mark
```

Select Astra for the parent if available; ask it to spawn exactly one native
dromar_reader and retrieve assigned skills via MCP, wait and summarize.
After completion, in PowerShell run:

```powershell
python codex_bridge/usage_probe.py report
```

Verify at least one measured request for each distinct agent identity/model.
A missing agent ID remains unassigned; missing metrics remain null with
coverage. Effort is reported only if supplied by the host; the requested low
effort is not evidence of actual effort. Hook deliveries are not subscription
quota or billing. This probe does not deduplicate duplicate hook installations.
If zero records, check local cwd, hook trust and version support before rerunning.
Run only one test thread inside the checkout during the measurement window.
Remove the probe when done using usage_probe.py remove; records are retained.
Stage four below adds opt-in automatic summaries. Shared ledger migration is not included.

Reference: https://developers.openai.com/codex/hooks

## Stage four: automatic usage and efficiency qualification

From the existing checkout, with Codex Desktop closed:

```powershell
git pull --ff-only
python codex_bridge/usage_probe.py install-lifecycle
$homePath = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$env:USERPROFILE\.codex" }
Copy-Item .codex/agents/dromar-reader.toml "$homePath/agents/dromar-reader.toml"
python -m unittest discover -s tests -p "test_codex*.py" -v
```

Review and trust the two new hooks (UserPromptSubmit and Stop) in Codex,
then open a fresh thread in an already allowed project directory. Keep the
existing PostModelRequest registration; no MCP re-registration or mark needed.
Only one active root turn per session is supported. Wait for delegated work
before returning; late child calls after Stop are not included in its summary.
Existing raw usage rows remain unchanged. Other project scopes remain excluded.

A simple question should be answered directly; substantial work gets one short
plan and only useful delegation. Explicit delegation requests still work.
Reader now has concise general-purpose instructions and reads only relevant
evidence. This is instruction-level context optimization, not a guarantee that
the host's tool schemas or inherited context shrink.

The Stop hook returns a compact systemMessage (Codex displays it as a system
notification/warning; placement depends on the client). It never blocks or asks
the model to continue. Expect total, cached/uncached input, output, reasoning,
elapsed seconds and per-agent model/attempts/tokens. Actual effort stays
unreported if missing. Root identity with no agent ID is labeled unassigned.
The report is based on observed deliveries, not billing or quota; duplicate
registrations and late or missing deliveries can affect it. No prompt,
assistant answer, transcript contents or credentials are persisted.

### Matched benchmark

Use two fresh local threads, the same root model and effort, same enabled tools,
same cwd. Send exactly one of the following prompts in each (including newline):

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

To remove only lifecycle hooks:
```powershell
python codex_bridge/usage_probe.py remove-lifecycle
```

Keep the old probe installed if desired. No automatic change to Hermes state.
Actual Windows Desktop rendering and event ordering require acceptance testing.
Reference: https://learn.chatgpt.com/docs/hooks
