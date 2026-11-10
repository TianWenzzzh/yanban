---
name: studyhack-release
description: Gated release workflow for the StudyHack workbench (D:/AIC智能体互联/code/yanban-studyhack). Use when asked to 发布/上线/部署/release/publish the validated build to Qoder Sites. Runs QA green, compares the dist manifest, then STOPS to request explicit cloud/publish authorization before any cloud action. QCA/PAT, Secret, and database migration each need independent confirmation. Never auto-publishes or posts.
---

# StudyHack Release

## Overview

Take a validated local build to a published Qoder Site **only behind explicit,
step-by-step user authorization**. This workflow is a sequence of gates, not an
auto-deploy. Every cloud side effect (creating Sites/Functions/database, setting
Secrets, changing public access, publishing) requires the user's confirmation
at that step. The legacy repo `D:/AIC智能体互联/code/yanban/` is read-only.

Run from the project root `D:/AIC智能体互联/code/yanban-studyhack/`.

## The Fixed Order

Execute these six stages in exactly this sequence. Do not reorder, do not skip
the authorization gate, and do not perform a later stage before the earlier one
is green.

### 1. QA all green

Invoke the `studyhack-qa` skill (or run its workflow) and require a **PASS**:
`npm run verify` real exit code 0, every step rc 0, real e2e suite counts,
screenshots Read individually, evidence cross-checked. If QA is not PASS, stop
here — do not proceed to release. Carry the 未验证 list forward.

### 2. Compare the dist manifest

Run `node scripts/verify-dist.mjs` (or read the `checkDist` step manifest from
the QA run) and compare the built `dist` fingerprints against the expected
manifest: per-file SHA-256, byte size, and gzip size. Confirm the entry-JS gzip
budget (≤ 200 KiB) and total first-screen transfer (≤ 350 KiB), no forbidden
tokens (mermaid/elk/katex), and no Secret (`GLM_API_KEY`) leaked into any asset.
A mismatch means the artifact under release is not the artifact that was
validated — stop and rebuild/re-QA. Record the manifest path and fingerprints
as evidence; do not retype stale numbers.

### 3. Request cloud-operation / publish authorization — STOP AND ASK

**This is a hard gate. Do not perform any cloud action before the user answers.**
Present what is about to happen and ask for explicit confirmation, separately
for each class of side effect:

- Creating/using the Qoder Site, Functions, database, Storage.
- Setting the `GLM_API_KEY` Secret.
- Applying the database migration (quota-slot schema).
- Changing public access and publishing to a public URL.

Also confirm independently, each on its own:

- **QCA / QODER_PAT**: the project constraint is these stay OFF. Do not enable
  them; if a release path seems to require them, stop and ask rather than
  flipping a flag.
- **Secret**: confirm the user authorizes setting `GLM_API_KEY` in the cloud
  Function. Never print, copy, or echo the Secret value into context, logs, or
  the conversation.
- **Database migration**: confirm the user authorizes applying the migration to
  the real database. The database stores ONLY the daily quota slot — never paper
  state or full topics (those live in the browser).

Wait for the user's answer at each gate. No answer = no action. Do not infer
authorization from a prior approval of a different step.

### 4. Use sites-hosting

Only after authorization, invoke the `sites:sites-hosting` skill to deploy the
validated static `dist` plus the single Deno edge Function. Follow that skill's
prepare/publish flow; let it generate the `.qoder.site` descriptor — never
handwrite it. Qoder Sites accepts static output plus one Deno edge Function (no
Node/SSR/Python/long-running process). If Deno compatibility was 未验证 in QA,
carry that forward as a known limitation rather than claiming it works.

### 5. Unauthenticated browser main-flow acceptance

After publish, run the real public main flow in a browser **without login**:
sample load → literature library → comparison matrix → evidence → export →
follow-up. Confirm the public URL serves the validated artifact (compare entry
asset fingerprint), the daily quota slot behaves (fail-closed on occupancy
failure), and HTTP 200 alone is not treated as a pass — the flow must actually
work. Run `scripts/public-smoke.mjs` against the authorized public URL only at
this stage (it refuses to run without a URL argument and never targets public
before authorization). Capture screenshots and Read each one.

### 6. Save version and screenshots

Record the released `APP_VERSION` (现读 from `functions/config.ts`), the dist
manifest fingerprints, the public URL, and the acceptance screenshots into the
release evidence (e.g. `docs/VALIDATION.md` build fingerprint table and the
artifacts evidence dir). Reference evidence file paths; do not retype numbers
that will go stale.

## Known Limitations

Any stage that could not be verified MUST be written into a **已知限制** list,
not silently dropped. At minimum, carry forward whatever QA marked 未验证:
Deno/edge-Function runtime compatibility (no Deno locally), real cloud quota
fail-closed behavior, Secret wiring in the deployed Function, and any gate the
user did not authorize. State each limitation plainly in the release record.

## Never

- Never auto-publish, auto-deploy, post to a forum, or push to a remote.
- Never enable QCA/QODER_PAT or install Deno.
- Never print/copy a Secret, token, cookie, or credential into context.
- Never copy the legacy repo's database, logs, internal notes, or credentials.
- Never proceed past stage 3 without the user's explicit answer.

## Resources

- `studyhack-qa` skill — stage 1 acceptance gate.
- `scripts/verify-dist.mjs` — stage 2 dist fingerprint/budget/secret gate.
- `scripts/public-smoke.mjs` — stage 5 public smoke (URL-required, never public
  before authorization).
- `sites:sites-hosting` skill — stage 4 deploy/publish flow.
- `docs/VALIDATION.md` — acceptance rubric and build fingerprint table.