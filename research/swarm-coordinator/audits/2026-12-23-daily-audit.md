# AGFII cross-system audit — 2026-12-23

Timezone: Africa/Nairobi. Read-only inspection plus documentation-only ledger update. No production source, credentials, secrets, model weights, deployment, trading authority, or repository visibility changed.

## 1. Repository identity and current refs

### AlphaAlgo
- Repository: CodeCrazeCodeCrazeDev/tradingbot; public; default branch master.
- Default head: ba04c279e145ffa22b3f1661c2bda7a3550a8413 (latest commit returned, 2026-12-09T21:20:08Z).
- Branch API returned 100 entries; pagination/inventory incomplete.
- Runner branch agfii/secure-runner-bootstrap: bdf603d27f71940ea28ff399428f57a78ca6ab9d.
- Open PR #572 (draft, unmerged); audit PR #573 (draft, unmerged); multiple AUTH PRs remain open.
- Latest scheduled Test Coverage run 51010892208, master SHA above, failure. Unit Tests job 157486625053 and Nightly Full Test Suite job 157486624530 failed; six dependent jobs skipped. Both jobs expose null logs_url and null steps in GitHub job summary. Direct log retrieval returned HTTP 404 BlobNotFound.
- Default-branch combined status currently includes Vercel state=failure at https://vercel.com/codecrazecodecrazedevs-projects/tradingbot/5DTV61Qs4qjAEWNgrazCpR5ZexzE. Deployment detail could not be retrieved; treat cause as unknown.
- .github/workflows/test-coverage.yml schedules daily runs and does not include master in push/PR branch filters. This is a trigger-coverage issue, distinct from the scheduled runner failures.
- .github/workflows/trading-bot-ci.yml has workflow_dispatch but its push/PR filters target main/develop, not master. Do not conflate this workflow with test-coverage.yml.

### AEAN
- Repository: CodeCrazeCodeCrazeDev/aean-private; public; default branch master.
- Default head: d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b (latest commit returned, 2026-12-09T15:58:22Z).
- Branch API returned 66 entries.
- Runner branch agfii/secure-runner-bootstrap: d21b96749886d3c5221cb801be63644fdcc974e1.
- Open PR #13 runner (draft, unmerged); #12 persistent runtime (draft, unmerged); #11 open.
- Latest Governance and Contract CI run 50883391378 ended startup_failure with zero jobs. Runner push run 50883382619 had runner-smoke and validate-pr fail; execute skipped.
- Latest recovered worker branch: research/swarm-aean/worker-20261222-arc0046-recovery at 7c513496668a1e2d693d6df2c4931c1cc23d5bc7. Checkpoint blob 665bacbf54c2bc10a4d7dafe2ec986f8fc66cd3d. It records ARC-0046 raw contract/results unavailable, no schema/action catalog, no runtime tests, no training, and no resource profile.

## 2. Findings register (deduplicated)

### AGFII-RUNNER-003 — Hosted runner jobs fail before any step executes
- Severity: High. Confidence: High for observed pre-step failure; root cause unknown.
- Affected: AlphaAlgo runner workflow .github/workflows/agfii-secure-runner.yml at branch SHA bdf603d27f71940ea28ff399428f57a78ca6ab9d; AEAN same workflow at branch SHA d21b96749886d3c5221cb801be63644fdcc974e1; plus AlphaAlgo scheduled Test Coverage at master SHA.
- Evidence: AlphaAlgo run 50883104405: runner-smoke job 157059587103 and validate-pr job 157059587805 both failure, runner_id=0, empty runner_name, steps=[]; execute skipped. AEAN run 50883382619: jobs 157060554542 and 157060554943 same shape; execute skipped. AlphaAlgo run 51010892208 jobs 157486624530 and 157486625053 failure, logs_url=null, steps=null.
- Failure scenario: workflow startup/provisioning fails before workflow code runs; dependent execution is skipped and no artifact is produced.
- Impact: no runner qualification evidence; research execution unavailable.
- Reproducibility: observed across two repositories and multiple runs, not root-caused.
- Owner: repository administrator / GitHub Actions administrator.
- Remediation: obtain GitHub Actions startup annotations, request/correlation IDs and runner diagnostics; verify repository Actions policy, runner eligibility, usage/billing and organization controls. Do not weaken controls or retry without new evidence.
- Verification: open. Direct job-log retrieval on 2026-12-23 returned BlobNotFound with storage request IDs: AlphaAlgo smoke 7498b3d1-e01e-001e-509b-9257a5000000; AlphaAlgo validate 5371ec16-401e-00e1-2e9b-92865a000000; AEAN smoke 2e229d19-901e-000c-219b-925fb5000000; AEAN validate caf103d7-601e-00b1-0b9b-92d6a8000000; AlphaAlgo unit d1edad69-401e-0053-509b-92c4d5000000; AlphaAlgo nightly e69dbc17-101e-004e-359b-92c969000000. These are storage request IDs, not proof of the underlying Actions failure cause.

