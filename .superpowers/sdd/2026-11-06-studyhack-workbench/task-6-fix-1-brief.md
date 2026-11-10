# Task 6 fix round 1 brief — 超时部分成功、Atom 结构与 Crossref 标题

Project root: D:/AIC智能体互联/code/yanban-studyhack
Original brief: D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-6-brief.md
Original report: D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-6-report.md
Base for scoped fix: task-6-head

## Binding boundaries

- Read the original brief and report. Their requirements remain binding; this brief resolves the independent review findings only.
- Do not dispatch subagents, initialize Git, commit, push, access cloud services, install Deno/dependencies, call a model, or make real provider requests.
- Do not add UI or modify earlier-task core algorithms. Keep changes within Task 6 provider/tests and the appended report.
- Use TDD for each behavioral fix: add the focused negative controls and run them against the current implementation to capture expected RED before editing production code; then make the smallest fix and capture GREEN.

## Important 1 — preserve fulfilled providers at the overall deadline

Current `functions/providers/search.ts:65-73` races `Promise.allSettled(requests)` against one deadline. If the deadline wins it returns no papers and marks every source failed, even providers that already fulfilled.

Add a fake-timer test with:
- Crossref permanently pending and ignoring abort;
- OpenAlex promptly returning one valid paper;
- arXiv promptly returning a valid empty Atom feed.

At 12 seconds the required result is the OpenAlex paper and `failedSources: ['crossref']`, not an empty result with all three failed. Prove the new assertion fails on the current implementation.

Refactor the deadline composition so `Promise.allSettled` can observe each provider's already-settled outcome when the shared 12-second deadline expires, while still forcing still-pending providers to settle as failures. Preserve the 8-second source abort, the 12-second upper bound even when fetch ignores abort, fixed source order and zero unhandled rejections. Do not merely wait for all pending fetches or drop the overall deadline.

## Important 2 — malformed trusted Atom must not become empty success

Current `functions/providers/parsers.ts:127-134` accepts structurally malformed documents such as:

```xml
<feed xmlns="http://www.w3.org/2005/Atom"><broken></feed>
```

and accepts a valid entry followed by an unclosed mismatching element. Add negative controls for both shapes and prove they are currently accepted (RED). They must throw `invalid_arxiv_atom` and therefore place arXiv in `failedSources`, never return an empty/partial success.

Implement minimal balanced-tag/well-formedness validation for the supported Atom document shape before extracting entries. Handle the existing XML declaration, namespaced tags and self-closing tags used by arXiv. Reject mismatched or unclosed tags. Do not add an XML dependency, execute external entities, broaden accepted origins, or claim to be a complete XML-spec parser. Keep the existing trusted Atom namespace and `https://arxiv.org/abs/...` entry checks.

Add a search-level assertion for at least one malformed-but-namespaced document so the source-level failure semantics are exercised, not only the parser throw.

## Important 3 — remove JATS markup from Crossref titles too

Current `functions/providers/parsers.ts:64-65` decodes title entities but leaves actual JATS tags. Extend the title fixture or add a focused case with actual `<jats:italic>` markup and an encoded entity. Require clean text with markup removed, entities decoded and whitespace normalized. Capture RED before changing the title path, then reuse the existing minimal markup-cleaning behavior for the title without changing the abstract semantics.

## Minor coverage closures

Add direct regression assertions for existing behavior so later changes cannot silently remove these requirements:

- response field/author limits and rejection of an untrusted arXiv entry URL;
- canonical `key` generation and cross-provider DOI deduplication through `searchAll`;
- handler query length 121 returns 400 without invoking `deps.search`.

These characterize already-present behavior and may pass immediately; label them as coverage additions, not behavioral RED fixes.

## Verification and report

Run and record actual exit codes/output for:

1. Each new behavioral negative control against the old implementation (RED).
2. The same focused tests after minimal fixes (GREEN).
3. `npm test -- tests/search.test.ts tests/handler-search.test.ts`
4. `npm test`
5. `npm run typecheck`
6. `npm run build`

Append `Fix round 1` to `.superpowers/sdd/2026-11-06-studyhack-workbench/task-6-report.md`, including findings addressed, exact RED/GREEN evidence, final verification, files changed, self-review and remaining limitations. Do not rerun real provider traffic, and do not claim Deno/cloud compatibility.
