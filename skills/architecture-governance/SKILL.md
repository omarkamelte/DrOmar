---
name: architecture-governance
description: Coordinate architecture discovery, design, engineering challenge, independent review, approval and verification of consequential software changes.
---
# Architecture governance

Use for significant changes to boundaries, data, authorization, integrations or deployment. Read project instructions and discover actual architecture and working state before deciding. Skill guidance is not authorization.

## Invariants
- Identify a single authoritative owner per fact; avoid undocumented duplicate writes.
- Discover project-specific domain rules, technology, entitlements and data ownership. Never transplant assumptions from another project.
- Preserve backward compatibility, security, privacy, recovery, audit and existing behavior.
- Enforce authorization and isolation at trusted boundaries. Verify tenant and entitlement isolation where applicable.
- Choose the smallest coherent design satisfying approved requirements; do not add infrastructure without evidence.

## Gates
1. Discovery: use improve-codebase-architecture; inventory evidence and reuse opportunities without modifying implementation.
2. Design: use solution-architect; compare alternatives, define interfaces and produce a decision/ADR draft.
3. Engineering challenge: use principal-engineering; examine invariants, concurrency, failure modes and verification.
4. Independent review: use architecture-reviewer; reconcile evidence and disagreements.
5. Approval: present recommendation, alternatives, risks, scope and migration/rollback. Follow project approval rules before material architectural implementation.
6. Implementation: make authorized changes, preserve unrelated work, use isolated fixtures.
7. Verification: follow project test/CI policy. Run applicable regression, authorization, failure/recovery, migration and isolation checks. Never claim tests passed without execution.
8. Handoff: report scope, changed files, actual results, blockers, residual risks and rollback. Do not merge or release unless authorized.

Separate observed facts from requirements, assumptions and proposals. Cite actual paths and evidence. Report unavailable tools and incomplete gates.
