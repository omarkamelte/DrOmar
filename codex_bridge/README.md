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
The custom agent is defined in .codex/agents/dromar-reader.toml. It inherits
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
this test checkout. Before a fresh local thread, run:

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
No automatic report injection or shared ledger migration is included.

Reference: https://developers.openai.com/codex/hooks
