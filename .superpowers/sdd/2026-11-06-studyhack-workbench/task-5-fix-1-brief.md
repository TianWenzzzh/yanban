# Task 5 fix round 1 brief — 示例语义与快照对原子性

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Original brief: D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-brief.md
Original report: D:/AIC智能体互联/code/yanban-studyhack/.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-report.md
Project root: D:/AIC智能体互联/code/yanban-studyhack

## Binding boundaries

- Read the original brief and report first. The original brief remains binding; this brief only resolves the two review findings.
- Do not dispatch subagents, initialize Git, commit, push, access cloud resources, install Deno, call a model, or modify the legacy repository.
- Do not rerun the real arXiv fetch for this fix. Tests and imports must perform no network access and must not modify the real files under `src/demo/`.
- Do not change earlier-task source files, add UI, or broaden the task scope.
- Use TDD: add focused failing assertions/tests and capture their expected RED before changing production code or matrix data; then implement the smallest fix and capture GREEN.

## Finding 1 — answer semantics must match frozen evidence

Current `src/demo/sample-matrix.json` has two semantic errors despite literal evidence matches:

1. ReAct `metric` currently says the method's own absolute success rates are 34% and 10%. The abstract instead says ReAct **outperforms imitation and reinforcement learning methods by** those absolute success-rate margins on ALFWorld and WebShop. Change the answer to explicitly describe a relative improvement over those baselines, not the method's own success rate.
2. Toolformer `dataset` currently labels calculator/search/translation/calendar integrations as evaluation data. The frozen abstract does not identify an evaluation dataset. Change this cell to exactly `{ "answer": "未知", "evidence": "" }`.

Add focused assertions in `tests/sample.test.ts` that would fail on the current matrix and pass only with the corrected semantics. The resulting validated matrix is expected to have 8 filled, 4 unknown, 12 total. Do not weaken any production validator or other test.

## Finding 2 — replace the two snapshots as one failure-safe pair

Current `scripts/fetch-sample.mjs` writes two temporary files and then renames them sequentially. If the second replacement fails, `papers.json` is new while `snapshot-after.json` remains old, and the catch message incorrectly claims existing snapshots were not replaced.

Implement a minimal backup/rollback pair-replacement strategy with these observable guarantees:

- Fully write both new temporary files before replacing either destination.
- Preserve both original destination byte sequences until both replacements have succeeded.
- If any replacement fails, including specifically the second one, restore both original destinations and clean temporary/backup artifacts before rejecting.
- If rollback itself fails, surface that failure; never claim the old pair was preserved when that is unknown or false.
- The top-level failure message must not unconditionally claim that existing snapshots were not replaced. Success logging remains only after the pair has been committed.
- A process crash cannot be made transactionally atomic by ordinary filesystem renames; the required scope is caught-operation failure with rollback, not a claim of crash-proof transactions.

Add automated fault-injection coverage using a temporary test directory and an injected filesystem/test seam. Prove that failure of the second replacement restores both original files exactly and leaves no temporary/backup files. Keep the real arXiv fetch and frozen snapshots untouched. Prefer the smallest testable module/function boundary; do not add dependencies.

Before fixing, demonstrate that the new pair-rollback test fails against the current sequential-rename implementation. If a small extraction is needed to make the test runnable, preserve the pre-fix behavior in that extraction for RED, then change only the replacement logic for GREEN. Record precisely how RED was obtained.

## Verification and report

Run and record actual exit codes/output for:

1. Focused RED and GREEN commands for the new tests.
2. `npm test -- tests/sample.test.ts tests/export.test.ts` plus the new snapshot test file if separate.
3. `npm test`
4. `npm run typecheck`
5. `npm run build`

Append a `Fix round 1` section to `.superpowers/sdd/2026-11-06-studyhack-workbench/task-5-report.md` containing: findings addressed, exact RED/GREEN evidence, pair-failure injection result, final verification, files changed, self-review, and any limitations. Do not claim completion based only on code inspection.
