# EngOmar

**Ask. Execute. Evolve.** A local-first multi-agent engineering framework, Hermes first. OpenAI only in v1. All initial agent reasoning defaults to low; avoid extra inference where deterministic tools suffice.

## Sprint 4 preview (v0.4.0)

[Local evolution, reusable formulas, validation and rollback](docs/sprint-04.md).

[Config, local overrides, proposals and metrics](docs/sprint-03.md).

See [Sprint 2 setup and smoke test](docs/sprint-02.md) for native delegation, OpenAI catalog setup and all-low specialist routing.

## Installation and session lifecycle

Requires a current Hermes version supporting native plugin commands and blocking pre_llm_call hooks. Install from PowerShell (or your normal Hermes shell):
```powershell
hermes plugins install omarkamelte/EngOmar
hermes plugins enable engomar
hermes plugins list
```
Review Hermes' trust prompts. Restart Hermes after installation. Select your available OpenAI or OpenAI Codex model via /model, then /reasoning low. EngOmar uses Hermes credentials, context, cache, and tools. It does not request API keys or store transcripts.

Inside a local Hermes session:
```text
Ask EngOmar
```
Expected: EngOmar is active. Try a normal project prompt, then:
```text
Close EngOmar
```
If literal commands do not intercept on your Hermes build, try /engomar ask, /engomar status, /engomar close. If neither works, inspect the plugin list/doctor. No session ID means activation refuses. New sessions start inactive; resuming the same session preserves activation. Prior injected context can remain after Close; /new clears the conversation.

For Install EngOmar and Update EngOmar, the portable equivalents are the native Hermes plugin commands:
```powershell
hermes plugins update engomar
```
Optional PowerShell wrapper: download/inspect EngOmar.psm1 from the repository, Import-Module its path, then Install-EngOmar or Update-EngOmar. No shell profile changes. On Windows commands are hyphenated to avoid overwriting existing shell commands.

For a pinned sprint preview, use hermes plugins install omarkamelte/EngOmar --ref FULL_COMMIT_SHA; a pinned install is upgraded by explicitly selecting a new SHA. User state resides in Hermes plugin-data/engomar/state.sqlite3, not the plugin checkout. The plugin manager handles source/consent and official updates; release signatures and migrations are future gates.

## Five cumulative sprints
| Sprint | Version | Runnable target |
|---|---|---|
| 1 | 0.1.0 | Install/update, activation/close, status |
| 2 | 0.2.0 | Agent registry, OpenAI route selection, delegation, skills |
| 3 | 0.3.0 | Config, overrides, proposals, knowledge and metrics |
| 4 | 0.4.0 | Evolve with staged validation and rollback |
| 5 | 1.0.0 | Qualification and stable public distribution |

See [sprint gates](docs/sprints.md). Future versions: Codex then Claude Code adapters; additional model providers only after v1. No Hermes fork. Official code is separate from local data; no automatic publication of user data. No model is retrained.

## Verification
```text
python -m unittest discover -s tests -v
hermes plugins doctor engomar
```
Live smoke test: Ask, normal prompt, Close, normal prompt, open a fresh session, check inactive. Test update and resume separately. This is a preview, not a certified production release: the authoring environment did not contain a live Hermes instance. Sprint 2 adds native specialist routing when its backend and confirmed model catalog are explicitly configured. Config works via explicit text commands. Evolve now implements a bounded, user-authorized local capability lane with independent model review and deterministic checks. Arbitrary executable scripts and external installs are deferred. No claims about token savings until measured.

Reference: https://hermesagent.com/docs/developer-guide/plugins ; https://hermesagent.com/docs/user-guide/features/hooks ; https://hermesagent.com/docs/user-guide/features/plugins .
