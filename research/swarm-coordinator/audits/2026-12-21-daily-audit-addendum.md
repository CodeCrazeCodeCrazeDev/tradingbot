# Daily cross-system audit addendum — 2026-12-21 (Africa/Nairobi)

## Scope and evidence boundary

Read-only GitHub and AppDeploy inspection through connected APIs. No checkout, shell, test execution, static analyzer, secret read, broker operation, deployment, merge, credential mutation, or external spend was performed. Historical reports are labeled historical and are not current execution evidence.

## Repository baseline

- AlphaAlgo `CodeCrazeCodeCrazeDev/tradingbot`: public; default branch `master`; exact master SHA `ba04c279e145ffa22b3f1661c2bda7a3550a8413`; pushed_at 2026-12-20T07:01:29Z, but the latest eight default-branch commits returned by GitHub are still dated 2026-12-09. Branch listing returned 100 entries and was not paginated to exhaustion. Open-PR listing returned 100 entries and was not paginated to exhaustion. PR #573 remains draft with head `4e4efa29e894dfdd579a4516c719b882592d459f`; PR #572 remains draft at `8b7fca6b2303ce07227486226617a42da7985d9d`.
- AEAN `CodeCrazeCodeCrazeDev/aean-private`: public despite its name; default branch `master`; exact master SHA `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`; pushed_at 2026-12-20T06:48:11Z, while the latest eight default-branch commits returned are dated 2026-12-09. Branch listing returned 64 entries. Open PRs #13, #12, #11; #13 remains draft at `0efcca9963ce9303aa1d1767575fe871dafd0c90`.
- AGFII is the cross-system programme/control plane; no separate AGFII repository was assumed.

## Findings register updates

### AA-CI-002 — AlphaAlgo scheduled CI fails before any job steps (High; high confidence for symptom, low confidence for root cause)

Affected: AlphaAlgo master `ba04c279e145ffa22b3f1661c2bda7a3550a8413`; workflow Test Coverage, run `50597277937`, run number 223, check suite `136724952443`, created 2026-12-20T07:36:35Z.

Evidence: jobs `156124059878` (Nightly Full Test Suite) and `156124060059` (Unit Tests) both completed with failure; both expose `runner_id: 0`, empty runner name and zero steps. Six dependent jobs were skipped. The run is on the unchanged master SHA. This is a new observation in addition to earlier failed runs `50575857795` and `50570950812`. The GitHub connector did not expose usable startup logs or annotations for this run. Exact underlying cause is not classified.

Failure scenario/impact: CI cannot provide unit, nightly, property, integration, performance, ML or coverage evidence; skipped jobs make qualification unavailable. Root-cause hypotheses such as Actions policy, billing, runner provisioning or platform failure remain unverified.

Reproducibility: pre-step failure observed in multiple scheduled runs, including this new run; underlying cause not reproducible without startup diagnostics.

Owner: repository administrator / GitHub Actions administrator.

Remediation: obtain startup annotation, job logs and GitHub request/correlation ID; inspect Actions policy, runner eligibility and billing without increasing spend. Do not alter workflow code or retry repeatedly absent new diagnostics.

Verification: API job/run records inspected; no fix and no tests executed.

### AGFII-CTRL-002 — dispatcher lacks atomic pre-dispatch claim (High; high confidence for source sequence)

Affected: AppDeploy AGFII Research Control, deployed source snapshot `1797455275182`, `backend/index.ts`, total 536 lines.

Evidence: `researchQueueTick` lists queued/awaiting_runner records and selects a candidate before any claim. `dispatchTask` performs GitHub workflow discovery, resolves master and issues external workflow_dispatch calls. Only after those calls does it invoke `updateTaskWithEvent`, whose conditional update checks prior user/status. No atomic queued→dispatching claim, lease, or idempotency key exists before the external side effect.

Failure scenario/impact: overlapping cron invocations may both dispatch the same task; the later conditional state update does not undo a duplicate GitHub dispatch. The cron is configured every five minutes. Concurrent invocation was not dynamically reproduced.

Owner: AGFII control-plane maintainer.

Remediation: atomic claim/lease before external API call; unique idempotency key; durable dispatch intent and per-target outcome; crash-after-dispatch reconciliation using deterministic task/run correlation. Add concurrent-invocation and crash-window tests. Do not deploy without separate review and explicit approval.

Verification: source inspection only; no tests executed.

### AGFII-CTRL-003 — missing dispatch token can return a successful cron status (Medium; high confidence for code path)

Affected: same AppDeploy source snapshot, `backend/index.ts`, `researchQueueTick`.

