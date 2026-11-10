# Task 15 Independent Review — 完整浏览器回归强化 + 冻结截图集

Reviewer: independent task-scoped gate (spec compliance + code quality). Read-only.
Scope of change viewed: `task-15-review-package.md` (pure `git diff --no-index`: MODIFIED `e2e/run-all.mjs` + CREATED `e2e/capture.mjs`). No git/cloud/Deno run; full e2e not re-run (controller already verified clean rc=0 / plant rc=1 / restore rc=0, 48/48, BASE drift 77 OK + run-all.mjs FAILED, PLANT residue grep=0).

Named-risk checks performed OUTSIDE the diff (one focused read each, all resolved):
- (a) A1/A5 baselines vs suite source: read `e2e/library.mjs:288-327`, `e2e/follow-up.mjs:285-324` & `:800-815`, `e2e/states.mjs:375-392`, `e2e/matrix.mjs:1050-1067`.
- (b) A3 parser vs real producer: read `functions/core/export.ts:1-69`.
- (c) schema normalization: read live `artifacts/20261107T110056Z-e2e/{library,matrix}/browser-evidence.json` scenario0 via a one-shot node probe.
- Negative-control: read `artifacts/20261107T110056Z-e2e/negative-control.log`.

---

### Spec Compliance (VERDICT A)

✅ **Spec compliant.** All six controller attention-lens worries pass against the diff:

1. **WIRING (not print-only) — PASS.** `e2e/run-all.mjs` decision expression (review-package diff lines 265-268; report cites live :276-279):
   `suiteFail = suites.some(s=>s.status==='FAIL')`, `assertionFail = assertions.some(a=>a.status==='FAIL')`, `captureFail = captureResult.status==='FAIL'`, `overallRc = (suiteFail || assertionFail || captureFail) ? 1 : 0`; and `process.exitCode = overallRc` (diff line 283; report cites :295). All five assertions feed `assertionFail`; capture failure feeds `captureFail`. No assertion is collected/printed-only. The "two deaths of wiring" failure mode is avoided.

2. **NEGATIVE-CONTROL load-bearing — PASS.** `negative-control.log` records CLEAN rc=0 (5/5 PASS) → PLANT rc=1 (0/5 PASS) → RESTORE rc=0 (5/5 PASS). Each plant is a non-empty operation (old≠new): A1 follow-up diff searchCalls 3→4; A2 matrix sample compareCalls 0→1; A3 export-project.md bytes 623→0; A4 library golden consoleMessages 0→1; A5 states search429 searchCalls 2→3. Each FAIL carries its own distinct violation string attributable to its own plant (no cross-talk). Plant lands in run-all's OWN in-memory assertion inputs (`aggregated` + `exportInputs`), the state the test process actually reads — not a tree-outside copy. Suites stay PASS in the plant run (plant only mutates orchestrator inputs), correctly isolating the orchestrator assertions. Controller independently re-verified rc transitions + residue grep=0.

3. **R15-7 capture-by-interaction — PASS.** `e2e/capture.mjs` navigates `page.goto(`${harness.baseUrl}/`)` (diff line 516 ≈ file :225) — root only, no `?page=` deep-link anywhere. All seven faces are driven by interaction: `getByRole` clicks (`firstCellButton.click()` → `evidence/open` dialog; `检查新文献` button), `scrollIntoViewIfNeeded`, localStorage sample seed, and local search fixtures (3-paper then 4th-fresh; 1st-ok then HTTP-429). Mirrors the five read-only suites' verified interaction model. No deep-link assumption.

4. **Schema normalization — PASS.** `searchCount`/`compareCount` (diff lines 42-43): `Array.isArray(x) ? x.length : (typeof x==='number' ? x : 0)`. Live evidence confirms library `searchCalls` = URL-string array (len 1), `compareCalls` = undefined→0; matrix `searchCalls`/`compareCalls` = numbers (0). Array is never summed numerically; `.length` is never read off a number. A1 library baseline search=1 resolves via `.length`; A2 matrix sample compare=0 resolves via identity.

5. **Whitelist discipline — PASS.** The diff contains exactly two sections: MODIFIED `e2e/run-all.mjs`, CREATED `e2e/capture.mjs`. No hunk touches any suite, `harness.mjs`, `src/**`, `functions/**`, `docs/VALIDATION.md`, or `.研伴.qoder.site`. `capture.mjs` IMPORTS `functions/core/{project,matrix,paper}.ts` and READS `src/demo/*.json` (read-only consumption explicitly sanctioned by R15-2 for building the frozen sample seed) — it does not modify them. `docs/VALIDATION.md` / `.研伴.qoder.site` correctly left to the controller (R15-1 branch②).

