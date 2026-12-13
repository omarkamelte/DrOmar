# Performance & feedback — v0.10.0

## Commands

Run after Ask DrOmar (or in Config DrOmar). All are local deterministic commands, with no additional model calls.

- good / vgood / bad / vbad: latest finished recorded mission in this session and project.
- good -Reader / bad -Mona missed bugs: one direct agent vote per mission; changing it replaces the old vote. Aliases, original names and stable IDs work.
- bad skill -research: direct vote on a skill actually recorded as loaded. Use project:ID if ambiguous.
- good task 123: individual task vote. Find stable task IDs in usage #MISSION.
- good #104 / bad -Reader #104: explicitly choose a prior mission in the current project. Use this with overlapping async tasks.
- suggest -Reader improve accuracy / suggest skill -research verify citations: record a redacted user suggestion linked to its target.
- agent perf / agent perf -NAME / skill perf / skill perf -ID / suggestions [-NAME] / suggestions skill -ID.
- rename -Reader Ali / rename -Reader علي / resetname -Ali: local display names; stable role IDs and the original names still work. DrOmar's principal product identity is reserved.
- usage / usage all / usage #104 / usage #104 calls: last completed mission, all observed current-project consumption, explicit mission or per-API breakdown. Explicit usage IDs also support evolution runs.
- Config DrOmar > set perf minimum_votes 10, set perf satisfaction 70, set perf negative_votes 3, set perf failures 3, set perf token_spike 2.
- Config DrOmar > show performance thresholds, set ui colors icons (default), set ui colors ansi (optional; host may strip ANSI), done.

The four ratings map to +2,+1,-1,-2. Satisfaction is positive direct ratings / all direct ratings. Score is weighted mean. A mission-wide rating does not vote on every participant; task-specific votes and agent-specific votes are displayed separately. Unrated is not positive. A task completion or a successful tool callback is not proof of accuracy or contribution value.

## Information display

`InfoOn` (default) shows the automatic plan, plan changes and summary. `InfoOff` hides those notices, not the native Hermes progress or requested reports. `Info` shows the current state. These exact commands (also `/dromar infoon` and `/dromar infooff`) are local, persistent per installation and require no model calls or restart. Accounting, votes, routing and improvement observation continue in either mode.

The panels have one brand icon, quiet separators and warnings only when relevant. Native Hermes tool progress and commentary are not replaced. For a quieter terminal, use PowerShell: `hermes config set display.tool_progress new`, `hermes config set display.show_commentary true`, optionally `hermes config set display.show_reasoning false`. These are Hermes settings, not controlled by InfoOff. The host determines notice placement and delivery order; no in-place rendering or end-of-stream ordering guarantee is made by the plugin.

## Compact reports (default)

- `usage`: latest mission totals with Input, Output and Cache.
- `usage all`: project totals and per-agent observed usage.
- `agent perf`: active agents with task counts, observed token breakdown and direct votes.
- `agent perf -NAME`: concise agent report, model and average duration.
- `agent perf -NAME detail`: complete technical history, task votes, skills, contributions and linked suggestions.
- `usage all detail`: legacy metrics and recent missions.
- `usage #ID calls`: individual requests and task IDs.

Hermes may report input exclusive of cache reads. Preserve provider-reported totals rather than adding cache or reasoning to those totals. A plus suffix on a breakdown field indicates incomplete coverage. These metrics are not subscription quota or billing data.

In ordinary conversation use a hyphen or Arabic tatweel before agent/skill names; explicit slash commands and Config retain legacy forms. Reader is preferred for primary reading and summarization of specified artifacts when enabled and capable; native delegation remains subject to availability and host controls.

## Storage and attribution

Existing SQLite state is extended additively. eo_missions, eo_task_runs, eo_api_usage, eo_skill_usage, eo_contributions, eo_votes, eo_agent_aliases, eo_proposal_links. Session and request identifiers are hashed. No automatic raw prompt, transcript or tool-result capture. Explicit feedback/suggestion text is redacted via Hermes. The ledger records observed API callbacks as they arrive, and explicit auxiliary development receipts separately. Request identifiers deduplicate repeated receipts in a task. Cache/reasoning breakdowns are not added again to reported provider totals. Unknown values remain NULL; usage coverage is displayed. A crash or missing host callback may leave incomplete/running records. Legacy eo_metrics are preserved but shown separately because historical per-agent attribution is unavailable. Host retries not exposed by callbacks cannot be counted. All reports are current-project scoped; local display names are installation-wide.

Observed contributions include task completion, response completion, successful skill loading and allowlisted tool callback events. No invented contribution percentages, correctness claims, or per-skill token allocation. Agent aliases are independent of historical IDs.

## Improvement policy

Passive analyzer creates deduplicated, linked proposals for repeated negative skill/task votes, low agent satisfaction with sufficient votes, repeated task failures, and large same-agent/model token spikes (recent median of three vs previous five measured tasks). Task complexity may differ; the spike is an investigation signal, not proof of inefficiency. Existing observer suggestions are linked where applicable. Off mode disables automatic improvement suggestions, not the explicitly requested usage and feedback ledger. No automatic model changes, skill rewrites, agent removal, extra benchmark runs or publication. Evolve-Plan DrOmar shows proposals. Existing selected development, soft-budget consent and separate approval are still required.

## Verification

The regression suite exercises SQLite persistence, duplicate receipts, votes and aliases, project scoping, suggestion thresholds, missing usage, development usage and host-double integration. Exact colors and callback coverage depend on the installed Hermes client. Default colored emoji avoids raw terminal escapes; opt-in ANSI is best-effort. No live provider test or local installation modification is performed by CI.
