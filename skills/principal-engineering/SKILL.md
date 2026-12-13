---
name: principal-engineering
description: Apply engineering judgment, architecture invariants, single source of truth, change safety, test evidence and dependency discipline.
---
# Principal engineering

Use architecture-governance for consequential architecture changes and follow repository policies.

## Pre-change checkpoint
Record goal, scope, actual code/data flow, affected consumers, invariants, risk tier, verification and rollback. Label missing evidence. Obtain approval of material design decisions under project policy.

## Disciplines
- Inspect real code, migrations, configuration and tests.
- Identify authoritative owners and interfaces. Avoid competing writable facts, cycles and business logic duplicated in UI.
- Expose actionable failures. Analyze retries, fencing, cancellation, duplicates and partial completion.
- Implement the smallest approved coherent change; separate unrelated refactors.
- Respect concurrent work, least privilege and isolation. Use disposable fixtures and synthetic data. Do not expose secrets.
- Verify through public behavior; test regressions, negative authorization, failure, concurrency and tenant boundaries where relevant.
- Exhaust existing facilities before adding dependencies; review maintenance, license, vulnerabilities and cost.
- Inspect the diff against claims. Record commands, environment, commit and actual results. Distinguish passed, failed, blocked, not run and not applicable.
- Obtain independent challenge where available; otherwise disclose self-review.

Deliver preflight, invariants, risks, implementation scope, test plan, findings and evidence ledger.
