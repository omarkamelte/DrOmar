# Mission display acceptance (v0.7.1)

Use an activated EngOmar session with the native engomar delegation backend. Ask: "Delegate to Reader to read README.md and summarize it in three lines." Expect one EngOmar Mission Plan notice, ordinary Hermes delegate/activity output, the original three-line answer, and a separate EngOmar Execution Summary. A reformulated goal is not a new plan. Request a real extra role/skill and verify only the difference is announced. Compare observed usage with Hermes native receipts; do not treat the displayed total as subscription quota.

Tests use host doubles and pure state transitions. They cover duplicate previews and API IDs, async continuation and unrelated intervening turns, added role and skill, missing/ambiguous metadata, rejected dispatches, and summary deduplication. They do not emulate the live client renderer or prove the installed host emits every callback. Use /engomar usage to inspect the current snapshot if a notice cannot be delivered. No ANSI escape injection, extra inference calls, direct Hermes database reads, or answer rewriting is used. Mission correlation is bounded and in-memory; a gateway reload may lose an unfinished snapshot.

Native contracts: https://hermesagent.com/docs/developer-guide/observer-hooks and https://hermesagent.com/docs/user-guide/features/plugins (Posting a live message).
