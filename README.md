# DrOmar

**Ask. Execute. Evolve.** Local-first, self-evolving multi-agent engineering framework. Hermes and a local Codex adapter; OpenAI only in the current preview. All 17 initial roles start with low reasoning. A cheap adequate model is preferred over a larger model where possible. This is a heuristic, not a measured token saving.

## Quick start — Codex Desktop / CLI (local Windows)

The Codex adapter uses native Codex agents, MCP and trusted lifecycle hooks.
A separate local ledger measures actual reported model requests per agent.
The native UI stays intact. No Hermes installation or external API key is required
for Codex; sign in to Codex and use a version supporting PostModelRequest hooks
and custom agents. Windows Desktop token capture and summary were exercised
with GPT-6.3 Astra and GPT-6.2 Sol; model availability depends on your account.

Close Codex, review the repository and run in PowerShell (Python 3.11+ and Git required):

```powershell
git clone https://github.com/omarkamelte/DrOmar.git "$env:USERPROFILE\DrOmar-Codex"
cd "$env:USERPROFILE\DrOmar-Codex"
python codex_bridge/usage_probe.py setup
$python = (Get-Command python.exe -CommandType Application -ErrorAction Stop).Source
codex mcp add dromar-smoke -- $python (Join-Path (Get-Location) 'codex_bridge\server.py')
```

If the MCP is already registered from the preview, keep it (check `codex mcp list`).
If CLI registration is unavailable, use the Desktop MCP settings to add a local
STDIO server named `dromar-smoke`, using the absolute Python and server.py paths.
### Activate and trust the Codex hooks (required)

The setup command registers the hooks, but Codex will not run a new or
changed hook until you approve its definition. Do this before using DrOmar.

**Codex Desktop**

1. Restart Codex after running setup.
2. Click **Review hooks** if the composer shows that notice, or open
   **Settings → Hooks**.
3. Open each of the three DrOmar entries below. Check that the command points
   to your installed `codex_bridge/usage_probe.py` and the expected argument.
4. Trust/approve each reviewed hook and ensure it is enabled. Do not approve
   unrelated or unknown commands.

| Hook event | Script argument | Purpose |
|---|---|---|
| `UserPromptSubmit` | `start` | Recognize Ask/Close DrOmar and start task measurement |
| `PostModelRequest` | `record` | Capture actual model usage for each agent |
| `Stop` | `finish` | Close the task and display its automatic summary |

**Alternative: Codex CLI**

If the Desktop hook browser is unavailable, open PowerShell in your local
project, run `codex`, then enter `/hooks` **inside the Codex interactive
session**, not in PowerShell. Review and trust all three entries and ensure
they are enabled. Exit the CLI and restart Desktop.

