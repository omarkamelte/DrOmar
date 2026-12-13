# Bundled starter skills

Seven added starter capabilities ship with EngOmar without requiring access to another project. Existing engineering-workflow, research and validation remain. Generic engineering and motion workflows are adapted from project-authored material; private business rules, infrastructure, product names, selectors and CI policies are intentionally omitted. The SEO audit package retains its upstream version, MIT license and references.

Role mapping is defined in registry/agents.json. All existing roles retain low reasoning and auto-model defaults. Skills are loaded on demand, not as complete bodies in every prompt. The principal and native delegated tasks receive role-appropriate skill IDs; actual skill loading depends on Hermes registration and native skill tools. Use Config EngOmar / show skills / show agents / show skill architecture-governance. Disable or enable official skills by unprefixed ID. Project-local skills remain separately discoverable and subject to Hermes trust and scanning. Project-specific policies override generic guidance.

## Diagnostics
Manifest uses Hermes provides_tools and provides_hooks declarations matching actual registrations. Restart Hermes CLI/gateway after updating. Run hermes plugins doctor engomar. Successful diagnostics verify loading and registration, not end-to-end tool execution.

## Provenance
Generic starter workflows adapted for this package from maintainer's engineering practices. SEO source and license are under skills/seo-audit; motion source inspiration is documented in the skill.
