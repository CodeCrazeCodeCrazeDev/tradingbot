# AGFII Cross-System Audit — 2026-12-28 (Africa/Nairobi)

## Scope and evidence boundary

Read-only audit of GitHub repository metadata, default-branch commits, relevant branches and open PRs, CI/workflow metadata and selected source, AEAN worker artifacts, AppDeploy account/app status and production source. Public GitHub status was checked. No repository checkout, source test execution, build, security scanner, model training, data acquisition, broker/payment operation, workflow dispatch, merge, deployment, credential mutation, secret-value read, or paid operation was performed. AGFII is the shared programme/contract/governance plane, not a presumed separate repository.

## Current repository state

| System | Visibility | Default branch | Exact default SHA | Latest default commit |
|---|---|---|---|---|
| AlphaAlgo — CodeCrazeCodeCrazeDev/tradingbot | public | master | `2a956c9095b673a32bbedcbbad0f7f1a809f582f` | 2026-12-24T07:25:05Z, remove accidentally default-branch AGFII profile artifact |
| AEAN — CodeCrazeCodeCrazeDev/aean-private | public | master | `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b` | 2026-12-09T15:58:22Z, merge DIL20 robust allocation |

The connected identity has admin/push permission in repository metadata. The branch-protection endpoint returned 403 “Resource not accessible by integration”; do not treat that as proof of protection or lack of protection. Rulesets are readable: AlphaAlgo has one repository ruleset “pey” with enforcement `disabled`; AEAN returns an empty ruleset list. The connected tool cannot verify the full branch-protection configuration.

Relevant branches observed:
- AlphaAlgo: `master`, `agfii/secure-runner-bootstrap`, `audit/fix-master-ci-triggers-20261226`, `audit/agfii-system-audit-2026-12-18`, `codex/merge-six-branches`.
- AEAN: `master`, `agfii/secure-runner-bootstrap`, `research/swarm-aean/worker-20261225-arc0046-pivot` at `67c095e2de0ccc276a47c8cf36108fee5bab01c7`, `research/swarm-aean/worker-20261226-economic-world-model-evidence` at `af47472d013d3668a31713dbd002c200eafae6a7`, and `research/swarm-aean/worker-20261227-causal-game-intervention` at `d60e43e47c86a6978ffdfa09147e2371e9be2e32`. Branch searches are paginated/partial; this is not a complete branch inventory.

Open draft PRs of immediate relevance:
- AlphaAlgo #572 runner (head `bdf603d27f71940ea28ff399428f57a78ca6ab9d`, base master `2a956c9095b673a32bbedcbbad0f7f1a809f582f`).
- AlphaAlgo #573 audit ledger (head before this addendum `b5ef217c868588de4579248abd7fc0ae45c0c3c1`).
- AlphaAlgo #575 master CI triggers (head `f5dd42b6a018296eb27c571db7a61ce5766c2030`, base master `2a956c9095b673a32bbedcbbad0f7f1a809f582f`).
- AEAN #13 runner (head `d21b96749886d3c5221cb801be63644fdcc974e1`, base master `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`).
- AEAN #12 persistent runtime stage 1 (head `b7b9ad494844a8191814b3071449c81bdffe4041`, based on research branch `af15c454d4ea6698844bcebc75023b0996cf4273`).
No PR was merged or changed in this run.

## Deduplicated findings register

### AGFII-REPO-PRIV-001 — High — confirmed
- **Affected:** AEAN repository, public visibility, master `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`.
- **Evidence:** current repository metadata again reports `visibility=public`. The repository is publicly readable.
- **Scenario/impact:** internal research methods, source and artifacts are accessible to unauthenticated viewers. No credential leak is established by this check.
- **Reproducibility:** direct repository metadata read.
- **Owner/remediation:** repository owner must determine whether public visibility is intentional. If not, explicitly approve a visibility change and separately assess forks, clones, caches and public-history exposure.
- **Verification:** public visibility reconfirmed; no change performed.

### AGFII-GOV-001 — High — partially reconfirmed
- **Affected:** AlphaAlgo and AEAN default branches.
- **Evidence:** current rulesets API: AlphaAlgo ruleset `pey` is `disabled`; AEAN rulesets list is empty. Branch-protection endpoint is blocked by connector 403, so exact branch-protection settings are not verified this run.
- **Scenario/impact:** if no other active protection exists, direct/unreviewed default-branch changes can bypass required review/checks.
- **Reproducibility:** rulesets endpoint reads; branch-protection query reproducibly denied to this integration.
- **Owner/remediation:** repository owner; verify protection in GitHub UI, then enforce review and required current CI with controlled bypass. Do not enable required checks before those checks reliably run.
- **Verification:** ruleset state current; protection state unresolved.

