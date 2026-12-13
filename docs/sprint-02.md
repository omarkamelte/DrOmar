# Sprint 2 preview

After installing this exact commit, choose an OpenAI model in Hermes /model and /reasoning low for the principal. The 14 specialist definitions are all low reasoning. Child routes enforce provider, model, effort and an empty fallback chain via Hermes. Native backend selection is explicit so EngOmar does not rewrite global Hermes settings behind the user's back.

1. /engomar models shows cached advertised models, not guaranteed access. Confirm actual IDs in /model. Start with one authenticated provider only (openai-codex for subscription, openai for API).
2. In your Hermes config.yaml add the following block under the existing delegation section (merge keys; do not duplicate the section). Replace these example models with your actual confirmed IDs:

```yaml
delegation:
  max_concurrent_children: 3
  max_spawn_depth: 1
  worktree_isolation: true
  backends:
    engomar:
      provider: openai-codex
      models: [gpt-6-luna, gpt-6.2-sol, gpt-6.3-astra]
```

3. Inside Hermes: /delegation engomar --now, then Ask EngOmar. If --now is unavailable, switch backend then start a new session. Enable delegation and skills toolsets in Hermes if missing.
4. /engomar agents lists roles. Ask: "Use exactly one EngOmar researcher agent to review the README. Show the actual route result, and do not edit files." Verify the actual Hermes delegate_task route includes backend engomar, label researcher, provider openai-codex, model, reasoning_effort low. Try a complex architecture task and check the route. Do not count a model's text claim as a receipt.
5. Close EngOmar. Ordinary prompts no longer receive EngOmar guidance. To restore native backend selection, explicitly use /delegation default --now (or your prior backend). A session's prior context can persist. No global config is silently switched.

Model families are relative capability/cost heuristics, not measured prices or usage limits. A single confirmed model works as a deliberate fallback; otherwise no adequate recognized tier fails closed. Parent model selection/effort are still native Hermes controls. User catalog and model-specific effort validation will be enhanced in Sprint 3. Skills are explicit Hermes plugin skills (engomar:engineering-workflow, engomar:validation, engomar:research). They are not silently activated globally.

Tests: python -m unittest discover -s tests -v. Live Hermes delegation and child receipt verification remain required before acceptance.
