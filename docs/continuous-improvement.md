# Continuous improvement — v0.8.0

## Boundaries
- `policy.py`: persisted user choices; passive by default.
- `evidence.py`: bounded local observations, event deduplication, feedback.
- `observer.py`: deterministic threshold rules and linked proposal creation.
- `budget.py`: selected proposal parsing, call-count and soft token accounting.
- `development.py`: staged development, reviewer gate, local approval/rejection and run ledger.
- `presentation.py`: concise plan, evidence and performance panels.
- Existing `core/evolution.py`: schema/formula validation, atomic publication, revision rollback.

No inference is performed by the observer or read-only commands. No prompts, tool arguments, raw results, URLs or file contents are collected as passive evidence. Project-scoped metadata uses bounded identifiers and hashed event IDs. Evidence is not a quality benchmark. No self-training or automatic routing changes. User-generated/assisted proposals are redacted at intake and treated as untrusted data. Development sees the selected proposal and compact capability IDs only.

## Acceptance
1. Update and run Plugin Doctor. Activate EngOmar. Default evolution mode is passive.
2. `Evolve-Plan EngOmar` displays the backlog without model calls.
3. Run ordinary missions; repeat an allowlisted error three times across distinct events. Expect one linked opportunity; duplicates and approval blocks do not create additional ones.
4. In Config, `show evidence`, `show performance`, `propose add a bounded arithmetic formula`. Exit with `done`.
5. Test `/engomar evolve P01 budget 5000`: no calls. If accepting soft-budget limitations, run `/engomar evolve P01 budget 5000 allow-soft` with a real pending ID. Never assume P01 is present.
6. Review actual usage and draft with `show draft P01`. Approve or reject explicitly. Roll back by reported revision.
7. Test off mode, duplicate proposal, missing usage, provider permission denial and saved budget limits.
8. Compare actual host receipts. Tests are deterministic/contract-double tests, not live-provider billing tests.

Hermes references: https://hermesagent.com/docs/developer-guide/observer-hooks and https://hermesagent.com/docs/developer-guide/plugin-llm-access . The supported plugin LLM API provides max output tokens and returned usage, not a guaranteed total-token cap. Long development calls run through a direct command rather than a time-bounded pre-LLM hook.