### AA-CI-003 — Medium — confirmed; remediation already proposed
- **Affected:** AlphaAlgo `.github/workflows/trading-bot-ci.yml` and `.github/workflows/test-coverage.yml`, master SHA `2a956c9095b673a32bbedcbbad0f7f1a809f582f`.
- **Evidence:** both default-branch workflow files still restrict push/PR triggers to `main` and `develop`, although default branch is `master`. Trading Bot CI also sets Black, isort, Flake8, Pylint, Bandit and Safety to `continue-on-error: true`.
- **Scenario/impact:** normal master pushes/PRs do not trigger those two workflows; security/lint findings do not block their jobs. Scheduled Test Coverage still runs independently.
- **Reproducibility:** current source retrieval and PR #575 diff.
- **Owner/remediation:** repository owner; review PR #575's four-line trigger-only correction, then separately define blocking security/lint policy with explicit exceptions and retained artifacts.
- **Verification:** PR #575 is open/draft and changes only branch filters. No CI execution from this audit. The scanner non-blocking behavior is not corrected by #575.

### AGFII-RUNNER-003 — High — current failure confirmed, root cause unknown
- **Affected:** AlphaAlgo scheduled CI, default master SHA above.
- **Evidence:** current scheduled run `52079702685` (Test Coverage) failed. Unit Tests job `161033285751` and Nightly Full Test Suite job `161033286009` failed; six downstream jobs were skipped. Both job step-summary responses were empty; log downloads returned BlobNotFound/404. The current run is newer than the historical 2026-12-25 run `51544059817`.
- **Scenario/impact:** no trustworthy test result is available for the current default-branch revision; release gates cannot rely on the failed run.
- **Reproducibility:** run/job metadata is available; logs and steps are not.
- **Owner/remediation:** repository owner/GitHub Actions administrator; recover the actual check-run annotations and administrator diagnostics, then classify the failure. Do not infer a code defect from missing logs.
- **Verification:** failed jobs and downstream skips confirmed; no test command can be attributed.

### AGFII-CTRL-002 — Medium — current source reconfirmed, runtime race not reproduced
- **Affected:** AGFII Research Control production snapshot `1797455275182`, `backend/index.ts`, `researchQueueTick` / `dispatchTask`.
- **Evidence:** `researchQueueTick` reads queued tasks and calls `dispatchTask`; `dispatchTask` sends the external GitHub workflow-dispatch request before calling `updateTaskWithEvent`, whose transaction performs a status-conditional update. There is no durable pre-dispatch claim/lease or idempotency key in the inspected path.
- **Failure scenario:** overlapping cron invocations can both observe the same queued task and dispatch it before either conditional state update commits; a crash after GitHub accepts dispatch but before state persistence has the same ambiguity.
- **Impact:** duplicate validation workflows and ambiguous task/run reconciliation; possible unnecessary runner usage. The current runner is validation-only, not a trading executor.
- **Reproducibility:** static source ordering confirmed from deployed production snapshot; concurrency/crash injection was not run.
- **Owner/remediation:** AGFII control-plane owner; add atomic claim/lease + idempotency key and explicit ambiguous-dispatch reconciliation before retry. Keep task state transitions and external dispatch separated by a durable outbox/claim protocol.
- **Verification:** source evidence only; not fixed or dynamically tested.

### AGFII-CTRL-003 — Low — current source reconfirmed
- **Affected:** AGFII Research Control production snapshot `1797455275182`, `backend/index.ts`, `researchQueueTick`.
- **Evidence:** when `GITHUB_RUNNER_DISPATCH_TOKEN` is absent, the cron handler returns HTTP 200 immediately. Current production secret-name inventory is empty; the runner status panel is therefore unconfigured.
- **Scenario/impact:** cron health can show success while no work is dispatched. The UI correctly indicates that the runner credential is required, but cron success alone is not a functional dispatch signal.
- **Reproducibility:** deployed source and secret-name inventory.
- **Owner/remediation:** AGFII control-plane owner; expose an explicit `blocked_missing_credential` operational state/metric while preserving fail-closed behavior. Do not add or change secrets in this audit.
- **Verification:** empty secret inventory confirmed; no dispatch attempted.

## Worker reconciliation and model-quality review

