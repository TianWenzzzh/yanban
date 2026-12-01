# Broad-fix re-review (Task #73) — independent READ-ONLY verdict

VERDICT: APPROVED

Counts: Critical=0 Important=0 Minor=0

Scope: 3 fixes (#1 deep restore validation, #2 Markdown plain text, #3 stale-banner
suppression) + 2 pushbacks (#4 non-modal privacy notice, #5 title+abstract basis).
The full verification chain is already green per the brief/ledger (npm run verify rc=0,
e2e 48/48, assertions 5/5, capture 14 faces); this is correctness/minimality/regression
JUDGMENT from static reads of the exact anchors only. Per override, isPaper was checked
against the Paper TYPE and the store load/save path only — not every downstream consumer.
No builds/tests run, no files edited except this report, no model/literature/cloud called.

## Finding #1 — Important: deep restore validation (store.ts / paper.ts / matrix.ts / api.ts)
Severity: None — fix CORRECT, minimal, fail-safe, not over-strict.

isPaper vs the Paper type (paper.ts:3-7 type; :22-36 gate):
- Every Paper field is type-gated: key:string, id:string, title:string, abstract:string,
  authors:string[], year:number|null, doi:string|null, url:string, source:PaperSource,
  status:PaperStatus, exclusionReason:string. Nothing the UI dereferences (authors.map,
  title, url, cell access) can arrive as a wrong type ⇒ not too loose.
- The gate is tighter than the bare type on three fields: id/title must be non-empty
  (:26-27), year must be an integer (:30), url must be http(s) via isHttpUrl (:12-19,:32).
  This is NOT over-strict, because the SAVE path enforces the identical predicates:
  api.ts toPaper (:65-83) rejects empty id (:68), empty title (:69), non-integer year
  (:72), and non-http(s) url (:77-78 via httpUrl :55-62), and gates source/status against
  the same enums (:74-75). mergePapers then assigns a non-empty key. So any paper the
  search path can store WILL pass isPaper — restore cannot reject a legitimately stored
  paper. isPaper even accepts key:'' (looser than what is stored), which is harmless.

Enum consolidation (api.ts:37,40): `const SOURCES = PAPER_SOURCES` and `const STATUSES =
PAPER_STATUSES` are direct reference aliases of the core enums (paper.ts:9-10 =
['crossref','openalex','arxiv','sample'] / ['unread','read','favorite','excluded']).
Identical values AND order by construction (same array reference) ⇒ behavior-preserving.
LIVE_SOURCES (api.ts:39) stays a separate 3-provider list excluding 'sample' — unchanged.

Matrix gate (matrix.ts:12-38): isComparisonColumn gates {key:string,label:string};
isComparisonMatrix gates columns[], rows[] ({id,title,cells:Record<string,{value:string,
evidence:string}>}), and filled/total/unknown numbers. Structural-only by design (comment
:24); cell EVIDENCE contiguity is re-validated separately — at build time by validateCell
(:59-68, norm(source).includes(norm(evidence)) + unsupported() fabrication guard ⇒ else 未知)
and at display time by EvidenceDrawer.highlight (:19-24, indexOf<0 ⇒ no highlight + honest
note). The structural gate prevents type crashes while the 未知 discipline stays enforced
elsewhere ⇒ consistent separation, not a loosening.

Store fail-safe (store.ts:10-40): isMatrixCache requires a non-array object whose every
value isComparisonMatrix (empty {} cache is valid; {k:{}} is not). isProject (:15-29) now
deepens papers.every(isPaper), columns.every(isComparisonColumn), isMatrixCache, and
lastCheckFailedSources.every(in PAPER_SOURCES). loadProjects (:33-39): raw===null⇒[];
JSON.parse throw⇒corrupt_storage; non-array or any !isProject⇒corrupt_storage. It THROWS
rather than returning [] on corrupt data, so a later save cannot silently overwrite — the
spec §6.3 "损坏数据不静默覆盖" contract. saveProjects/clearProjects (export-backup/reset
path) are separate and untouched.

Tests (tests/project.test.ts):
- :33-49 real save→load deep-equal (toEqual([project])) + corrupt '{broken' throws &
  storage byte-preserved + schemaVersion:0 throws & preserved.
- :60-67 malformed paper (authors deleted) ⇒ corrupt_storage AND storage unchanged
  (toBe(payload)) — a real negative control, not a tautology.
- :69-74 matrixCache:{k:{}} ⇒ corrupt_storage AND unchanged.
- :76-85 POSITIVE CONTROL is a genuine round-trip: a fully valid project carrying
  storedPaper() + storedMatrix() + seenKeys + lastCheckFailedSources:['arxiv'] is saved
  (ok:true) then loaded and deep-equal compared (toEqual([project])). It exercises every
  new predicate, proving the gate is not over-strict. Not a tautology.

Recommendation: accept as-is.

## Finding #2 — Minor: Markdown plain-text fields (export.ts + e2e consumers)
Severity: None — fix CORRECT, CSV untouched, e2e consumers correctly updated.

- mdCell (export.ts:20-23): `/^[=+\-@]/.test(value) ? `'${value}` : value` — keeps the
  spreadsheet-formula injection guard (leading apostrophe) and drops CSV quoting.
- csvCell (:11-14) and csvRow (:16-18) are UNCHANGED (guard + `"…"` + doubled inner
  quotes). papersToCsv (:25-34) and matrixToCsv (:36-42) still use csvRow ⇒ CSV exports
  untouched. projectToMarkdown (:44-74) uses mdCell for every heading/field.
- Tests: export.test.ts:57-63 asserts clean `# 筛选课题` / `## 已读论文` and NOT the quoted
  forms; the pre-existing formula-guard test :74-83 still asserts CSV `"'${payload}"` AND
  Markdown `'${payload}` (:82) ⇒ guard preserved in both formats; CSV quoting/escaping
  tests :67-71,:85-89 intact.
- e2e consumers confirmed in CLEAN form (the ledger's staged edits were applied):
  matrix.mjs:908 `includes('# export probe')`, :909 `includes('- 模式：真实课题')`;
  :910-911 abstract/reason substring checks unaffected by quoting. run-all.mjs:166
  `/^# (.*)$/m`, :174 `md.includes(`## ${t}`)`.
- Assertion 3's real invariant (run-all.mjs:171-175 — "every exported paper title must
  appear as a markdown section heading") is PRESERVED: for each papers-CSV data row it
  still requires `## ${t}` (t = 标题 column) in the Markdown. The edit only drops the old
  CSV-quote wrapper to match clean Markdown. It is marginally looser (substring, no
  end-of-line anchor) but the fixtures' titles are plain and distinct, so the invariant
  holds; the H1 capture (:166) and heading-count floor (:167,:170) are intact.

Recommendation: accept as-is.

## Finding #3 — Minor: suppress stale banner on total follow-up failure (App.tsx)
Severity: None — fix CORRECT, minimal, no regression.

Evidence (state machine fully traced):
- `FollowUpState` (App.tsx:72-77): `result: {…}|null`, `failure: SearchErrorCode|null`.
- `followup/submit` (567-575): sets `failure:null, result:null` (loading).
- `followup/success` (578-592): sets `failure:null`, `result:{…failedSources…}`, and top-level
  `failedSources = action.failedSources` (587).
- `followup/failure` (595-598): sets `failure:action.code, result:null` — the ONLY action that
  sets `failure` non-null, and it always nulls `result`.
- `followup/stale` (601-602): returns state unchanged (superseded answer writes nothing).
- Fix at App.tsx:988: `failedSources={fu.failure !== null ? [] : (fu.result?.failedSources ?? state.failedSources)}`.

Verdict on the three questions:
1. `fu.failure !== null` is EXACTLY the settled total-failure state (result:null). No other action
   sets failure non-null; submit/success clear it. Confirmed.
2. Branch preservation: total-failure → `[]` (banner suppressed, failureText alert at :986 is the
   honest message); success → `fu.result.failedSources` (partial-success banner intact, [] when none);
   loading AND M1 reload (failure===null && result===null) → `state.failedSources` (persisted warning
   intact, seeded from project.lastCheckFailedSources). M5 search-invalidation is upstream of this
   prop and untouched by the one-line change.
3. No state wrongly suppressed (only total-failure → [], intended) and none wrongly shown. The
   loading-state shows the last-known persisted list, but that is PRE-EXISTING behavior (the old
   `fu.result?.failedSources ?? state.failedSources` resolved identically when result===null), so no
   new regression.

Recommendation: accept as-is.

## Finding #4 — Minor pushback: privacy notice deliberately NON-MODAL (ComparisonMatrix.tsx)
Severity: None — pushback JUSTIFIED (confirmed by both negative controls).

Evidence:
- ComparisonMatrix.tsx:160-177: `role="alertdialog"`, `aria-labelledby="privacy-title"`,
  `onKeyDown` Escape→preventDefault+onCancelNotice, `<h3 id="privacy-title">`, confirm + cancel
  buttons; `cancelRef` on 取消. NO `aria-modal`, NO focus-trap, NO inert/aria-hidden on the rest.
- Focus management (64-76): on open captures origin + focuses cancelRef (safe default); on close
  returns focus to origin if still connected. Comment 58-60 states this is the deliberate
  ProjectSwitcher delete-dialog pattern "without a native modal".
- The selection checkboxes (82-110) stay interactive while noticeOpen — nothing disables them.
- Contrast: EvidenceDrawer.tsx:50 IS a real modal (`<dialog>` + `showModal()` + `aria-modal="true"`),
  confirming the team uses modal semantics where intended and deliberately did NOT here.
- Negative control F1 (e2e/matrix.mjs:1202-1205): "the privacy notice is non-modal, so the user
  can change selection while it is open. Confirming with only 1 paper selected must NOT fire a
  compare request (2–4 guard)." Adding aria-modal/focus-trap would mark the rest inert and block
  tabbing to selection ⇒ breaks this premise.
- Negative control F4 (e2e/accessibility.mjs:9-10): "the inline privacy alertdialog focuses 取消
  on open, Escape cancels, focus returns to the trigger button" — matches the implemented effect.

Verdict: the non-modal alertdialog remains accessible (labelled, focus moved to a safe default on
open, Escape dismisses, focus restored on close); `aria-modal` defaults to false so a non-modal
alertdialog is valid ARIA. Pushback technically justified.

Recommendation: accept pushback; do not add aria-modal/focus-trap.

## Finding #5 — Minor pushback: title+abstract evidence basis disclosed (matrix.ts / EvidenceDrawer.tsx / spec)
Severity: None — pushback JUSTIFIED; basis disclosed and consistent with the 未知 discipline.

Evidence:
- matrix.ts:82: validateCell source = `${paper.title}\n${paper.abstract}` — the evidence basis is
  title+abstract (not full text), for both sample and live paths.
- 未知 discipline enforced on that basis: validateCell (:59-68) returns 未知 unless the evidence is
  a contiguous substring of norm(source) AND unsupported() finds no fabricated number/name token.
- Disclosure: PRIVACY_NOTICE (ComparisonMatrix.tsx:12) "所选标题、摘要和列将发往文献 Function 与模型
  提供方；排除理由和完整课题不会发送。" Spec line 83 explicitly mandates the page write
  "示例快照""当前依据为标题与摘要". So the basis is disclosed to the user by design.
- Honesty on non-contiguous evidence: EvidenceDrawer.tsx:19-24 highlight() returns null when the
  evidence is not verbatim abstract text (it may be in the title), and :62 renders the honest note
  "这条依据不在这篇摘要的连续原文中，所以没有高亮。" rather than faking a near-match highlight.

Verdict: title+abstract is the deliberate, disclosed evidence contract, and the 未知 discipline
(Global Constraint: 无连续原文证据⇒未知) is enforced at validation and honestly surfaced at display.
Not a defect. Pushback justified.

Recommendation: accept pushback; no code change.

## Known limitations (scope discipline)
- Did not re-run any gate; correctness judgment is from static reads of the exact anchors plus the
  already-green chain recorded in the brief/ledger (progress.md:542-557). The Minor #2 e2e-consumer
  edits that the ledger left STAGED (:557) are confirmed APPLIED in the live files (matrix.mjs:908-909,
  run-all.mjs:166,174).
- Per override, isPaper was verified against the Paper type and the store load/save path (toPaper),
  not every downstream consumer. Cached-cell evidence re-validation (F6) was confirmed via
  validateCell + EvidenceDrawer.highlight, not by tracing every matrix render site.

## 2026-11-24 后续更正（不抹除上述历史评审）

Finding #5 当时把 title+abstract 当作已披露契约。后续按 `.qoder/rules/product.md` 与填格率预注册 P1 复核，确认证据只能来自摘要连续原文；现役矩阵、导出、prompt 与归因已统一为 abstract-only，validator 升为 v3。历史评审保留原判定，但不再作为当前证据契约的权威依据。负控与还原：`artifacts/20261123T235503Z-v5-b6/negative-control.json`。
