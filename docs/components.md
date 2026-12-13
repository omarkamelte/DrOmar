# Component boundaries (0.6.0)

- registry/agents.json: stable identities, unique display names, responsibilities and enabled defaults.
- registry/skill-bindings.json: references to independently stored skills, not instructions or skill bodies.
- registry/model-policy.json: separate OpenAI routing and low reasoning defaults.
- skills/<id>/SKILL.md and references: independently loaded by native skill tools.
- scripts/formulas/<id>.json: bounded declarative formulas; registry/scripts.json lists manual maintenance tools.
- core/capabilities.py: metadata-only discovery, local overlays and enabled status.
- core/dashboard.py: terminal configuration view, no model calls.
- Hermes adapter: explicit selected capability IDs are validated before being passed in child context. If Omar selects none, none are injected. The agent loads relevant bodies through native tools, respecting trust and approvals.

Reader extracts local evidence; WebSearcher retrieves public sources; Researcher synthesizes evidence; ToolOperator operates authorized tools. Avoid delegation when a deterministic command or direct action suffices. Display names are not model IDs. Existing agent IDs and user overrides remain compatible. New locally evolved roles retain their stored IDs.

Config uses actual user-confirmed catalog for route previews; no model usage is fabricated. Live Hermes qualification is still required for optional delegate fields, hook rendering, child tool availability and route receipts. No new provider or sandbox permissions are added.