- AEAN worker 2026-12-26 artifact `af47472d013d3668a31713dbd002c200eafae6a7` is literature review and preregistration only. It explicitly reports no runtime experiment, training, or qualification. It proposes separating agent policy, economic transition and evaluation/decision validity. Abstract-level claims from Economic World Model are not external causal-identification evidence.
- AEAN worker 2026-12-27 artifact `d60e43e47c86a6978ffdfa09147e2371e9be2e32` is a proposed causal-game intervention semantics contract only. It identifies policy timing and stakeholder utility semantics as required fields and specifies future falsification tests. It reports no implementation, runtime tests, dataset access or qualification; the cited paper was inspected only at abstract/metadata level.
- Both worker outputs are consistent on the key gate: preserve ARC-0046 frozen-weight GRU evidence, ridge/reservoir/MLP controls, original split/seed provenance and convergence warnings; do not substitute a new synthetic benchmark or retrain.
- The ARC-0046 raw artifact, frozen contract, original split/seed provenance and baseline convergence evidence remain unavailable in the current worker record. Operator-frozen observable schema/action catalog, data permissions, ethics determination, independent reviewers and adjudicator remain required. No neural training is authorized.

### Candidate decisions — separate adversarial pass
This second pass was performed by the same coordinator. It is not an independent agent, external reviewer or statistically independent replication.
- **H-CGI-01 causal-game policy-timing contract:** ACCEPT_FOR_NEXT_SCREEN as a falsifiable interface hypothesis only. It is not a model result. Missing: operator schema approval, full paper/proof review, executable tests, and identification/transport evidence.
- **Economic World Model / structured probabilistic economic model:** INCONCLUSIVE. Literature-only worker evidence does not establish superiority, calibration, causal identification or transportability. Missing: licensed data, frozen contract, controls, seeds, reproducible tests and independent review.
- **Compact recurrent latent-state model / frozen GRU candidate:** INCONCLUSIVE. Original ARC-0046 evidence is not recovered; no fresh run or retraining permitted.
- **Overall architecture qualification:** NO_QUALIFIED_ARCHITECTURE; NO-GO retained.

## AppDeploy operations — read-only

Account snapshot at 2026-12-28T05:19:30Z:
- Free plan. Deployment access is expired (`deploy_app_allowed=false`; expiry 2026-12-19T20:56:49Z).
- December platform credits spent: 262.844019213 total; AGFII Research Control accounts for 262.62371439. Monthly available credits: 985.011455747; top-up available: 0.
- AGFII Research Control `agfii-research-control-31jxoq`: production status ready; snapshot `1797455275182`; AppDeploy reports 0 views on 2026-12-27 (previous day also 0). Frontend/backend error lists and debug-log queries returned zero recorded errors. Cron `research-queue-supervisor` is enabled at every five minutes, last status success, failure_count 0. This is not evidence that repository dispatch succeeded: current secret inventory is empty and the handler returns early without it.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-h8y5dd`: production status ready; 0 views on 2026-12-27; no reported frontend/backend errors.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-94o4e9`: production status ready; 0 views on 2026-12-27; no reported frontend/backend errors.
- Unique users, external traffic, revenue and complete uptime telemetry are unavailable. Zero AppDeploy views do not prove zero external users or no traffic outside AppDeploy's view counter.
- No deployment, app mutation, secret operation or credit spend performed.

## Public infrastructure

GitHub official status page checked on 2026-12-28: all listed systems, including Actions, were operational; no incident reported for Dec 28. This does not diagnose repository-specific runner failures. Source: https://www.githubstatus.com/

## Changes and test accounting

- Durable documentation only; no application/repository production source, workflow, secret, credential, model weight, deployment or authority changed.
- No tests, builds, scanners, workflow dispatches, training or runtime concurrency tests executed.
- No workers were spawned or dispatched in this invocation.
- No external spend; $0.

## Resume pointer and next actions

1. Highest engineering priority: fix AGFII dispatch idempotency using atomic claim/lease and durable intent; add deterministic overlapping-tick and crash-after-remote-acceptance tests in a source-controlled app project/authorized environment. Do not patch the deployed AppDeploy app directly.
2. Recover AlphaAlgo failed-job annotations/logs for run `52079702685`; classify before changing tests or dependencies.
3. Review PR #575 for master CI trigger correction; separately harden non-blocking security/lint gates. Do not merge without owner review.
4. Obtain AEAN/AlphaAlgo GitHub Actions administrator annotations and runner-allocation diagnostics; existing startup failures remain unexplained.
5. Resolve AEAN public-visibility intent and branch protection in GitHub owner UI; no visibility or settings change without explicit approval.
6. Recover canonical ARC-0046 artifact/contract and original baselines; obtain data permission, ethics and independent reviewer/adjudicator evidence. Preserve all training suspensions.

**Qualification: NO-GO retained.**
