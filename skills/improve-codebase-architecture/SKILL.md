---
name: improve-codebase-architecture
description: Perform read-only architectural discovery to identify reusable capabilities, excessive coupling, shallow interfaces and testability improvements before refactoring.
---
# Improve codebase architecture

Use architecture-governance. Inspect project documentation, glossary, ADRs, relevant history, implementation and tests. Start in the requested domain; identify owners, interfaces, dependencies, duplicate responsibilities and change hotspots.

A useful module hides complexity behind a narrow stable contract. Examine business changes spanning unrelated files, parallel implementations of facts, fragile integration seams and tests bypassing real behavior. Consider whether an abstraction concentrates or merely displaces complexity.

Build a reuse matrix: capability, existing evidence, owner, callers, supported behavior, gap, security constraints and recommendation (reuse, extend, extract, replace, defer). Similar names do not establish semantic equivalence. Preserve accepted decisions unless evidence justifies reopening.

For each candidate, report evidence, call/data flow, problem, proposed owner/interface, before/after view where useful, caller and test impact, migration/rollback, risk, effort basis, confidence and alternatives. Rank by value, correctness, risk reduction and effort—not number of abstractions.

Keep discovery read-only; no external upload, third-party script execution or implementation unless authorized.
