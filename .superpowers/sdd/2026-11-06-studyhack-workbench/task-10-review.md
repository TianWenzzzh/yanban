# Task 10 review — 课题复访、追新和本地多课题

Reviewer scope: task-10-review-package.diff (1242 lines, 5 files) read in full in one pass; targeted out-of-diff checks only for named cross-cutting risks (listed below). Controller-verified gates (build/e2e/unit/typecheck/regression/fingerprints/screenshots, progress.md:89–97) were not re-run. R10-1 respected: the obsolete library scenario is not reported as a defect.

Line citations: `diff:N` = line N of task-10-review-package.diff; `file:N` = line N of the live/snapshot source file (used only for the named-risk checks).

## Named-risk checks performed (out of diff, one focused check each)

1. **applyCheck contract / full-failure atomicity** → read `functions/core/diff.ts` (31 lines). `applyCheck` unconditionally stamps `lastCheckedAt: checkedAt` (diff.ts:25) and merges seenKeys from `found` only (diff.ts:23); fresh excludes previously-seen and excluded papers (diff.ts:15–17). Reducer error path never calls it (diff:821–825) — atomicity holds for `kind:'error'`. See Important #1 for the 200-shaped hole.
2. **Search client/server full-failure shape** → read `src/lib/api.ts` (parseSearchResult accepts `papers:[]` + any valid failedSources as `kind:'ok'`, api.ts:88–95), `functions/providers/search.ts:64–78` (allSettled returns `{papers:[], failedSources:[all 3]}` when every provider fails inside its own 8 s timer), `functions/handler.ts:186–193` (that result is returned as HTTP 200). This is the reachable full-failure shape that bypasses the atomicity guard.
3. **Store pass-through contract** → read `src/lib/store.ts` (41 lines). `saveProjects` is a bare `JSON.stringify(projects)` (store.ts:31–38): no normalization, no rewrite of closed entries; `loadProjects` shape-checks every entry (store.ts:23–30), so the F6 concern is specifically that matrixCache *cells* pass the shape check unvalidated — exactly what the diff's revalidation addresses.
4. **F6 idempotence on legal caches** → read `functions/core/matrix.ts` (61 lines). `validateCell` (matrix.ts:31–41) is deterministic and idempotent on already-validated cells (trim is a no-op on trimmed values; substring/token checks re-pass against the same title+abstract). `validateMatrixPayload` (matrix.ts:43–61) rebuilds rows from the *current* papers and recomputes filled/total/unknown, so tampered counts and extra cached rows are also neutralized. The diff's mapping `{answer: cell.value, evidence: cell.evidence}` (diff:776) is the correct inverse shape.
5. **Rulings 1–8 provenance** → the brief file (task-10-brief.md, 51 lines) contains global constraints + Steps 1–4 but **not** the text of controller rulings 1–8; grep of the SDD directory finds them referenced (report:4, e2e header diff:15) but never persisted. progress.md:81 (F6→Task 10) and progress.md:99 (R10-1) were read as the available ledger rulings.

## Spec Compliance (✅/❌ + ⚠️ list)

**Verdict: ✅ compliant with the written brief, with one behavioral gap flagged as Important #1 and the ⚠️ items below.**

