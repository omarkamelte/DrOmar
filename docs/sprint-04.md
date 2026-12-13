# Sprint 4 — bounded local evolution preview (historical)

> Superseded by [v0.8.0 continuous improvement](continuous-improvement.md). The bare Evolve command now only shows a plan. Use selected, budget-approved development and separate publication approval. The previous automatic publication workflow below is retained as historical context, not current instructions.

Prerequisites: Sprint 3 configured, active EngOmar, native Hermes OpenAI provider, consent to the explicitly declared model/provider override capabilities, and engomar toolset enabled. Use /reasoning low for the principal. The engomar_evolution auxiliary slot defaults to low; keep its reasoning at low and do not configure non-OpenAI fallbacks. Hermes owns auth and consent. No provider credential is read by EngOmar.

In Config EngOmar:
```
confirm models openai-codex YOUR_AVAILABLE_MODEL_IDS
propose add a formula for independent probabilities p*q with test cases
show proposals
done
```
Then Ask EngOmar, Evolve EngOmar. The exact user command creates a single-use five-minute authorization for the current session and project. The agent calls engomar_evolve once. It processes at most three pending proposals with two bounded, separately prompted host LLM calls per candidate (capability developer, independent reviewer). The reviewer is not a security guarantee; deterministic validation and a transaction must also pass. Model calls use selected OpenAI models and the consented native auxiliary API, not an external client. On errors, proposals remain pending and a reason is returned. No background learning. Inspect actual tool receipts.

Supported automatic evolution: a new role (always low initially), text-only local skill, a bounded reusable arithmetic formula, or a user-requested tuning of an unlocked non-principal role with confirmed route/effort. General Python/shell scripts, external skill downloads, plugin installs, and autonomous performance tuning without comparative benchmarks are deliberately deferred; this is a safe first slice, not a complete arbitrary-code evolution engine. The arithmetic DSL uses an AST whitelist with no eval/exec or subprocess, validates test cases and is reused through engomar_calculate. Built-in formulas independent-events and binomial-pmf are provided. No arbitrary code gets auto-executed. Text skills remain data and are retrieved with engomar_skill. External code and references need a reviewed future lane.

Show scripts in Config. Test a formula through the tool (e.g. independent-events with p=.5,q=.4). Use "rollback evolution REVISION" in Config to undo a revision; changes are local and don't overwrite explicit user overrides. Verify update preserves SQLite. Config/Close revoke stale grants. A fresh Evolve command is needed to process additional proposals.

The safe automatic lane is not an OS sandbox and doesn't govern other Hermes tools. Keep Hermes approvals and file restrictions enabled. No claims about real model usage or speed until a live smoke test.
