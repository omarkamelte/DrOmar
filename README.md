# EngOmar

Self-evolving multi-agent engineering framework. Hermes first, OpenAI only in v1.

**Ask. Execute. Evolve.**

EngOmar is a local-first orchestration layer, not an inference provider. Hermes owns authentication, model calls, context, prompt caching and native tool approvals. No credentials or project conversations are uploaded by EngOmar. All initial agents use low reasoning; routing should prefer the lowest-cost available appropriate OpenAI model and escalate only within explicit user policy.

## Sprint roadmap

| Sprint | Target version | Runnable delivery |
|---|---|---|
| 1 | 0.1.0 | Install/update, session activation and close, doctor, smoke tests |
| 2 | 0.2.0 | Agent registry, OpenAI model discovery/routing, skill selection and delegation |
| 3 | 0.3.0 | Config, user overrides, proposals, project-scoped knowledge and metrics |
| 4 | 0.4.0 | Evolve: review, stage, validate and publish local improvements with rollback |
| 5 | 1.0.0 | Cross-platform qualification, security, documentation, stable distribution |

Future: Codex and Claude Code adapters after Hermes acceptance; additional providers only after v1. No fork of Hermes required.

Official commands: Install EngOmar and Update EngOmar (shell); Ask EngOmar, Close EngOmar, Config EngOmar, Evolve EngOmar (Hermes session). A portable CLI and slash aliases are permitted compatibility paths. The official package is separate from local state and user overrides. An update never replaces learned capabilities. Evolution never changes official code or increases privileges.

Status: initial repository. No sprint is accepted until its automated tests and documented Hermes smoke test pass. See sprint branches for runnable previews.
