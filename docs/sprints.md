# Sprint gates

1. v0.1: install/update via Hermes plugin manager, literal commands, activation scoped to session, durable state. Unit tests plus real Hermes smoke test. Low thinking via native /reasoning low; no model routing yet.
2. v0.2: role registry and capability discovery, OpenAI-only routes, low reasoning, actual delegation receipts; cheap adequate route and no unnecessary fan-out. Gate: observed child provider/model/effort, no unwanted delegation.
3. v0.3: Config, explicit model/effort overrides and user locks, skills details, disabling, proposals, task metadata, project boundaries. Gate: isolation and update preservation.
4. v0.4: Evolve queue, staged changes, independent review and validation, safe publication, local revision and rollback; no autonomous plugin installation or privilege growth. Gate: rejected candidate leaves state unchanged; validated candidate becomes usable.
5. v1.0: real Windows/Linux Hermes qualification, packaging, release and documentation. Gate: fresh install, upgrade, rollback, representative multi-project workload, actual token benchmark. Future Codex and Claude Code adapters; no promise of compatibility before testing.