### AA-CI-003 — Default-branch trigger coverage is incomplete
- Severity: Medium. Confidence: High.
- Affected: AlphaAlgo .github/workflows/test-coverage.yml and .github/workflows/trading-bot-ci.yml at master ba04c279e145ffa22b3f1661c2bda7a3550a8413.
- Evidence: test-coverage.yml push and pull_request filters list main/develop, while default branch is master; it has a schedule trigger. trading-bot-ci.yml also filters main/develop and has workflow_dispatch.
- Failure scenario: ordinary pushes/PRs to master do not trigger these workflows, so changes can bypass their intended automated checks.
- Impact: false confidence in default-branch CI coverage; scheduled runs do not replace PR gating.
- Reproducibility: direct workflow source inspection.
- Owner: AlphaAlgo CI maintainer.
- Remediation: propose a reviewed trigger change adding master and verify intended deployment conditions remain inert; separately ensure security scans are blocking rather than continue-on-error.
- Verification: open; no workflow changed.

### AA-OPS-001 — Vercel status check failing on master
- Severity: Medium. Confidence: High for status, low for cause.
- Affected: AlphaAlgo master SHA ba04c279e145ffa22b3f1661c2bda7a3550a8413.
- Evidence: combined status contains context Vercel, state=failure, target URL https://vercel.com/codecrazecodecrazedevs-projects/tradingbot/5DTV61Qs4qjAEWNgrazCpR5ZexzE. The Vercel page was not accessible through current web retrieval.
- Failure scenario/impact: associated deployment or check failed; actual service impact unknown.
- Owner: Vercel project owner.
- Remediation: inspect Vercel deployment build logs and deployment state in owner UI; do not infer outage from the status alone.
- Verification: open.

### AGFII-CTRL-002 — Duplicate dispatch race
- Severity: High. Confidence: High source-level; not dynamically reproduced.
- Affected: AppDeploy production snapshot 1797455275182, backend/index.ts around dispatchTask and researchQueueTick.
- Evidence: source lines 152-156 begin dispatchTask; line 531 calls dispatchTask; line 534 returns HTTP 200. The earlier source review found dispatch side effects can occur before conditional state update.
- Scenario/impact: concurrent cron invocations can dispatch one queued task more than once.
- Owner: AGFII control-plane maintainer.
- Remediation: atomic claim/lease, idempotency key, durable dispatch intent and crash recovery; test concurrent invocation and crash windows.
- Verification: open; no code changed.

### AGFII-CTRL-003 — Blocked dispatch can appear successful
- Severity: Medium. Confidence: High source-level.
- Affected: same AppDeploy backend snapshot.
- Evidence: researchQueueTick has early-return paths and unconditional HTTP 200 at line 534; source search confirms queue supervisor cron every five minutes.
- Scenario/impact: a blocked dispatch may be recorded as successful handler execution, masking queue starvation.
- Owner: AGFII control-plane maintainer.
- Remediation: durable blocked state and separate handler/dispatch/run telemetry.
- Verification: open.

