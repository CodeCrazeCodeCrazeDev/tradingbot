# Daily cross-system audit addendum — 2026-12-20 (Africa/Nairobi)

## Scope and evidence boundary

Read-only repository and AppDeploy inspection through connected APIs. No checkout, shell, test execution, static analyzer, secret read, broker operation, deployment, merge, or credential mutation was performed in this invocation. This addendum records API/source evidence only. Historical reports are not treated as current execution evidence.

## Repository baseline

- AlphaAlgo `CodeCrazeCodeCrazeDev/tradingbot`: public; default branch `master`; exact master SHA `ba04c279e145ffa22b3f1661c2bda7a3550a8413`. Recent default-branch commits remain dated 2026-12-09. Branch API returned 100 entries (pagination not exhausted); do not claim a complete branch inventory. Open PR API returned up to 100 entries; visible current PRs include #573, #572, #570–#566, #557 and numerous older PRs.
- AEAN `CodeCrazeCodeCrazeDev/aean-private`: public despite repository name; default branch `master`; exact master SHA `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`. Branch API returned 63 entries. Open PRs: #13, #12, #11. Latest reviewed research branch `research/swarm-aean/obs-contract-prereg-20261219` at `82b870a38c69948301f88e79c4277742927bec60`.
- AGFII remains the cross-system programme/control plane; no separate AGFII repository was assumed.

## Findings register updates

### AA-CI-002 — AlphaAlgo master CI has pre-step runner failures (High; confidence high for symptom, low for root cause)
Affected: AlphaAlgo master `ba04c279e145ffa22b3f1661c2bda7a3550a8413`.
Evidence: workflow run `50575857795` (Complete Testing & Deployment Pipeline, 2026-12-20 03:29:37 UTC) has Static Analysis job `156058002133` failing in seven seconds and Notify Status job `156058030408` failing; both expose `runner_id: 0`, empty runner name and empty `steps`. The 13 other jobs are skipped. Run `50570950812` (CI/CD Pipeline, 2026-12-20 02:33:14 UTC) has Architecture Convergence Gates, Windows test, Security Scan, Nightly Simulation Dry Run and Lint/Format jobs failing; several matrix jobs are cancelled; all inspected job records expose no steps and runner ID 0 on the failed jobs. Job-log URLs were not exposed by the approved GitHub fetch interface. The exact underlying cause is not classified.
Failure scenario/impact: CI cannot provide usable test, security or architecture evidence; dependent jobs are skipped/cancelled, making master qualification unverifiable.
Reproducibility: observed in two new runs during this invocation; exact underlying cause not reproducible without job logs.
Owner: repository administrator / GitHub Actions administrator.
Remediation: obtain job startup annotations/logs and request/correlation IDs; inspect Actions settings, runner eligibility and billing without increasing spending. Do not change workflow source until a cause is evidenced.
Verification: no fix; no tests run.

### AGFII-CTRL-003 — supervisor dispatch is not protected by a durable pre-dispatch claim (High; confidence high for source sequence)
Affected: AppDeploy AGFII Research Control, source snapshot `1797455275182`, `backend/index.ts` lines 152–243 and 501–534.
Evidence: `researchQueueTick` selects queued/awaiting_runner records and calls `dispatchTask` without first atomically claiming the task. `dispatchTask` performs GitHub workflow discovery and one or more external workflow_dispatch calls, then invokes `updateTaskWithEvent` to conditionally update the task status. The conditional update is after the external side effect. No idempotency key or dispatch lease is present in the inspected sequence.
Failure scenario/impact: overlapping cron invocations can both read the same queued task and both dispatch it before either conditional state update wins. This can create duplicate workflow runs and duplicate compute/evidence records. The five-minute cron is enabled; concurrent execution was not dynamically reproduced.
Remediation: atomic queued→dispatching claim with lease owner, expiry, monotonically increasing attempt and unique idempotency key before GitHub API call; persist request intent/result; reconcile crash-after-dispatch by deterministic task/run correlation. Add concurrent invocation and crash-window regression tests. Do not deploy this change without a separate review and approval.
Verification: static source inspection only; no tests executed.

### AGFII-CTRL-004 — missing dispatch credential can be reported as successful cron execution (Medium; confidence high for code path)
Affected: AppDeploy AGFII Research Control, source snapshot `1797455275182`, `backend/index.ts` lines 501–507.
Evidence: the cron handler returns HTTP 200 immediately when `GITHUB_RUNNER_DISPATCH_TOKEN` is absent. The platform cron status therefore can be `success` even though no task is examined or dispatched. Current secret presence was not read in this invocation and is not asserted.
Failure scenario/impact: operational dashboards can misrepresent a blocked supervisor as healthy; queued work may remain indefinitely without a visible failure event.
Remediation: emit a non-secret structured blocked status/metric and durable event (or an explicit skipped status), alert on queue age, and distinguish “cron handler executed” from “dispatch attempted/succeeded.” Never log the token.
Verification: source inspection only; no tests executed.