- ✅ Step 1 failing tests first: RED 0/8 controller-verified genuine (progress.md:93); scenarios 1–3 implement the exact brief shape — 3 papers → same 3 + 4th → only 4th fresh → third identical check reports none (diff:248–331), full failure keeps lastCheckedAt/seenKeys (diff:365–400).
- ✅ Step 2 manual-only contract: hint 「不会自动推送，点击时检查。」 verbatim (diff:1071); button disabled for sample/query-less projects and while loading (diff:982, 1074, reducer guard diff:798); success routes through `applyCheck` updating all seen keys (diff:810, verified against diff.ts:23); 12-row cap + 「另有 N 篇」 (diff:1038, 1065–1066, 1097; scenario 5 diff:432–459); partial failure names sources + 「结果可能不完整」 (diff:1080–1084; scenario 4 diff:404–428).
- ✅ Step 3 local switching: create/switch/delete reducer actions (diff:830–874); delete via native modal dialog with default focus on 取消 (diff:1144–1145, asserted diff:505) and focus restore on close (diff:1146–1150); switch/create/delete and reload issue zero search/compare (scenarios 1, 6: diff:261, 475–476, 488–489, 498, 520–521, 314–315).
- ✅ Step 4 verification: `npm run build && node e2e/follow-up.mjs` 8/8 RC=0, independently re-run by controller (progress.md:94).
- ✅ F6 ledger ruling (progress.md:81): display-time `revalidateCachedMatrix` (diff:771–781, wired diff:966–970); tampered-cache negative control renders fabricated name/number as 未知 while a legal cell survives (scenario 8, diff:601–650); idempotence confirmed by reading validateCell/validateMatrixPayload (check #4 above).
- ✅ Whitelist: exactly the 5 permitted files; globals.css append-only (controller-proven, progress.md:91–92; diff:1204–1242 only adds two labeled sections + one media query).
- ✅ Browser-only persistence: full project list in localStorage via existing store (diff:953); no new network surface beyond the existing same-origin `searchPapers` (diff:924); tests contact no real model/source — same-origin route mocks plus hard `blocked=[]` and request-failure budgets (diff:110, 119–124, 155–182).
- ✅ Budgets & visual acceptance: JS gzip 70.63 KiB / total 73.20 KiB controller-recomputed (progress.md:96); 7 screenshots controller-viewed (progress.md:97).
- ✅ R10-1 boundary: e2e/library.mjs untouched; the Task-8 「只打开第一个」 warning removal (diff:902–904) is the spec-mandated replacement, not a regression.

**⚠️ Unverifiable from the diff alone:**
1. Controller rulings 1–8 are claimed to bind this task (review dispatch; report:4) but their text is absent from task-10-brief.md and nowhere persisted in the SDD directory (check #5). Compliance above is judged against the brief's Steps 1–4, global constraints, and the two ledger rulings that do exist (F6, R10-1). If any of rulings 1–8 imposed additional requirements, this review cannot confirm them.
2. The 200-with-all-sources-failed semantics (Important #1) may have been defined by one of the missing rulings; the controller should adjudicate against the ruling text it holds.

## Strengths

- **Abort/stale design is real, not asserted.** The follow-up effect owns a dedicated AbortController with a `cancelled` latch (diff:917–939); the reducer additionally id-guards success/failure (diff:809, 822). Scenario 7 verifies the *actual* `net::ERR_ABORTED` count (exactly 1, diff:591 via finish budget diff:169–174), that the stale answer never renders (diff:584–586), and that the cancelled check wrote nothing to its now-closed project (diff:589–590). This is behavior-level verification, not mock introspection.
- **F6 revalidation is stronger than a per-cell patch.** Rebuilding rows from current `viewPapers` through `validateMatrixPayload` (diff:771–781) discards tampered extra rows, repairs tampered filled/total/unknown counts, and maps missing cells to 未知 — with the negative control keeping one legal cell as a positive对照 (diff:637–640). Idempotence on legal caches is structural (check #4), not merely claimed.
- **Persistence gate is reference-exact.** The save effect fires only when the open project or the closed-list reference actually changes (diff:944–955), closed entries pass through untouched, and the corrupt-storage write-halt is preserved (diff:951). Scenario 6 asserts unopened seeds survive delete (diff:524).
- **Test honesty and hygiene.** Console/pageerror/blocked/abort budgets enforced per scenario (diff:155–182); the alert-leak negative control asserts neither the stable code nor raw body appears (diff:383–384); the seed init script only fires on a null store so reload tests exercise real persistence (diff:94–100), a fixture flaw the report openly discloses (report:18).
- **Dialog focus management follows the established drawer pattern**: cancel-focused showModal, origin capture, `isConnected`-guarded restore, native ESC→close handling (diff:1138–1153), with the default-focus assertion in the e2e (diff:505).
- Component boundaries are clean: FollowUp and ProjectSwitcher are pure presentational components (props in, callbacks out); all state transitions live in the reducer, consistent with the existing App architecture.

## Issues

#### Critical

None.

#### Important

**I1. A realistic complete upstream failure (HTTP 200, zero papers, all sources failed) moves `lastCheckedAt` and reports 「检查完成：没有新文献。」 — bypassing the brief's full-failure atomicity requirement.**
- Evidence chain: `functions/providers/search.ts:67–74` returns `{papers:[], failedSources:['crossref','openalex','arxiv']}` when each provider fails within its own 8 s timer (e.g. outbound network outage) — before the shared 12 s deadline; `functions/handler.ts:187` serves that as HTTP 200; `src/lib/api.ts:88–95` parses empty-papers + valid failedSources as `kind:'ok'`; the effect dispatches `followup/success` unconditionally on `ok` (diff:928–931); the reducer applies `applyCheck` (diff:810), which stamps `lastCheckedAt` unconditionally (`functions/core/diff.ts:25`); the receipt then reads 「检查完成：没有新文献。」 (diff:987–989) because `fresh.length === 0`, with only the generic partial-failure line below it (diff:1080–1084).
- Why it matters: brief Step 1 binds 「模拟完全失败时 lastCheckedAt 和已见集合不变」. The e2e simulates complete failure only as HTTP 500 (diff:373), so the guard is proven for the error envelope but not for the server's actual degenerate all-failed shape. In that shape the user is told the check completed and found nothing new when *no source was successfully consulted* — a false absence claim at the core of the follow-up promise, plus a moved stamp. seenKeys do remain unchanged (found=[]), so diff semantics are not corrupted; the damage is the stamp + misleading receipt.
- Caveat for adjudication: `functions/*` was read-only for Task 10 and the 200+failedSources envelope is the pre-existing server contract; if a (non-persisted) controller ruling defines that envelope as success-by-contract, this may be re-adjudicated or assigned to a Function task. As written, the brief's atomicity clause is not honored for the most reachable complete-failure path.
- How to fix (within App.tsx whitelist): in the follow-up effect or `followup/success`, treat `papers.length === 0 && failedSources` covering all live sources (crossref/openalex/arxiv) as a failure — dispatch `followup/failure` (e.g. `upstream_timeout`/`internal_error`) so the stamp stays and the 「保持不变」 receipt shows; add an e2e leg mocking exactly that 200 shape. A cheaper partial mitigation (still recommended regardless): when `fresh.length === 0 && failedSources.length > 0`, word the receipt as 「返回的来源中没有新文献」 rather than an unqualified absence claim.

#### Minor

**M1. Partial-failure warning is lost after reload even though it is persisted.** `failedSources` prop comes only from the ephemeral `fu.result` (diff:1021), while `state.failedSources` is restored from `project.lastCheckFailedSources` (diff:900) and never fed to FollowUp. A user reloading after a partial check sees no 「结果可能不完整」 despite the store recording it (scenario 4 asserts persistence, diff:420, but no reload leg). Fix: fall back to `state.failedSources` when `fu.result === null`, or document the warning as session-only.

**M2. `followup/stale` is a no-op action on an effectively unreachable branch.** The reducer case returns `state` unchanged (diff:827–828) and the effect's `cancelled` latch (diff:925, 933–935) already suppresses every dispatch after abort — `searchPapers` only returns `stale` when the caller signal aborted (api.ts:121,137,143,152,164,167), which implies cleanup already ran. Harmless defensive redundancy, but it is dead surface; either drop the dispatch/action or comment why the belt-and-suspenders is kept.

**M3. `lastCheckedAt` renders as a raw ISO string** (diff:1078, 「上次检查：2026-11-07T04:…」). Polish only; the brief mandates no format.

**M4. Coverage could be broader (permitted R10-1 observation).** The new suite covers the replacement semantics well — switcher reachable with both seeds (diff:474–524), closed project untouched after a cancelled check (diff:589–590) — but no scenario performs an active-project 检索 with two projects stored and asserts the closed entry stays byte-unchanged, which is the specific invariant R10-1 (progress.md:99) asks the Task 11 replacement to preserve. Scenario 7 also never switches *back* to p-slow to confirm the stale answer cannot render there. Neither blocks Task 10 (Task 11 owns the replacement); fold both legs into Task 11.

**M5. Follow-up state survives a concurrent new search only by accident of ordering.** `search/submit` does not clear `followUp`; if a follow-up is in flight while the user submits a different query, the old-query answer merges into the new-query project and its fresh list lingers under the new query (reducer diff:796–819 has no query-change reset). The library is cumulative so no data is lost, and the id guard still prevents superseded *follow-up* answers, but resetting or annotating follow-up state on query change would be cleaner. Edge polish, not a brief requirement.

## Assessment

**Task quality:** Needs fixes

**Reasoning:** The implementation is well-structured and its tests verify real behavior (abort counts, localStorage, rendered text), with F6 idempotence and closed-project pass-through confirmed against the actual core contracts; however, the brief's full-failure atomicity guarantee is bypassed by the server's reachable 200-with-all-sources-failed shape, which stamps `lastCheckedAt` and claims 「没有新文献」 without any source having responded — one Important fix (or explicit controller adjudication against the non-persisted rulings) is needed before this task can be trusted.