Evidence: if `GITHUB_RUNNER_DISPATCH_TOKEN` is absent from secret names, the handler returns `{ statusCode: 200 }` before queue inspection. Current secret presence was not read and is not asserted. The live AppDeploy status currently reports cron last_status success and failure_count 0, which is handler telemetry, not proof of GitHub dispatch.

Failure scenario/impact: supervisor appears healthy while queued work is not examined or dispatched.

Owner: AGFII control-plane maintainer.

Remediation: explicit blocked/skipped state and durable non-secret event/metric; alert on oldest queued task age; distinguish handler success from dispatch attempted and dispatch accepted. Never log credentials.

Verification: source inspection and read-only cron status; no tests executed.

## AEAN handoff reconciliation

- Re-opened `research/swarm-aean/obs-contract-prereg-20261219/research/runs/aean-observable-contract-prereg-20261219/OBSERVABLE_STATE_CONTRACT_V1.md` at branch SHA `82b870a38c69948301f88e79c4277742927bec60`. It explicitly labels itself a proposed template only, not operator-approved, implemented, tested or qualified. It specifies point-in-time `known_at`, revision/vintage, status, provenance and strict schema/action catalog requirements. It does not authorize training.
- Attempt to retrieve the historical observable-state-gap report at a guessed path on `research/swarm-aean/observable-adapter-audit-20261220` returned 404. No claim is made about that branch's report content.
- AEAN Actions run `49904739290` remains the latest listed run and is `startup_failure`; no new successful CI evidence appeared.
- The operator-owned schema/action catalog, current resource preflight, canonical ARC-0046 artifacts, lawful data permissions, ethics determination, reviewer acceptance and independent adjudication remain unresolved. Training remains suspended.

## AppDeploy operations (read-only; latest account telemetry 2026-12-21T05:14:28Z)

All three account apps were returned by the app list and inspected through status and debug-log endpoints:
- AGFII Research Control `agfii-research-control-31jxoq`: deployed/ready, snapshot `1797455275182`; frontend/backend errors none returned; debug logs 0; cron `research-queue-supervisor` enabled at `*/5 * * * *`, last status success, failure_count 0. This does not prove repository dispatch.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-h8y5dd`: deployed/ready; no recorded frontend/backend errors; debug logs 0; no cron reported.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-94o4e9`: deployed/ready; no recorded frontend/backend errors; debug logs 0; no cron reported.
- Views for 2026-12-20: all three apps 0; previous day 2026-12-19: all three 0. No revenue, uptime, unique-user or external-traffic telemetry was available.
- Account December credits spent: 143.452963317; monthly credits remaining: 819.629503038; top-up: 0; free plan. AGFII app usage: 143.215926349 credits. Prior observation from 2026-12-20 was account spend 115.161725125 and remaining 847.92074123; delta is +28.291238192 spent and -28.291238192 remaining. These are platform credits, not currency.
- Deployment access reports expired at 2026-12-19T20:56:49Z and `deploy_app_allowed=false`. No deployment was attempted.

## Separate adversarial evaluation

This second pass was performed by the same coordinator; it is not an independent agent, external reviewer or statistically independent replication.

- AlphaAlgo Test Coverage run: REJECT as qualification evidence; two failed jobs have runner_id 0 and zero steps, with six dependent jobs skipped. Startup cause remains unknown.
- AEAN observable-state contract template: ACCEPT_FOR_NEXT_SCREEN as a proposed specification only; not accepted as frozen operator-owned schema and not a model qualification.
- AGFII dispatcher: REJECT for autonomous dispatch activation until atomic claim/idempotency and blocked-state observability are corrected and tested.
- Runner PRs #13 and #572: REJECT for activation; no new successful workflow evidence, and previously identified task routing, target-SHA ancestry, dependency pinning and evidence-artifact gates remain open.
- No neural architecture candidate is accepted or ranked.

## Changes and execution

This addendum is documentation-only. No application/source code was changed. No checkout, test execution, security scan, model training, broker operation, payment, merge, deployment, secret operation or paid compute occurred.

## Resume pointer and next action

1. Obtain startup annotations/logs/correlation IDs for AlphaAlgo run `50597277937`, earlier runs `50575857795` and `50570950812`, and AEAN run `49904739290`; inspect Actions policy, runner eligibility and billing without raising limits.
2. Keep PRs #13/#572 draft until task routing, master ancestry, pinned dependencies and a successful non-privileged dispatch are evidenced.
3. Prepare a separate reviewed AppDeploy remediation for atomic task claim/idempotency and explicit blocked-secret telemetry; do not deploy.
4. Recover ARC-0046 canonical artifacts and operator-owned AEAN schema/action catalog; retain training suspension until all data, ethics, preflight and reviewer gates pass.
5. Preserve all NO-GO gates and $0 spend.