### AEAN-STATE-001 / AEAN-STATE-002 — Typed state integrity
- Severity: Medium each; confidence: High for previously inspected source interfaces, not re-executed this run.
- Historical evidence: encoder clamps excess positional IDs; pooling lacks validity mask. Current worker checkpoint says strict schema, provenance/time cutoff and mask semantics remain blocked on operator-owned schema.
- Remediation: do not implement guessed positional mapping. Require frozen field IDs/order, units, source admissibility, known_at/observed_at, revision and missingness policy; then implement strict ID-keyed validation and mask-aware pooling with as-of/revision replay tests.
- Verification: open; no runtime tests.

### AEAN-RUNNER-002 — PyTorch wheel digest provenance
- Severity: Medium; confidence: High from historical source review.
- Affected: AEAN runner lock file on PR #13 branch.
- Evidence: prior audit found lock comment says CPU wheel digest copied from published reference and not independently re-hashed.
- Remediation: independently verify exact artifact bytes and provenance before qualification.
- Verification: open; no wheel downloaded or hashed this run.

## 3. Public GitHub status comparison
Official GitHub status page reports Actions operational on 2026-12-23 and no incident reported for Dec 23. A Dec 22 incident involving missing Code Scanning/Quality runs on some PRs was resolved at 16:43 UTC. This does not explain the Dec 21 runner failures or AlphaAlgo Dec 22 scheduled test failures. Source: https://www.githubstatus.com/ (checked 2026-12-23).

## 4. Worker reconciliation and adversarial review
- AEAN Dec 22 ARC-0046 recovery checkpoint is documentary only. It says no canonical ARC-0046 raw results/contract, no current preflight, no tests, no training, no data use and no resource measurement. It explicitly rejects positional adapter implementation pending frozen schema.
- No current AGFII worker output beyond previously recovered handoffs was independently retrieved as a new completed experiment in this run.
- Separate second-pass evaluation was performed by the same coordinator; not an independent agent, external reviewer or statistical replication.
- Runner PRs #572 and #13: REJECT for qualification (no jobs executed; execute skipped).
- AEAN ARC-0046 candidate: INCONCLUSIVE (raw results and frozen contract missing).
- AGFII dispatcher: REJECT for autonomous activation (claim/idempotency unresolved).
- Neural architecture candidates: INCONCLUSIVE; no new qualifying experiment.

## 5. AppDeploy operations — 2026-12-23
Account overview as_of 2026-12-23T05:05:01Z:
- Plan Free; December account credits spent 204.449211349; monthly available 758.633255006; top-up 0.
- AGFII Research Control (agfii-research-control-31jxoq): deployed; December credits 204.344856202; views Dec 22=0, Dec 21=0.
- ADI-OS Pattern Atelier h8y5dd: deployed; December credits 0; views Dec 22=0, Dec 21=0.
- ADI-OS Pattern Atelier 94o4e9: deployed; December credits 0; views Dec 22=0, Dec 21=0.
- AGFII get_app_status: ready; frontend/backend errors empty; cron research-queue-supervisor enabled */5 * * * * Africa/Nairobi; last_status success, failure_count 0. Cron success does not prove repository dispatch. Debug-log query returned zero logs.
- Deployment access reported expired; deploy_app_allowed=false. No deployment attempted.
- Revenue, unique users, uptime and external traffic unavailable.

## 6. Execution record
- GitHub repository metadata, commit listings, branch listings, open PRs, default-branch workflow files, workflow runs, jobs, statuses and PR metadata inspected.
- Direct job-log retrieval attempted for six failed jobs; all returned HTTP 404 BlobNotFound. No tests or security scans executed.
- AppDeploy account/app status, logs and AGFII source grep inspected read-only.
- No worker dispatched. No test, training, deployment, merge, secret operation, broker operation or paid compute.
- $0 spend.

## 7. Resume pointer
Highest-priority next action: use the six BlobNotFound storage request IDs and run/job IDs above to obtain administrator-side Actions diagnostics; then verify repository/organization Actions policy and hosted runner eligibility. Do not merge runner PRs until a harmless workflow executes and its evidence artifact is inspected. In parallel, request the operator-frozen AEAN schema/action catalog and exact ARC-0046 raw artifact commit/path. Keep all training and release gates suspended.