Hooks are enabled by default in supported versions. If you previously
disabled them in `config.toml`, set `hooks = true` under the existing
`[features]` table; preserve other settings. Organization policy may
restrict user hooks. See [hook troubleshooting](codex_bridge/README.md#activate-and-trust-hooks)
and [OpenAI's hook trust instructions](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks).

### Start DrOmar

Open a local project/thread. Type once:

```text
Ask DrOmar
```

Then ask naturally in the same conversation, for example:
"Review the validation logic in these files and suggest corrections."
Simple tasks run directly; substantive tasks get a short plan and only useful
delegation. After every completed task, a native system notification shows
elapsed time, calls, total input, cached/uncached input, output, reasoning and
a breakdown by each observed agent/model. No prompt templates or manual
`mark`/`report` commands are required. Use `Close DrOmar` to deactivate.
A new thread starts inactive. Activation is scoped to its local project and
session. Acknowledging activation/deactivation may itself use a model call;
those control turns are not included in task usage.

**Update** an existing checkout (close Codex first; ensure your local changes are saved):

```powershell
cd "$env:USERPROFILE\DrOmar-Codex"
git fetch origin
git switch main
git pull --ff-only origin main
python codex_bridge/usage_probe.py setup
```

For an older single-branch preview clone, first run
`git remote set-branches --add origin main` then `git fetch origin` before
switching. Repeat the hook review steps above for any new or changed hooks and restart. Existing usage data is
preserved; no need to re-register MCP when its path is unchanged.

Optional local, no-inference reports: `python codex_bridge/usage_probe.py missions`,
`compare`, or `analyze`. See the [Codex guide](codex_bridge/README.md) for
benchmarking, troubleshooting, configuration and removal.

**Scope:** Codex currently includes the native custom Reader (Sol/low requested),
the shared bundled registry/formulas and native Codex delegation. The other
Hermes custom role profiles, configuration UI, shared memory and approved
evolution builder are not yet ported. Actual effort is displayed only when the
host supplies it. Counts are observed attempts, not subscription quota or billing.
Context/latency savings are not guaranteed. See [OpenAI hooks](https://learn.chatgpt.com/docs/hooks).

## Quick start — Hermes (Windows PowerShell)

Requires a working Hermes installation with native plugin, delegation provider and auxiliary LLM APIs. Review the source and plugin capability consent. Finish active work and exit Hermes sessions before installing or updating; stop the gateway if it is running.

### 1. Install and configure (PowerShell, not inside Hermes)

```powershell
hermes plugins install omarkamelte/DrOmar
hermes plugins enable dromar
hermes config set delegation.backend dromar
hermes plugins doctor dromar
```

The install command downloads the plugin. Enable makes it available to Hermes. Setting the delegation backend selects DrOmar for native agent routing. Doctor checks the plugin installation and registration; it does not run a live model test. Do not continue if a command fails. Review capability consent when prompted.

### 2. Start Hermes and activate DrOmar

From the project directory:

```powershell
hermes
```

Inside the Hermes session, select an authenticated OpenAI model using `/model` and set `/reasoning low`. Then enter the following commands one at a time:

```text
Ask DrOmar
Config DrOmar
show agents
show models
show evolution
done
```

The principal model is controlled by Hermes. Cached OpenAI Codex models can be discovered automatically; explicit catalog confirmation is optional. Do not enter API keys into DrOmar. For explicit model selection, see the configuration section below.

### 3. Verify agent delegation

In the same session, try a small read-only task in a project containing README.md:

```text
Ask Reader to read README.md and summarize it in one sentence. Do not modify files or use other agents.
```

Inspect the native delegation receipt and the execution summary. Then enter `agent perf` and `usage all`. The model task consumes tokens; the local reports do not require extra model calls.

### 4. Update an existing DrOmar installation

Finish tasks, exit all Hermes sessions, stop the gateway if running, and back up the profile-local `plugin-data/dromar` directory before updating. In PowerShell:

```powershell
hermes plugins update dromar
hermes plugins enable dromar
hermes config set delegation.backend dromar
hermes plugins doctor dromar
```

Restart Hermes and enter `Ask DrOmar`. Your local database is separate from the plugin code. To deactivate, use `Close DrOmar`. Each new session starts inactive. If literal activation hooks are unsupported, use `/dromar ask`, `/dromar close`, `/dromar config` or `/dromar status`.

## Commands

| Product command | Where | Purpose |
|---|---|---|
| Install DrOmar | shell | Install official plugin |
| Update DrOmar | shell | Refresh official code; keep local state |
| Ask DrOmar | session | Activate principal and role routing |
| Close DrOmar | session | Deactivate session-specific behavior |
| Config DrOmar | session | Inspect models, skills, agents, memory, proposals and overrides |
| Evolve-Plan DrOmar | session | Show collected proposals and their status; no inference or changes |
| Evolve DrOmar | session | Read-only evolution plan and next steps |
| /dromar evolve P01 budget 5000 allow-soft | session | Explicitly authorize selected draft development under a soft token budget |
| Approve DrOmar P01 | session | Publish a reviewed local draft without inference |
| Reject DrOmar P01 | session | Dismiss a pending proposal or draft without inference |
| Feedback DrOmar good/bad | session | Record explicit mission feedback |

Portable shell commands: `hermes plugins install omarkamelte/DrOmar` and `hermes plugins update dromar`. On PowerShell, inspect and import the repository's DrOmar.psm1 to expose Install-DrOmar and Update-DrOmar. Hyphenated commands are intentional: no global shell aliases are overwritten. For pinned updates, explicitly select a new reviewed full commit SHA using the native installer. Stop/restart Hermes around updates.

## Bundled starter skills

Ten official skills ship inside `skills/`. The 17 named agents, their skill references, model policies, and reusable scripts have separate registries. No skill bodies are inserted into normal prompts; DrOmar discovers relevant metadata and selects specific IDs for delegation. Seven capabilities are adapted from existing engineering practice (architecture governance, independent review, motion design, architecture discovery, principal engineering, solution architecture, and SEO audit). The SEO package preserves its MIT license and references. Generic versions contain no private project rules. See [starter skills](docs/starter-skills.md).

## Project-local skills and branded PowerShell commands

[Project skill discovery, role binding, local-only privacy and PowerShell setup](docs/project-skills.md). Reuses `.agents/skills` from the active project; no copying private skills to the public repository. After importing the reviewed module with `-NoClobber`, use `Install-DrOmar` and `Update-DrOmar` directly.

## Configuration center

`Config DrOmar` displays a compact agent routing table and the next action. Use `show all` for the full catalog, or `show skills`, `show scripts` and `show models`. Cached OpenAI Codex routes are provisional until a real request succeeds. No automatic paid API-provider switch. No inference call is required by the dashboard. Use `show agents` for role skill references, `show agent WebSearcher`, `show skill seo-audit`, `show script binomial-pmf`, or `disable script binomial-pmf`. Use names or stable IDs for config. DrOmar's actual model is controlled by Hermes, shown when supplied by host metadata; default child routes are predictions, not observed usage. See [component boundaries](docs/components.md).

## Configuration and evolution

Inside Config use `show agents`, `show skills`, `show skill validation`, `disable agent frontend`, `set backend model auto`, `set backend reasoning low`, `show metrics`, `remember a project note`, `show memory`, `propose add a reusable arithmetic formula`, `show proposals`, and `done`. Text commands are deterministic, not unconstrained natural language. See [Sprint 3](docs/sprint-03.md).

Passive observation records repeated improvement opportunities without extra model calls. Use `Evolve-Plan DrOmar` to select proposals, `/dromar evolve P01 budget 5000 allow-soft` for explicit development, and `Approve DrOmar P01` for local publication after review. Bare `Evolve DrOmar` is read-only. Reuse formulas via dromar_calculate, inspect with Config/show scripts, undo with Config/rollback evolution REVISION. See [continuous improvement](docs/continuous-improvement.md). General executable scripts and external skill installs are not automatically enabled.

## Five independently testable sprint checkpoints

Install any branch's pinned full commit using `hermes plugins install omarkamelte/DrOmar --ref SHA`. If already installed, review the new source and explicitly replace the plugin with the native installer's replacement option; back up user data first. Each checkpoint is cumulative.

| Sprint | Preview | Branch | Gate |
|---|---|---|---|
| 1 | 0.1.0 | [foundation](https://github.com/omarkamelte/DrOmar/tree/sprint/01-foundation) | Install, Ask, Close |
| 2 | 0.2.0 | [agents](https://github.com/omarkamelte/DrOmar/tree/sprint/02-agents) | OpenAI-only low-thinking child routes and skills |
| 3 | 0.3.0 | [config](https://github.com/omarkamelte/DrOmar/tree/sprint/03-config) | Config, local settings, proposals, project data |
| 4 | 0.4.0 | [evolution](https://github.com/omarkamelte/DrOmar/tree/sprint/04-evolution) | Bounded evolution, validation and rollback |
| 5 | 0.5.0 | [qualification](https://github.com/omarkamelte/DrOmar/tree/sprint/05-qualification) | Hardening, host contract tests, backup and live qualification checklist |

Check [GitHub Actions](https://github.com/omarkamelte/DrOmar/actions), [sprint gates](docs/sprints.md), and [live qualification checklist](docs/sprint-05.md). CI: `python -m unittest discover -s tests -v`. CI is not a live Hermes/model test.

## Architecture and privacy

Official plugin code, registry and SKILL.md files are separate from profile-local SQLite under Hermes plugin-data/dromar/state.sqlite3. Config choices, capability revisions and reusable local artifacts survive official updates. Project notes, proposal queues and observed metrics are scoped by project identity. Learned reusable roles, skills and formulas are profile-wide. Do not include secrets in proposals. No credentials are read by DrOmar and no user data is automatically published upstream. Hermes owns authentication, context, cache, model transport and native approvals. The bounded arithmetic interpreter does not execute arbitrary Python. User overrides take precedence over learned tuning. Metrics are partial host-reported evidence, not a full billing ledger.

## Roadmap

- 1.0: pass actual Windows/Linux Hermes installation, dispatch, evolution, upgrade and rollback gates; measure token savings and qualify a stable distribution.
- 1.x: safe reviewed external skill provenance and installation, isolated executable-script development, broader model/effort discovery and evidence-based tuning; improve natural-language configuration and parent routing where native APIs permit.
- 2.x: expand the existing Codex adapter to the full local governance and role contracts.
- 3.x: Claude Code adapter; optional other model providers after separate qualification. No claim of present support.
- Later: signed versioned releases, contribution workflow and measured cross-runtime quality.

The repository is public. An explicit redistribution license has not yet been selected by its owner. See the current source and CI for evidence; no claim of production readiness until the real Hermes gates pass.

### v0.6.1 quick start

Use an OpenAI parent in Hermes. If the native advanced-delegation slash command is unavailable, exit the session and run `hermes config set delegation.backend dromar` from the shell, then open a new session. Then type `Ask DrOmar`. No manual catalog confirmation is needed when the Codex model cache is available. `Config DrOmar` is optional. `Evolve-Plan DrOmar` displays the latest 100 proposals for the current project, including pending and applied statuses; it does not authorize evolution. Since v0.8.0, `Evolve DrOmar` is read-only; explicit selection, soft-budget consent and separate publication approval are required. Native parent model and backend changes remain explicit; no hidden global configuration changes.

## v0.7.0 configuration and mission plans

DrOmar is the principal's display name. Recommended parent: `/model gpt-6.3-astra --reasoning low`; Hermes owns the actual parent, so the dashboard never pretends it changed. Config displays numbered agents and eligible model IDs. `setmodel agnt03 model 05`, `change reader model to terra`, `setthink Reader low`, `disable Researcher`, `models`, and `done` work without inference. A failed parse or explicit `ask ...` may use the current OpenAI model to interpret a single validated configuration command. The fallback is not general command execution. The native picker/cache can change; check `models` before assigning a number. Reasoning options are read from Hermes or Codex metadata when available; unavailable metadata is reported honestly. Mission previews identify selected agents, skills, scripts, predicted model and goal before delegation; live notice delivery depends on Hermes client support. The plugin posts the plan as a separate notice; no new approval gate is imposed. Color-coded symbols remain visible in text-only clients.

## v0.7.1 — Quiet mission display

- One blue-marked DrOmar mission notice with selected agent, route, skills and a short goal; ordinary Hermes activity and the answer are left unchanged.
- A paraphrased delegation goal does not repeat the plan. New agents, changed capabilities, extra dispatches and successfully loaded unplanned skills/formulas produce short separate Plan Update notices.
- Execution Summary is generated from host-reported main-loop API usage and child lifecycle events, not model-written estimates or log searches. Duplicate request IDs are ignored. Parent and child sessions are linked through native turn/session identifiers, with separate accounting for unrelated turns; absent or ambiguous metadata is reported as partial. Cached/reasoning details are not added to provider total again. Auxiliary requests and failed attempts may not be covered. This is not the subscription quota counter or a complete billing ledger.
- Background delegation defers the summary until its linked completion turn where the host exposes the continuation origin/identity. Concurrent or older-host continuations without reliable correlation are not guessed. Use `/dromar usage` for the latest observed snapshot (in-memory, not a historical billing store).
- Hermes owns notice timing and styling. `ctx.post_message` is plain text; blue markers and separate rules distinguish DrOmar. Classic CLI may queue notices until turn-end; child updates may wait until the parent resumes. Streaming, native tool output, provider selection and existing approvals are not overridden. A live test on the installed Hermes version is required for exact before/after placement.

## v0.8.0 — Evidence-based continuous improvement

Default **Passive**: no extra model calls, no transcript/argument storage, no automatic tuning. Runtime observations are local and project-scoped. Repeated failures or unplanned skills generate one evidence-linked proposal after three distinct events. Existing proposals remain. Use `Evolve-Plan DrOmar` to inspect the backlog, `Config DrOmar` → `show evidence`, `show performance`, `show evolution`, `show evolution runs`. `Feedback DrOmar good` or `bad` rates the most recent completed mission in this session/project. Completion is not correctness; task mix and incomplete receipts limit interpretation.

Set `set evolution mode off|passive|assisted|budgeted`, `set evolution budget 5000`, `set evolution max-proposals 3` in Config. Off disables improvement observation/development. Assisted permits one optional suggestion during normal work and may incur extra model-loop tokens; explicitly opt in. Budgeted is the passive lane with manual spending controls; no unattended automatic mode. Bare `Evolve DrOmar` is read-only. Select proposal IDs in `/dromar evolve P01 budget 5000 allow-soft` (direct slash command, no parent inference). It runs at most two auxiliary calls per proposal, caps output, checks a conservative input estimate and actual reported usage before further calls, and stops on missing usage, failure, route mismatch or exhausted budget. Hermes does not expose a guaranteed total-token cap; without `allow-soft` no call is made. Host retries/overhead and input tokens can exceed the soft target; this is not a billing/quota cap. A hard-cap request fails closed.

Results are reviewed **drafts**, never automatically published. Inspect `show draft P01` in Config, then `Approve DrOmar P01` or `Reject DrOmar P01`. Approval reruns existing deterministic validation and writes only to the local learned layer; user pins and official files are protected. `rollback evolution REVISION` restores the previous local state. No arbitrary executable script installation, external skill downloads, or automatic changes to plugin code. The current builder supports bounded formulas, text skills, new roles, and explicitly user-requested unlocked route tuning. A crash may leave a run locked; inspect `show evolution runs` before any recovery. No automatic retry is scheduled.

## v0.10.0 — Performance and feedback

Use `good`, `vgood`, `bad`, `vbad`, `agent perf`, `skill perf`, `rename Reader Ali`, `suggest Ali ...`, `usage all`. Persistent project-scoped token and feedback ledger, stable display aliases and evidence-linked suggestions. No extra model calls for recording or reports. See [Performance & feedback](docs/performance.md) for all commands, thresholds, measurement limitations and optional terminal colors.
