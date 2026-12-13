# Sprint 3: local configuration and proposals

Install the Sprint 3 commit as a preview. In Hermes run Config EngOmar. Confirm the model IDs actually available in your /model picker, e.g.:
```
confirm models openai-codex gpt-6-luna gpt-6.2-sol gpt-6.3-astra
show models
set backend model gpt-6.2-sol
set backend reasoning low
disable agent frontend
disable skill validation
show skill validation
propose add a database specialist
show proposals
remember use the repository acceptance tests
show memory
done
```
The syntax is controlled text, not arbitrary natural-language mutation. Model availability in the cache is not proof of entitlement. Non-low effort changes require the Hermes provider to expose a supported-effort vocabulary. The principal's actual model and reasoning still use native /model and /reasoning. Enable the engomar toolset in Hermes if proposal tool is missing. Start a new session after switching native delegation backend, then Ask EngOmar. Ask an agent to propose an improvement; confirm the queue. No proposal is automatically applied. Evolve is Sprint 4.

Disabled EngOmar skills are blocked by the pre-tool hook when the namespaced skill_view tool is called; unrelated native Hermes skills are not controlled. This is not a hostile-agent sandbox. User overrides and capability metadata are in the profile-local SQLite file. Project notes, proposal queues and model-use metrics are separated by project hash. Metrics count only observed parent-session API requests and only fields provided by Hermes; null is unknown, not zero. No raw transcripts or secrets are collected. Local project notes are explicit and not automatically injected in this preview.

Smoke: two sessions, two different project roots; verify no cross-project notes/proposals, disable an agent and verify route refusal, change model and verify actual route, restart and confirm persistence, update and confirm local choices remain.
