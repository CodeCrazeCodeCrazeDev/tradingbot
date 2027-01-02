# AGFII cross-system daily audit addendum — 2026-12-19

Scope: read-only audit of AGFII control plane, AlphaAlgo and AEAN. AGFII remains the shared programme/governance plane, not a separate assumed repository. All times UTC unless explicitly marked EAT. This addendum is evidence for the existing draft audit PR #573; it does not qualify a release.

## 1. Repository state revalidated

| Repository | Visibility | Default branch | Current default SHA | Recent default-branch commit |
|---|---|---|---|---|
| AlphaAlgo, `CodeCrazeCodeCrazeDev/tradingbot` (ID 1149706893) | Public | `master` | `ba04c279e145ffa22b3f1661c2bda7a3550a8413` | 2026-12-09 21:20:08Z |
| AEAN, `CodeCrazeCodeCrazeDev/aean-private` (ID 1454963945) | Public | `master` | `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b` | 2026-12-09 15:58:22Z |

The connected identity reports repository admin permission on both repositories. That does not imply access to all Actions account settings or billing/runner administration APIs. No repository visibility or settings were changed.

Selected active evidence branches:
- AlphaAlgo audit branch `audit/agfii-system-audit-2026-12-18`: `7620f5b7b5387fb7f0c9b3e0fa324cc6fdc7c6da`; PR #573 remains open/draft.
- AlphaAlgo runner PR #572: `agfii/secure-runner-bootstrap` at `8b7fca6b2303ce07227486226617a42da7985d9d`, open/draft.
- AEAN runner PR #13: `agfii/secure-runner-bootstrap` at `0efcca9963ce9303aa1d1767575fe871dafd0c90`, open/draft.
- AEAN observable-state branch: `research/swarm-aean/observable-state-gap-20261218` at `0e0812589318ddf48224e1ada76cc26a79ecc041`.
- AGFII Student-t verification branch: `research/swarm-agfii/student-t-verify-20261218-01` at worker commit `e79cdfaf3c9f0e2cf03ba5df28578b9b46a0429a`.
- AEAN branch list was retrieved; AlphaAlgo branch listing was first-page only (100 entries), so its full active-branch inventory is not claimed.

Open PRs directly relevant to this programme remain #573, #572, #570–#566 and #557 in AlphaAlgo; #13, #12 and #11 in AEAN. No PR was merged.

## 2. New and updated findings

### AA-CI-002 — AlphaAlgo scheduled test workflows repeatedly fail on the unchanged default SHA
- Severity: High (qualification blocker); confidence: High that workflow jobs failed, Low on cause.
- Affected system/ref: AlphaAlgo `master`, `ba04c279e145ffa22b3f1661c2bda7a3550a8413`; workflow `.github/workflows/test-coverage.yml`.
- Evidence: six consecutive observed scheduled `Test Coverage` runs on Dec 13–18 failed on the same SHA: 49128298057, 49340423691, 49648606298, 49804529160, 50006206591 and 50250638372. Latest run 50250638372 contains failed jobs `Unit Tests` (154984895526) and `Nightly Full Test Suite` (154984895875); ML, performance, coverage, integration, property-based and coverage-gate jobs were skipped. Direct log retrieval for both failed jobs returned BlobNotFound / HTTP 404 at 2026-12-19 05:20:26–27Z.
- Failure scenario / impact: default-branch test health and coverage are not demonstrated. The repeated failure may be test/source, harness, dependency, or infrastructure-related; the absent logs prevent classification.
- Reproducibility: failure/job state re-read from GitHub API; no local checkout or tests run.
- Owner: AlphaAlgo CI maintainers.
- Remediation: recover retained logs/artifacts or obtain GitHub Actions diagnostic output; reproduce against the immutable SHA; classify exact failing steps before any code change. Do not treat the Vercel status as GitHub test evidence.
- Verification: unresolved. Keep release NO-GO.

