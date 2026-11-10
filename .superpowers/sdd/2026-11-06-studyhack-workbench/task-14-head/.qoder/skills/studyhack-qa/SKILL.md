---
name: studyhack-qa
description: Read-only QA acceptance for the StudyHack workbench (D:/AIC智能体互联/code/yanban-studyhack). Use when asked to 验收/QA/跑验证/check whether the build is green before release. Runs npm run verify with real exit codes, Reads each screenshot, cross-checks evidence, and records unexecuted Deno/cloud checks as 未验证. Never publishes.
---

# StudyHack QA Acceptance

## Overview

Produce an evidence-backed acceptance verdict for the current build. This is a
read-only workflow: it verifies and reports, it never deploys, publishes, posts,
or mutates product code. Publication belongs to `studyhack-release` behind
explicit user authorization.

Run from the project root `D:/AIC智能体互联/code/yanban-studyhack/`. Every
relative path below resolves from there.

## The Iron Rule

**HTTP 200 is not a functional pass.** A server returning 200 proves bytes were
delivered, not that the feature works. Acceptance requires the browser main
flow to actually run against the real build output, plus evidence cross-check
and visual screenshot review. Never report "passed" on the strength of a status
code, a clean typecheck, or a successful build alone.

## Workflow

Execute in order. Do not check a step complete without its fresh evidence.

### 1. Read the current version (现读, never hardcode)

Read `functions/config.ts` and take `APP_VERSION` from the source as it exists
now. Also read `DAILY_COMPARE_LIMIT` and `GLM_MODEL` if the report references
them. Do not copy a version string from memory, a prior report, or this file —
re-read the producing line every run.

### 2. Run the one-key verification chain and capture the REAL exit code

Run `npm run verify` (== `node scripts/verify.mjs`). It runs, in order:
`test` (vitest run) → `typecheck` (tsc --noEmit) → `build` → `checkDist`
(`scripts/verify-dist.mjs`) → `run-all` (browser e2e). Each step's exit code is
captured via `spawnSync` `result.status` (a null status counts as 1); any
non-zero rc stops the chain immediately.

Capture the actual process exit code — do not trust a piped/tail rc. The chain
writes `artifacts/<UTCstamp>-verify/manifest.json` with `overallRc`, per-step
`{name, command, rc, durationMs}`, per-step `.log` files, and an `e2e` block
(`overallRc`, `totalPassed`, `totalScenarios`, per-suite PASS counts). Read that
manifest and confirm `overallRc === 0` AND every step `rc === 0` AND the e2e
suite counts are real (a `0/0` or missing summary is not a pass).

If the chain stops on a failing step, that is the verdict — report the failing
step, its rc, and its log. Do not paper over it.

### 3. Inspect the screenshots — Read each one individually

The e2e run writes screenshots to `artifacts/<UTCstamp>-e2e/<suite>/*.png`
(suites: 现读 run-all-summary.json 确认 — currently library, matrix, follow-up, states, accessibility) plus a
`browser-evidence.json` per suite. Existence of a PNG is NOT review. Open each
relevant screenshot with the Read tool and look at it: check for text
truncation, contrast failures, overflow, missing focus rings, blank/unpainted
regions, and layout breakage at both desktop and mobile viewports.

Follow the `rendered-artifact-visual-verification` discipline where a numeric
readout is needed: text layer → pixels → eyes. A whole-page blank can be a
headless paint artifact rather than a product defect — confirm the DOM has
content before recording "blank" as a bug. Record what each screenshot shows
and any defect found; a screenshot you did not open is 未检查, not 通过.

### 4. Cross-check the evidence, not just the exit code

Read the per-suite `browser-evidence.json` and confirm the scenarios that ran
match the suites the manifest reports. Verify exported artifacts (e.g.
`matrix/export-matrix.csv`, `export-papers.csv`, `export-project.md`) parse and
carry real content. Confirm the matrix `未知` discipline held: cells without
contiguous-source evidence must read `未知`, never a fabricated number or
proper name. Confirm sample vs. real results are clearly labeled and that no
test path called a real model.

### 5. Record unexecuted checks as 未验证 (do not imply coverage)

This machine has no Deno installed, and cloud operations (Sites/Functions/
database/Secret/public access/publish) are gated behind separate user
authorization (Task 16). List explicitly, as **未验证**:

- Deno / edge-Function runtime compatibility (no Deno locally).
- Cloud quota-slot occupancy and fail-closed behavior against a real database.
- Real public unauthenticated main-flow (only after authorized publish).
- Secret `GLM_API_KEY` wiring in the deployed Function.

Never convert an unexecuted check into a silent pass. If it did not run, say so.

### 6. Emit the verdict

Report, with evidence paths (not retyped stale numbers):

- Current `APP_VERSION` (现读 value).
- `npm run verify` real exit code + manifest path + per-step rc + e2e counts.
- Screenshot review result (which were Read, defects found or none).
- Evidence cross-check result.
- The explicit 未验证 list from step 5.
- A single verdict line: **PASS** only when the chain is green AND the browser
  main flow ran AND screenshots were reviewed AND evidence cross-checked;
  otherwise **NOT PASS** with the specific gap.

Do not publish, deploy, post, commit, or push. Hand off to `studyhack-release`
only after a PASS, and only behind user authorization.

## Resources

- `scripts/verify.mjs` — one-key chain, real per-step rc + manifest.
- `scripts/verify-dist.mjs` — dist budget/secret/forbidden-token gate.
- `e2e/run-all.mjs` — browser suites, per-suite evidence dirs.
- `docs/VALIDATION.md` — acceptance rubric (实测/推断/未验证三分) and build
  fingerprint table format.