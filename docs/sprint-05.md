# Sprint 5 — qualification preview (0.5.0)

## Evidence gates

CI runs pure Python unit tests and a fake Hermes host contract test on Windows and Linux, Python 3.11 and 3.12. The fake host exercises plugin registration, session activation/isolation, confirmed OpenAI route selection, disabled roles, one-use evolution authorization and reusable formulas. It does not exercise the actual Hermes runtime or a real model.

Live checklist (record pass/fail, installed Hermes version, exact EngOmar commit, provider/model ID, observed effort, and sanitized receipts):

1. Fresh install: run `hermes plugins doctor engomar`; enable and restart. Verify Ask/Close and slash fallback. A new session must remain inactive. Use a disposable Git project.
2. Select an authenticated OpenAI model via /model and /reasoning low. Confirm exact IDs in Config, select the engomar native delegation backend with /delegation engomar --now (or start new session after configuration). Enable EngOmar tools in Hermes if necessary. Request backend work and inspect actual child model/effort in native output. Disable a role and retry. Verify no unwanted child calls for a simple request.
3. Configure a pinned model, disabled skill, a project note and proposal. Close/reopen; change projects; confirm private notes/proposals do not cross project boundaries. Explicitly confirm user model entitlements; cached picker IDs may be stale.
4. Propose a simple arithmetic formula, then Ask and Evolve. Verify native developer/reviewer receipts, validated test cases and actual result using engomar_calculate. Reject unsafe formula. Retry without explicit Evolve: no publication. Roll back the revision in Config. Learned capabilities are profile-wide; proposal text and notes are project-scoped. Never propose confidential project-specific details as reusable capabilities.
5. Stop Hermes, back up its profile-local plugin-data/engomar/state.sqlite3, update official plugin, restart; verify local settings/proposals/skills remain. Test rollback by reinstalling a previously reviewed pinned commit. Preserve database backups; older sprint code may not expose new data. Use the explicit backup script or SQLite backup.
6. Compare a representative task in baseline Hermes versus EngOmar, same provider/model, project state and output criteria. Report input/output/cached tokens separately, child and auxiliary usage if available, wall time, quality, and failures. Unknown metrics are not zero. No claim of savings until measured.

## Release limitations

This is a qualification candidate, not a production certification. Actual Hermes hook timing, provider capability grants, tool schemas and delegation support must be verified on the installed release. No automatic principal model switching; use native /model and /reasoning. Auxiliary reasoning defaults low, subject to native configuration. No general executable-code installation, external skill ingestion, or unbenchmarked autonomous tuning. Agent/skill proposals are reusable local data, not permission elevation. No guaranteed sandbox beyond Hermes and the bounded formula interpreter. Official releases are Git commit pins; no signed release artifacts yet.

See also the [Hermes plugin authoring guide](https://hermes-agent.nousresearch.com/docs/developer-guide/plugins) and [Hermes marketplace](https://hermes-agent.nousresearch.com/marketplace).