### AGFII-CTRL-001 — Cloud queue supervisor is deployed but repository dispatch is currently disabled
- Severity: High (operational blocker); confidence: High.
- Affected system/path: AppDeploy app `agfii-research-control-31jxoq`, snapshot `1797455275182`; `backend/index.ts` and `cron.json`.
- Evidence: AppDeploy reports deployment ready, cron `research-queue-supervisor` enabled every five minutes (Africa/Nairobi), last run status success, failure_count 0. Read-only secret-name inventory returned an empty list. The handler checks for `GITHUB_RUNNER_DISPATCH_TOKEN` and returns immediately if absent. Both repository runner PRs remain draft/unmerged. Thus a successful cron invocation currently proves only that the handler returned; it does not prove task dispatch, repository execution, or worker activity.
- Failure scenario / impact: queued research work may remain queued indefinitely while the control plane appears healthy. Operators may mistake a green cron status for actual worker execution.
- Reproducibility: source read at the exact deployed snapshot; AppDeploy runtime status and secret-name inventory read in this run.
- Owner: AGFII control-plane owner.
- Remediation: preserve fail-closed behavior. Only after PR #13/#572 are reviewed, merged with explicit human approval, and qualified should the owner configure the narrowly scoped dispatch credential through the approved secret workflow; then verify a real dispatch/run/artifact chain. No secret was created or changed.
- Verification: blocker confirmed; no dispatch attempted.

### AGFII-CTRL-002 — Queue dispatch is not atomically claimed before external side effects
- Severity: Medium; confidence: Medium (source-level race; not dynamically reproduced).
- Affected system/path: AppDeploy snapshot `1797455275182`, `backend/index.ts`, `researchQueueTick` / `dispatchTask`.
- Evidence: the cron handler selects a queued task, performs GitHub workflow discovery and dispatch, and only afterwards calls `updateTaskWithEvent` with a conditional status update. There is no pre-dispatch compare-and-swap claim/lease for the queued task. The cron is configured every five minutes. Two overlapping invocations can therefore both observe the same queued task and dispatch it before either post-dispatch status update wins. The runner concurrency group serializes same-task runs but does not provide exactly-once dispatch.
- Failure scenario / impact: duplicate workflow runs, duplicate evidence artifacts, ambiguous polling and unnecessary resource consumption after the runner is activated.
- Reproducibility: code-path reasoning only; no concurrent runtime test executed.
- Owner: AGFII control-plane maintainer.
- Remediation: implement an atomic queued-to-dispatching claim with owner/lease and idempotency key before network I/O; persist each target's dispatch intent/result; recover expired leases without blind redispatch; add concurrent-invocation tests and crash-point tests. Do not modify the deployed app in this audit.
- Verification: unresolved; source-only finding.

### Existing findings reaffirmed
- `AEAN-STATE-001`: high-confidence silent field aliasing and missing semantic/time/provenance contract in `aean/state_encoder.py`; issue #15 remains open. No guessed schema fix.
- `AGFII-RUNNER-001`: PR #13 and #572 still fail the same qualification review: task_type does not route to distinct command sets; target SHA is not checked for approved-master ancestry; Python/dependencies are floating/unpinned; no successful workflow_dispatch evidence. Both remain draft.
- `AEAN-CI-001`: pre-job startup failure remains unresolved. Runs 48343061344 and 49904739290 show startup_failure and no jobs/logs. No repeated CI retry was made.
- `AA-TEST-001`: test-harness behavior described in the 2026-12-18 ledger remains unresolved on master.

## 3. Worker handoff reconciliation

### AEAN
The authoritative `research/swarm-aean/handoff-v1/research/fnl_handoff/LATEST.json` pointer still records `OBSERVABLE_STATE_ADAPTER_GAP_CONFIRMED_SCHEMA_OWNER_INPUT_BLOCKED_NO_TRAINING`, dated 2026-12-18. Its artifact is commit `0e0812589318ddf48224e1ada76cc26a79ecc041`. The handoff explicitly records zero tests, zero training, zero datasets and $0 spend. The coordinator's earlier 14-check typed-decision component harness is separate reconstructed evidence; it does not supersede the worker's zero-test statement or prove committed tests passed. The full tiny-model suite remains unrun.

### AGFII
The authoritative `research/swarm-agfii/handoff-v1/research/fnl_handoff/LATEST.json` pointer remains dated 2026-12-18 and status `NO_QUALIFIED_ARCHITECTURE`. The Student-t report records:
- direct likelihood comparison max absolute error 8.88e-16;
- finite gradients and covariance/df boundary checks;
- eval-mode GRU full-sequence versus four-chunk equivalence with zero reported max error;
- one-seed synthetic AR(1)-like two-epoch smoke, 33,915 parameters, 0.0622 seconds, peak RSS 374,272 KiB, one CPU thread.
The four committed pytest tests were **not** executed as a pytest suite. Direct assertions were executed in the worker's Python session. No financial data, learned checkpoint, untouched confirmation, full checkout, architecture ranking or independent review resulted.

The AEAN and AGFII worker reports are separate artifacts. Neither provides evidence that an autonomous worker ran continuously between scheduled invocations. The current worker automations are enabled for later daily runs; this coordinator did not dispatch an additional run to avoid duplicating the already scheduled work.

