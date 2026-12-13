---
name: solution-architect
description: Design and evaluate cross-module features, systems, SaaS boundaries, integrations, APIs and data ownership before significant implementation.
---
# Solution architect

Use architecture-governance as controlling workflow.
1. Establish requirements, non-goals, constraints, quality attributes and current state from actual documentation, source, tests and migrations. Separate facts from assumptions.
2. Map UI, domain, authoritative data, commands, interfaces, authorization, events, workers and dependencies where relevant. Identify existing capabilities and ownership.
3. Compare at least two viable approaches, including minimal evolution or no change when appropriate. Evaluate cost, performance, security, coupling, consistency, recovery, migration, deployability and reversibility.
4. Define ownership, contracts, state transitions, transaction boundaries, authorization, isolation, audit, failure modes, idempotency, retention and observability. Use C4 context/container/component diagrams where useful.
5. Draft ADR: context, alternatives, recommendation, tradeoffs, consequences, assumptions, migration, rollback, acceptance, risks and open decisions. Quantify NFRs only from evidence or approved targets.
6. Hand off to principal-engineering and architecture-reviewer; follow approval gates before material implementation.

Deliver evidence inventory, current-state map, reuse matrix, option comparison, proposed design, security/data boundaries, phased migration and test gates. State what was not inspected.