## Runner PR status

- AEAN PR #13 remains open/draft, head `0efcca9963ce9303aa1d1767575fe871dafd0c90`, base master `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`. Its PR description claims allowlisted task types and full immutable SHA validation, but no successful workflow execution is available. Keep draft.
- AlphaAlgo PR #572 remains open/draft, head `8b7fca6b2303ce07227486226617a42da7985d9d`, base master `ba04c279e145ffa22b3f1661c2bda7a3550a8413`. Its PR description claims pinned checkout and bounded compile/architecture checks, but no successful workflow execution is available. Keep draft.
- The prior task-routing, target-SHA ancestry, dependency pinning and successful-dispatch gaps remain open until the actual workflow files and successful run artifacts establish closure. PR metadata `mergeable=true` is not a qualification result.

## AEAN handoff reconciliation

The branch `research/swarm-aean/obs-contract-prereg-20261219` is at `82b870a38c69948301f88e79c4277742927bec60`, commit message “research: preregister observable-state contract template v1”. Its tree contains `research/runs/aean-observable-contract-prereg-20261219/OBSERVABLE_STATE_CONTRACT_V1.md` (blob `ccc60c0fbb27ca7cbd28a7c8b02800477a9ba8fd`), plus business-state and economic-normalization contract artifacts. These are research-branch artifacts, not a merge into master or proof that the operator-owned schema has been accepted. The latest historical resource preflight remains dated 2026-12-11 and is stale; no current resource preflight was run. Training remains suspended. ARC canonical contract recovery, lawful data permissions, ethics, reviewers and independent adjudication remain unresolved.

## AppDeploy operations (read-only)

All three account apps were listed and their status/log interfaces queried:
- AGFII Research Control `agfii-research-control-31jxoq`: deployed/ready; QA snapshot reported no frontend/network errors; status endpoint reports no frontend/backend errors; debug-log query returned zero entries. Cron `research-queue-supervisor` enabled every five minutes, last status success, failure_count 0. This measures handler status, not confirmed repository dispatch.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-h8y5dd`: deployed/ready; no recorded frontend/backend errors; debug-log query returned zero entries.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-94o4e9`: deployed/ready; no recorded frontend/backend errors; debug-log query returned zero entries.
- Account usage as of 2026-12-20 05:48:43 UTC: December credits spent 115.161725125; monthly credits remaining 847.92074123; top-up balance 0; free plan. AGFII app December usage 114.023805793. Both ADI-OS apps show 0 recorded credits. Compared with prior audit account remaining balance 881.4017, balance is lower by approximately 33.4810 credits; account month spend is now 115.1617 versus previously observed 81.6808. These are platform credits, not currency.
- AppDeploy reported deployment access expired at 2026-12-19 20:56:49 UTC and `deploy_app_allowed=false`; no deployment was attempted.
- Traffic: all three apps recorded 0 views on 2026-12-19 and 0 on 2026-12-18. No revenue, uptime, unique-user or external-traffic telemetry was available.

## Separate adversarial evaluation

This second pass was performed by the same coordinator, not an independent agent, external reviewer or statistically independent replication.
- Runner PRs #13/#572: REJECT for activation pending task-specific routing, ancestry validation, pinned dependencies and successful run evidence.
- AEAN observable-state contract template: ACCEPT_FOR_NEXT_SCREEN only as a documentation/schema proposal; not accepted as the frozen operator-owned economic schema and not a model qualification.
- AppDeploy queue dispatcher: REJECT for autonomous dispatch activation until atomic claim/idempotency and observable blocked-state semantics are tested.
- No neural architecture candidate is accepted or ranked.

## Changes and execution

Only this audit documentation addendum is being added to the existing isolated draft audit PR #573. No application or source code was changed. No tests, security scans, model training, broker execution, payments, merges, deployments, or secret operations were performed.

## Resume pointer and next action

1. Obtain startup annotations/logs/correlation IDs for AlphaAlgo runs `50575857795` and `50570950812`, and AEAN run `49904739290`; inspect GitHub Actions policy, runner eligibility and billing without increasing limits.
2. Keep PRs #13/#572 draft until routing, SHA ancestry, dependency pinning and a successful non-privileged workflow dispatch are demonstrated.
3. Create a separate reviewed AppDeploy remediation proposal for atomic task claim/idempotency and explicit blocked-secret telemetry; do not deploy.
4. Continue AEAN schema/data/ethics/reviewer gates; do not train.
5. Preserve all NO-GO gates and $0 spend.