## 4. Separate second-pass adversarial evaluation (same coordinator; not independent)

This is a logically separate review pass, not an independent agent, external reviewer, or statistically independent replication.

| Candidate / claim | Decision | Reason and missing gate |
|---|---|---|
| Student-t likelihood + stateful GRU chunk adapter | ACCEPT_FOR_NEXT_SCREEN | Narrow engineering numerics are credible and source/report align. Not architecture acceptance: execute committed pytest from complete pinned checkout, add strong EWMA/GARCH and RVFL/MLP controls, use licensed chronological data, preregister multi-seed OOS evaluation and obtain untouched independent review. |
| AEAN typed-state/model path | REJECT for qualification | Silent field aliasing is a concrete input-integrity defect; no stable economic schema/as-of contract; no committed tiny-model tests run; owner schema and authorization absent. |
| Secure runner PRs #13/#572 | REJECT for activation | Unused task-type routing, no ancestry check, unpinned test dependencies/interpreter, no successful workflow_dispatch. |
| PR #573 documentation ledger | INCONCLUSIVE as qualification | Useful traceability only; no source remediation or external review. |

## 5. AppDeploy read-only operations

All three account apps were enumerated and checked.

| App | Runtime | Dec 18 views (Dec 17) | Dec 2026 app credits |
|---|---|---:|---:|
| AGFII Research Control | Ready; no recorded frontend/backend errors; five-minute cron enabled, last status success, failure_count 0 | 0 (0) | 81.24343718 |
| ADI-OS Pattern Atelier `h8y5dd` | Ready; no recorded frontend/backend errors | 0 (0) | 0 |
| ADI-OS Pattern Atelier `94o4e9` | Ready; no recorded frontend/backend errors | 0 (0) | 0 |

Account-level AppDeploy telemetry: Free plan; December credits spent 81.680775289; remaining monthly credits 881.401691066; top-up balance 0. These are platform credits, not USD cash expenditure. Traffic percentage change is unavailable when both daily view counts are zero. AppDeploy's daily view counters do not establish uptime, revenue, unique users or external traffic.

The AGFII app has no recorded frontend/backend error logs in the queried window. Runtime/QA status reports no frontend/network errors. The five-minute cron's successful status is not evidence of a repository job because the runner dispatch secret-name inventory is empty. No app settings, code, secrets or deployments were changed.

## 6. Changes, tests and residual risk

- Changes made in this run: read-only repository/AppDeploy inspection only. No code, branch, PR, issue, setting, secret, credential, model or deployment was changed by this run.
- Tests actually executed in this run: none. No local checkout or code-execution environment was available through the connected GitHub/AppDeploy interfaces.
- Prior worker tests are reported above with their exact scope; they are not attributed to this run.
- No live trading, broker action, payment, training, weight change, paid compute or external outreach occurred.
- Residual risks: AlphaAlgo scheduled test failures lack logs; AEAN Governance CI startup root cause remains unknown; secure runners remain unqualified; queue dispatch is disabled; queue dispatch has a potential overlap race; AEAN input semantics remain blocked; lawful chronological data, licensing, ethics, ARC-0044/ARC-0046, independent reviewers/adjudication and 500/20 requirements remain open.

## 7. Next action and durable resume pointer

Highest-value cross-system bottleneck: close the secure runner qualification contract without activating it. Obtain a reviewed change set that (1) maps each task_type to a fixed explicit command policy or narrows the enum, (2) verifies target SHA ancestry against the approved master ref, (3) pins Python and dependencies reproducibly, (4) tests these properties, and (5) produces a successful manual workflow_dispatch with a complete artifact. In parallel, an operator/repository admin must recover Actions startup diagnostics for AEAN and logs for AlphaAlgo's failed scheduled test jobs.

Resume from:
- AlphaAlgo audit PR #573, branch `audit/agfii-system-audit-2026-12-18`, current prior head `7620f5b7b5387fb7f0c9b3e0fa324cc6fdc7c6da`.
- AEAN handoff pointer branch `research/swarm-aean/handoff-v1`, latest artifact `0e0812589318ddf48224e1ada76cc26a79ecc041`.
- AGFII handoff pointer branch `research/swarm-agfii/handoff-v1`, latest worker artifact `e79cdfaf3c9f0e2cf03ba5df28578b9b46a0429a`.
- Do not change release gates: AlphaAlgo/AGFII/AEAN remain NO-GO / NO_QUALIFIED_ARCHITECTURE as applicable.
