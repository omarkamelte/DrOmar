# Follow-up on draft PR #1

## Local receipts, read only

| Mission | Calls | Full input | Cache read | Uncached input | Output | Reasoning subset | Observed total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 3 (repository summary) | 2 | 53,616 | 20,224 | 33,392 | 534 | 148 | 54,150 |
| 4 (implementation) | 39 | 2,178,255 | 2,079,360 | 98,895 | 7,986 | 1,131 | 2,186,241 |

The historical ledger used cache-exclusive input. For every row in these two missions, stored input plus cache read plus output equals the recorded total. Only principal calls are present; mission 4 reports `gpt-6.2-sol` for those calls. Mission 4 observed 27,319–71,538 full input tokens per call. It was dominated by repeated mostly cached input, not reasoning or generated text. This does not allocate tokens to individual skills, messages, or tools, or establish billing. No new provider calls were made for this analysis.

The transcript records an interruption during implementation. Work subsequently resumed, but publication of the first increment and the final reply ended the turn with presentation and benchmarks still open. The local ledger marked the turn completed, which is not acceptance evidence. There is no evidence of a policy or provider stop for those remaining phases.

## Presentation contract on installed Hermes

`/dromar view normal|detailed|debug` changes the plugin's session-local activity labels. Normal uses allowlisted phase names; Detailed and Debug add tool names, never raw output. Phase labels come from actual pre-tool events, are deduplicated, and use the editable handle when available. If delivery is unavailable they stay out of the generated answer. The compact summary remains emitted once by the existing mission finalizer. Contract tests exercise plugin notice order, not rendering order in a live client.

Installed source: `hermes_cli/plugins_context.py` exposes `post_message`, which uses gateway-bound `hermes_cli/plugin_messages.py::post`; it is not a public plain-terminal event sink and can refuse if no gateway route is bound. `hermes_cli/cli_commands_mixin.py` implements `/focus` by changing host-owned `tool_progress_mode`. An operator can use that independently; `/dromar view` does not change it or global settings. The plugin has no supported setter for host tool verbosity or a frontend acknowledgment that the final answer was displayed. Full redacted debug logs, live pending/completed phase boards, and strict post-answer ordering are not implemented. The smallest upstream additions would be a session-scoped tool-display policy and a frontend-owned, editable activity/receipt event with explicit phase and after-answer placement. Both should exclude activity payloads from model context.

## Reader and benchmark status

Actual Reader delegations now receive a bounded evidence-and-gaps output contract at the pre-dispatch hook. This is not automatic selection or proof of benefit. No controlled direct-vs-Reader provider trial was run: the running plugin was not replaced, and an authorized isolated runtime with both the checkout and working OpenAI routing was not established. The historical receipts above are different workloads and cannot be used as the A/B comparison. Do not claim savings or use fixture token counts as provider receipts.
