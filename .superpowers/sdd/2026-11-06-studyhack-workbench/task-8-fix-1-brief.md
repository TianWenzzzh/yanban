# Task 8 fix round 1 brief — 排除理由可编辑、部分坏记录可用与状态故障覆盖

Project root: D:/AIC智能体互联/code/yanban-studyhack
Original brief: D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-8-brief.md
Original report: D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-8-report.md
Base for scoped fix: task-8-head

## Binding boundaries

- Read the original brief and report. Their requirements remain binding; this brief closes scoped review findings.
- Do not dispatch subagents, initialize Git, commit, push, access cloud, install dependencies/Deno, call real literature sources/models/databases, or make any external network request.
- Keep Task 9 compare/matrix, Task 10 project switching/frozen sample, Task 11 broad exception polish, and Task 12 quota out of scope.
- Browser tests must run against the real `dist` build, reuse the existing harness, and intercept only `/functions/v1/app/search`.
- Use TDD for behavior fixes: add focused failing browser/unit assertions against the current implementation, capture RED, then make the smallest fix and capture GREEN. Characterization tests that already pass must be labeled as such.

## Important 1 — an already-excluded paper’s reason editor must be real

Current excluded rows display an editable-looking reason input and save button, but `exclude/draft` and `exclude/commit` silently discard edits when no pending exclusion was opened. This is false UI.

Add a browser scenario that:

1. searches two papers;
2. excludes one with `不相关`;
3. switches to the excluded filter;
4. edits the existing reason to `主题不匹配`;
5. saves;
6. reloads and verifies the new reason persists;
7. verifies the paper remains excluded.

Capture this scenario’s RED against the current implementation.

Implement the smallest coherent state change: editing a reason on an already-excluded paper should open/replace a pending draft for that same paper, then commit updates only that paper’s `exclusionReason` while retaining `status: 'excluded'`. Cancel should discard the draft without changing the stored reason. Do not clear the reason merely because the user edits an existing excluded row.

## Important 2 — one malformed paper must not discard all valid results

Current `parseSearchResult` rejects the entire search success payload if any paper record is malformed. Add a browser scenario where the mocked payload contains one valid paper and one paper missing its required URL. Required behavior:

- the valid paper renders;
- no unexplained console/page error occurs;
- the result is treated as a successful partial payload rather than `invalid_response`;
- if every paper record is invalid, the client still returns `invalid_response`.

Capture RED against current code.

Change the client to validate records individually: drop only malformed paper entries while preserving valid ones. Top-level shape errors and an all-invalid paper list remain `invalid_response`. Do not weaken required fields for each accepted paper.

## Minor coverage to close in this round

1. **Reason accessible names**: each exclusion reason label must uniquely identify its paper, matching the status select pattern. Update reason controls and browser locators accordingly.
2. **Restore clears reason**: after restore, assert persisted `exclusionReason === ''`, not only status `unread`.
3. **Redirect wording**: tighten the redirect assertion to `/重定向/` so it cannot pass via generic failure text.
4. **Stale reducer guard**: export the reducer (or add an equivalently small test seam) and add a Vitest unit test dispatching a successful `search/success` with an old requestId; state must remain unchanged. This directly pins the layer e2e cannot observe because abort prevents delivery.
5. **Storage failure and corrupt/multi-project states**: add three controlled browser scenarios using `context.addInitScript`/seeded localStorage:
   - `setItem` throws after a valid state change → nonblocking save warning and export control remain, rendering continues, no page error;
   - corrupt stored JSON → warning, original raw value is not overwritten after a later search;
   - two stored projects → warning that only the first is opened, and a later search does not rewrite/lose the other project.
   These characterize already-required behavior; label them coverage additions.
6. **Final-file RED**: the new Important scenarios must be rerun against the pre-fix implementation so their RED evidence belongs to the final test files.

## Explicitly accepted/deferred

- Repeated successful search replacing paper statuses remains Task 11 behavior because the original brief explicitly says success replaces the current paper list.
- Preview proxy isolation hardening remains Task 13.
- Full axe/keyboard/theme/200% audit remains Task 11/15.
- Frozen sample entry remains Task 10.

## Verification and report

Run and record actual exit codes/output:

1. New reducer unit RED/GREEN.
2. Important browser scenario RED/GREEN against the current implementation.
3. `npm run build && node e2e/library.mjs`
4. `npm test`
5. `npm run typecheck`
6. `npm run build`
7. Recalculate dist gzip/SHA and first-screen budget.
8. Capture fresh desktop/mobile screenshots and personally inspect them; update the report with what was actually seen.

Append `Fix round 1` to `.superpowers/sdd/2026-11-06-studyhack-workbench/task-8-report.md`, preserving the original report. Include exact RED/GREEN, browser evidence, changed files, self-review, and remaining limitations.