6. **A3 real parse (not existence) — PASS.** `parseCsv` (diff lines 57-77) is a genuine CSV state machine: tracks `inQuotes`, un-doubles `""`→`"`, keeps commas/newlines inside quotes, ignores CR, flushes the last field/row. Matches the real producer `functions/core/export.ts`: `csvCell` wraps every field in `"` and doubles inner quotes; `matrixToCsv` header[0]=`'论文'` (:32); `papersToCsv` header=`['ID','标题',...,'摘要']` (:21) so header[0]=`'ID'`, 标题 at index 1, 摘要 present; `projectToMarkdown` H1=`# ${csvCell(title)}` → `# "title"` (:41) matched by `/^# "(.*)"$/m`, sections `## ${csvCell(title)}` → `## "title"` (:50) matched by the cross-parse `md.includes(`## "${t}"`)`. Asserts row/col counts, ragged-column rejection, ≥2 rows, non-empty H1, ≥1 paper heading, and per-paper title cross-consistency. Far beyond "仅存在".

Global constraints honored: no real model (capture COMPARE_ROUTE defensively fulfils an empty matrix, diff 511-514; same-origin guard aborts off-preview requests, 497-502; `blocked.length===0` asserted per face, 522); sample faces seeded from the frozen demo with `source:'sample'`/`mode:'sample'`; no git/cloud/Deno; no second service/browser (capture runs inside the SAME `withHarness` callback, diff 246; every temp context closed in `finally`, 527-529).

⚠️ **Cannot verify from diff (controller should confirm — most already done):**
- The actual plant code is NOT in the diff (it was a temporary insertion at the marker comment, diff line 253, removed after the planted run). Load-bearing-ness is evidenced by `negative-control.log` + the controller's independent rc=1/rc=0 re-verification, not by inspectable plant source. This is expected for a temporary plant; no action needed.
- Visual pass/fail of the 14 PNGs is the controller's (R15-1/R15-5); `capture.mjs` correctly makes NO visual verdict, only produces PNGs + a DOM overflow probe. Controller must Read each frozen PNG.
- 390px horizontal overflow is proven only by DOM `scrollWidth/clientWidth/innerWidth` probe (manifest), NOT PNG right-edge pixels (headless Edge ~500px instrument floor). Disclosed honestly; controller's R15-5 call.
- Report §0 line 12 lists `.研伴.qoder.site` among "78 BASE files unchanged"; controller already verified that file does not exist / is not in the manifest. This is a report-accuracy slip, NOT a code defect — the load-bearing whitelist claim (only run-all.mjs modified + capture.mjs created) holds per the diff.

### Strengths

- **Vacuous-pass guards.** A1/A5 push a violation when a baseline scenario is missing (`reload scenario missing` / `failure scenario missing`, diff 115/201); A2 pushes `no sample scenarios found to verify` when the sample set is empty (diff 129). This defeats the "empty set silently passes" trap — the assertions cannot go green by matching nothing.
- **Baselines traceable to read-only suite source, not copied run numbers.** A1 search=1/3/1 matches `library.mjs:296/303` (golden search===1), `follow-up.mjs:291` (diff search===3) + `:316/317` (reload no-replay, compare===0), `:809` (M1 reload no-replay). A5 search=2/compare=0 and search=1/compare=1 match `states.mjs:384/386` (429 exactly-one-request, no auto-retry) and `matrix.mjs:1059` (failed-compare compare===1, no retry). Verified by focused reads.
- **Capture failure is genuinely wired.** `assert(existsSync(file))` and `assert(blocked.length===0)` throw inside `captureFace`; the throw propagates out of `capture()` into run-all's try/catch (diff 245-251) → `captureResult.status='FAIL'` → `captureFail` → rc=1. A blank/missing screenshot or an off-origin leak cannot pass silently.
- **Honest known-limitations.** Report §7 discloses the evidence/mobile-drawer face byte-overlap (same `证据原文` dialog, no separate mobile nav drawer in this build), the 390px pixel floor, and the aggregate-only nature of A1/A5 (before/after split asserted inside the suites). No overclaiming.

### Issues

#### Critical (Must Fix)
None.

#### Important (Should Fix)
None.

#### Minor (Nice to Have)

- **`e2e/run-all.mjs` A3 cross-parse — embedded-double-quote titles (diff line 167).** `md.includes(`## "${t}"`)` compares the markdown heading against `t = papersRows[r][1]`, which `parseCsv` has already UN-doubled (`""`→`"`). But `projectToMarkdown` emits the heading via `csvCell`, which DOUBLES inner quotes. For a paper title containing a literal `"`, the md heading holds `""` while `t` holds `"`, so the substring check would FALSE-FAIL. Why it matters: only a conservative false-FAIL (never a false-PASS), and current demo/fixture titles contain no quotes, so it passes today; it is latent fragility if a real export ever contains a quoted title. How to fix (optional): compare against the re-quoted form, e.g. `md.includes(`## "${t.replaceAll('"','""')}"`)`, or parse the md headings and un-double before comparing. Not blocking.

### Assessment (VERDICT B)

**Task quality:** Approved

**Reasoning:** All five orchestrator assertions are demonstrably wired into `overallRc` (not print-only) and proven load-bearing by a non-empty-operation negative control whose plant lands in the state the test process actually reads; capture is interaction-driven on `/` with no deep-links, schema normalization is correct against live evidence, A3 is a real CSV/markdown parse matching the actual producer, and the diff touches only the two whitelisted files. The single Minor (quote-edge cross-parse) fails safe and does not affect current data.