# Efficiency and observability — first increment

Baseline: `7f5c44b`, 66 unit/contract tests passed. Installed host inspected: Hermes 1.0.2, `750c82d8c6ea`. The reported 54,150 tokens are a historical observed total, not a controlled baseline. Provider data from that run was not available here; no allocation to individual prompts, history, skills or tool results can be recovered from the total. The supplied interaction shows three full skill loads and no Reader dispatch. The old plugin injected the full role roster on every active turn. Both increase input context, but their share of the total is unmeasured.

The installed host emits canonical usage: `input_tokens` excludes cache and `prompt_tokens` adds cache read/write back. The old ledger preferred `input_tokens`, so its input column could understate total input even when `total_tokens` was correct. The shared adapter uses full prompt input and leaves ambiguous canonical zero cache/reasoning detail unknown. Existing entries are not rewritten; historical rows may retain the old semantics. Raw OpenAI Chat and Responses details are subsets, not additive. Host API receipts do not prove every attempt, auxiliary call or reasoning setting was observed. Model labels may fall back to the host-requested model when a response model is absent.

The old plan tool asked the model to render its fallback when host delivery failed. This created a path for plan text to enter the answer; it does not prove the cause of a particular transcript. This change removes that instruction. `post_llm_call` is a finalization hook, not proof that a frontend has already displayed the answer. The installed `post_message` uses a bound gateway route. Plain CLI delivery, post-answer ordering, and the three live presentation modes are not implemented by this increment. Hermes, not DrOmar, owns native tool logging and the terminal focus/tool-progress controls. No Hermes core or global configuration was changed.

## Benchmark protocol (provider runs outstanding)

Run base and feature in isolated Hermes test profiles on the same host revision, with the same explicit parent and child model IDs, reasoning settings, instructions, tool configuration, and source inputs. Capture each mission's `usage #ID calls` output and client rendering; record cold and warm trials separately. Compare input, cached/uncached, output, reasoning, observed call count, elapsed duration, and child-call overhead. Score factual correctness against source anchors and verify that actual progress precedes final text. Compare direct vs Reader as a separate matched trial before choosing a delegation threshold.

1. Conversation: ask for the difference between a Git tag and branch.
2. GitHub summary: summarize DrOmar pinned at `7f5c44b`; require purpose, workflows, and limitations.
3. Large document: summarize a pinned `docs/` bundle; verify citations against its original paths.
4. Codebase inspection: map a pinned Hermes checkout's turn lifecycle and identify hook owners.
5. Multi-file implementation: apply the same small feature and test spec to a clean disposable checkout.
6. Specialist mission: extract facts from pinned repository sources and independently cross-check them; compare direct and delegated runs.
7. Long conversation: replay a fixed history and repeat a pinned follow-up; require provider-reported cache detail to measure the warm case.

No matched provider trials were recorded. Unit and mocked host-contract fixtures check accounting and deduplication, not spend, timing improvements, answer quality or frontend delivery.

## Changes

- Removed the always-injected roster; advised bounded Reader findings only for substantial reading.
- Shared token normalization between the live summary and persistent ledger.
- Added duration, observed-call coverage, compact per-agent totals, and input/cache/reasoning buckets. Call details now include duration and host-reported effort if present.
- Removed the plan-to-answer fallback path.

Validate the branch with `python -m unittest discover -s tests -q`. Do not replace an active plugin to validate this increment; use a disposable profile with an isolated plugin copy and existing authorized OpenAI access.
