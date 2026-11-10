# Scoped re-review brief — broad-review fix round (Task #73)

You are an independent READ-ONLY code reviewer. Do NOT edit any file, do NOT run
builds/tests that mutate state, do NOT call any real model or real literature
source, do NOT perform any cloud operation. Read source and report findings only.
Project root: `D:/AIC智能体互联/code/yanban-studyhack/` (NOT a git repo — read
files directly; there is no diff to apply).

## Context

A broad whole-project review returned 1 Important + 4 Minor findings. The
controller adjudicated each against the actual code, tests, and spec, then fixed
three (#1, #2, #3) via TDD and pushed back on two (#4, #5) as deliberate design.
Your job: independently verify the three fixes are CORRECT, MINIMAL, and do not
regress existing behavior, and verify the two pushbacks are technically justified.
The full adjudication with Rulings is recorded at the tail of
`.superpowers/sdd/2026-11-06-studyhack-workbench/progress.md` (read the last entry).

## Binding authorities (read these)

- Spec: `docs/superpowers/specs/2026-11-06-studyhack-workbench-design.md`
  — especially §6.3 (line ~172: "解析时验证结构；损坏数据不静默覆盖，提供导出原始备份或重置"),
  line ~83 ("当前依据为标题与摘要"), §7.2 (evidence must be contiguous substring).
- Global Constraints (plan lines 15–27): 无证据/非连续原文/伪造数字专名的矩阵格必须为 `未知`;
  示例与真实结果必须明确标识; 测试不得调用真实模型; 论文状态与完整课题仅存浏览器,
  数据库只存每日配额槽; Function 不装 npm 依赖/不接受任意上游 URL/不返回 Secret 或原始上游错误.

## The three fixes to verify

### Important #1 — deep restore validation (store.ts)
Files: `functions/core/paper.ts` (new `PAPER_SOURCES`, `PAPER_STATUSES`, `isPaper`),
`functions/core/matrix.ts` (new `isComparisonColumn`, `isComparisonMatrix`),
`src/lib/api.ts` (SOURCES/STATUSES now alias the core enums),
`src/lib/store.ts` (`isProject` deepened: papers.every(isPaper), columns.every(isComparisonColumn),
isMatrixCache every value isComparisonMatrix, lastCheckFailedSources.every(in PAPER_SOURCES)).
Tests: `tests/project.test.ts` (3 new: malformed paper → corrupt_storage + storage unchanged;
matrixCache:{k:{}} → corrupt_storage + unchanged; valid round-trip positive control).
Verify questions:
1. Is `isPaper` neither too strict (rejects a legitimately stored Paper) nor too loose
   (accepts a shape that later crashes the UI)? Cross-check against the `Paper` type and
   every place a restored paper is consumed (App.tsx, components, export, diff).
2. Does `isComparisonMatrix` correctly gate the cached matrix shape? Note cell EVIDENCE is
   re-validated separately on display (F6) — is the structural-only gate consistent with that?
3. Is the enum consolidation in api.ts behavior-preserving (SOURCES/STATUSES identical values/order)?
4. Does loadProjects still fail safe (throw corrupt_storage, halt writes, preserve the
   export-backup/reset path) rather than silently overwriting? Read the surrounding store.ts logic.
5. Is the positive-control test a real round-trip (save → load → deep-equal), not a tautology?

### Minor #2 — Markdown plain-text fields (export.ts)
File: `functions/core/export.ts` (new `mdCell` = formula guard without CSV quoting;
`projectToMarkdown` now uses mdCell, papersToCsv/matrixToCsv still use csvCell).
Test: `tests/export.test.ts` ("renders Markdown headings and fields as plain text, not CSV-quoted cells";
the pre-existing formula-guard test at ~line 74 must still pass).
Verify questions:
1. Does mdCell preserve the spreadsheet-formula injection guard (`/^[=+\-@]/` → leading apostrophe)?
2. Are csvCell/csvRow untouched for the CSV exports (no regression to CSV quoting/escaping)?
3. Is the Markdown output now correct plain text for headings and fields?

### Minor #3 — suppress stale banner on total follow-up failure (App.tsx)
File: `src/App.tsx` (~line 988: `failedSources={fu.failure !== null ? [] : (fu.result?.failedSources ?? state.failedSources)}`).
Test: `e2e/follow-up.mjs` scenario 9 (I1, seed lastCheckFailedSources:['crossref'], asserts no
`部分来源未返回` in the follow region on total failure).
Verify questions:
1. Read the followup reducer (followup/submit, followup/success, followup/failure, followup/stale)
   and confirm `fu.failure !== null` is EXACTLY the settled total-failure state (result:null).
2. Confirm the fix preserves: partial-success banner (fu.result.failedSources), the M1 reload
   persisted-warning (fu.failure===null && fu.result===null → state.failedSources), and M5.
3. Is there any state where the banner is now wrongly suppressed or wrongly shown?

## The two pushbacks to verify (no code changed)

### Minor #4 — privacy notice deliberately NON-MODAL
Read `src/components/ComparisonMatrix.tsx` (~160-177: role="alertdialog", aria-labelledby,
Escape→onCancelNotice, cancelRef autofocus, NO aria-modal/focus-trap). Read the negative controls
`e2e/matrix.mjs` (~line 1203, F1: "the privacy notice is non-modal, so the user can change selection
while it is open") and `e2e/accessibility.mjs` (~line 9, F4). Is the pushback justified — would adding
aria-modal/focus-trap break F1? Is the non-modal alertdialog still accessible (focus, Escape, labelled)?

### Minor #5 — title+abstract evidence basis deliberate and disclosed
Read `functions/core/matrix.ts` (source = `${paper.title}\n${paper.abstract}`),
`src/components/ComparisonMatrix.tsx` PRIVACY_NOTICE (~line 12), `src/components/EvidenceDrawer.tsx`
(~line 62 honest note when evidence not contiguous), spec line ~83. Is the pushback justified —
is the title+abstract basis disclosed to the user and consistent with the 未知 discipline?

## Report contract

Write your full report to `.superpowers/sdd/2026-11-06-studyhack-workbench/broad-fix-rereview.md`.
Return ONLY: a one-line verdict (APPROVED / APPROVED WITH MINORS / CHANGES NEEDED), the count of
Critical/Important/Minor findings, and any blocking issue in ≤3 sentences. In the report file, give
each finding a severity, the file:line evidence, and a concrete recommendation. Be skeptical and
specific; do not rubber-stamp. If a fix is correct, say so plainly with the evidence you checked.