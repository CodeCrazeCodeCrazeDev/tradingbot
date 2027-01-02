# AGFII Cross-System Audit — 2026-12-22

Timezone: Africa/Nairobi. Evidence cutoff: 2026-12-22 08:24 EAT.

## Scope and integrity

Read-only inspection of GitHub repository metadata, branches, commits, open PRs, workflow runs, selected workflow/source files, AppDeploy application status, debug logs, and account usage. No repository code execution, workflow dispatch, app mutation, deployment, credential operation, model training, or live trading was performed.

Historical worker claims are not treated as current-run test evidence.

## Repository baseline

### AlphaAlgo — CodeCrazeCodeCrazeDev/tradingbot
- Visibility: public.
- Default branch: master.
- Exact default SHA: ba04c279e145ffa22b3f1661c2bda7a3550a8413.
- Latest eight returned master commits are dated 2026-12-09; no newer master commit appeared in this query.
- Branch search returned 100 entries and a continuation cursor; branch inventory is incomplete.
- Open PR search returned 100 entries; inventory is incomplete.
- PR #572 remains open/draft; current head observed in PR search: bdf603d27f71940ea28ff399428f57a78ca6ab9d.
- PR #573 remains open/draft; audit ledger head observed: 54b774d3dca3ba3f8b63f377ae64cdf2fbcabf50.
- Combined commit status for master contains a Vercel failure. This is a deployment status, not a test result.

### AEAN — CodeCrazeCodeCrazeDev/aean-private
- Visibility: public (despite repository name).
- Default branch: master.
- Exact default SHA: d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b.
- Latest eight returned master commits are dated 2026-12-09.
- Branch search returned 64 branches and no cursor.
- Open PRs: #13 (draft runner), #12 (draft persistent runtime), #11 (open, not draft).
- PR #13 current head observed: d21b96749886d3c5221cb801be63644fdcc974e1.
- Combined status for master returned no status entries.

## Current CI evidence

### AlphaAlgo
- Scheduled Test Coverage run 50759645734, run number 224, failed.
- Failed jobs: Unit Tests 156635557941; Nightly Full Test Suite 156635558789.
- Six dependent jobs were skipped.
- Jobs API returned null logs_url and null steps for both failed jobs.
- A fresh job-log retrieval returned HTTP 404 BlobNotFound; no usable logs were recovered.
- Earlier scheduled runs 50597277937 and 50459902744 also failed on the same default-branch commit. These are repeated failures, not proof of a source-code defect.
- Current master workflow file .github/workflows/trading-bot-ci.yml (blob 61227b26f2c929598899a7213f0773ecc67ccfc2) triggers on push and pull_request for main/develop, plus workflow_dispatch. It does not trigger on the actual default branch master.
- Its Bandit and Safety steps both use continue-on-error: true. Their findings therefore do not fail the security job when run. This is a control effectiveness gap.

### AEAN
- Governance workflow file .github/workflows/governance-ci.yml (blob 652a8e02c4686ae9803e8c5caba52996095a46a9) triggers on push/pull_request to master and has no workflow_dispatch.
- PR-head run 50883391378 for the current runner PR head ended startup_failure; jobs endpoint returned zero jobs.
- This is a pre-job startup failure. Root cause remains unknown; no cause is inferred.

## Findings register (deduplicated)

### AA-CI-002 — Repeated AlphaAlgo CI pre-step failures
- Severity: High. Confidence: high that failures occurred; low on root cause.
- Affected: tradingbot master @ ba04c279e145ffa22b3f1661c2bda7a3550a8413; workflow Test Coverage.
- Evidence: runs 50759645734, 50597277937, 50459902744; failed job records have null steps/log URLs; current log retrieval returned 404 BlobNotFound.
- Failure scenario/impact: test qualification remains unavailable; code regressions may go undetected.
- Reproducibility: repeated workflow failures observed; root cause not reproducible without runner diagnostics.
- Owner: repository/Actions administrator.
- Remediation: recover GitHub startup annotation/request ID and administrator-side Actions evidence; then classify and fix exact cause.
- Verification: open.

### AA-CI-003 — Default-branch CI trigger mismatch
- Severity: Medium. Confidence: high.
- Affected: tradingbot master; .github/workflows/trading-bot-ci.yml blob 61227b26f2c929598899a7213f0773ecc67ccfc2.
- Evidence: workflow push and pull_request branch filters are main/develop while repository default branch is master.
- Failure scenario/impact: this workflow does not automatically validate default-branch pushes or PRs targeting master.
- Reproducibility: statically evident in the workflow source; not dynamically tested.
- Owner: AlphaAlgo CI maintainer.
- Remediation: align triggers with the actual default branch after checking all workflows and intended release branches; add a workflow-trigger regression check.
- Verification: open.

### AA-SEC-002 — Bandit and Safety findings are non-blocking
- Severity: Medium. Confidence: high.
- Affected: tradingbot master; .github/workflows/trading-bot-ci.yml same blob.
- Evidence: both Bandit and Safety steps specify continue-on-error: true.
- Failure scenario/impact: scanner failures or detected vulnerabilities can leave the security job successful, weakening CI as a security gate.
- Reproducibility: source-level; no scanner was run.
- Owner: AlphaAlgo security maintainer.
- Remediation: separate advisory reporting from required gates; make tool execution failures blocking and define reviewed exception handling for findings.
- Verification: open.

### AEAN-CI-001 — Governance workflow startup failure
- Severity: High. Confidence: high for startup_failure; low on root cause.
- Affected: AEAN PR #13 head d21b96749886d3c5221cb801be63644fdcc974e1; governance workflow.
- Evidence: run 50883391378 ended startup_failure; jobs endpoint returned zero jobs.
- Failure scenario/impact: no committed tests ran; runner qualification is blocked.
- Reproducibility: repeated historical startup failures, including run 50778168450; current cause unknown.
- Owner: repository/Actions administrator.
- Remediation: obtain startup annotation/request ID and inspect repository/org Actions policy and administrator-side diagnostics.
- Verification: open.

### AEAN-RUNNER-002 — PyTorch wheel digest provenance not independently verified
- Severity: Medium. Confidence: high that the lock explicitly disclaims independent re-hashing.
- Affected: AEAN PR #13 branch agfii/secure-runner-bootstrap; .github/runner-requirements.lock blob 9261593f18c1dac166eb994e74d326458badbceb.
- Evidence: lock comment says torch CPU wheel SHA was copied from a published wheel-lock reference and has not been independently re-hashed; first successful runner install must verify the downloaded artifact.
- Failure scenario/impact: a hash lock only provides integrity relative to the supplied digest; unverified digest provenance weakens supply-chain assurance.
- Reproducibility: explicit in source comment; no wheel download or hash verification was performed.
- Owner: AEAN runner maintainer.
- Remediation: verify exact wheel bytes against an independently obtained official artifact digest and record provenance before accepting any test result. Do not silently trust the first download.
- Verification: open.

### AGFII-CTRL-002 — Duplicate dispatch race
- Severity: High. Confidence: high in source ordering; no dynamic reproduction.
- Affected: AppDeploy AGFII Research Control snapshot 1797455275182, backend/index.ts.
- Evidence: dispatcher sends GitHub workflow dispatches before updateTaskWithEvent performs conditional task-state update.
- Failure scenario/impact: overlapping supervisor invocations can dispatch the same queued task more than once.
- Reproducibility: source-level; no concurrency test executed.
- Owner: AGFII control-plane maintainer.
- Remediation: atomic queued-to-dispatching claim/lease before external side effect; durable idempotency key, dispatch intent, and crash reconciliation.
- Verification: open.

### AGFII-CTRL-003 — Missing dispatch credential is reported as successful handler execution
- Severity: Medium. Confidence: high.
- Affected: AppDeploy AGFII Research Control snapshot 1797455275182, backend/index.ts.
- Evidence: supervisor returns HTTP 200 immediately if GITHUB_RUNNER_DISPATCH_TOKEN is absent.
- Failure scenario/impact: cron success can be misread as successful task dispatch; queue may remain unprocessed without a visible blocked state.
- Reproducibility: source-level. Secret presence/value was not inspected.
- Owner: AGFII control-plane maintainer.
- Remediation: emit durable non-secret blocked state and distinguish handler success, dispatch attempt, accepted dispatch and observed workflow completion.
- Verification: open.

## Runner PR review

### AlphaAlgo PR #572
- Current branch workflow file blob: da715288e8eba40ea16cf5e77ab68743bc1dfeda.
- It validates exact PR number, same-repository head/base and exact current PR head SHA, checks out the immutable SHA, uses pinned action SHAs, contents:read, persist-credentials:false, a hash-locked minimal pytest environment, and emits an evidence artifact.
- Scope is one architecture-invariant test file plus compileall. No task_type input or routing table exists in the current file; PR description language about task-specific test sets is broader than the implementation.
- Concurrency group includes github.run_id, which is unique per run; it does not serialize duplicate dispatches for the same PR/task.
- No workflow run was returned for this PR head. It remains unqualified and draft.

### AEAN PR #13
- Current branch workflow file blob: 53c2cf453b7fa82f08b40bd79804e55f93c631ed.
- It has fixed task-type routing, exact PR identity/head checks, read-only permissions, pinned action SHAs, and a hash-locked requirements file.
- The torch wheel digest provenance caveat remains explicit in the lock.
- Concurrency group includes github.run_id, so it does not serialize repeated dispatches for the same task.
- Current PR-head run 50883391378 failed before jobs were created. No tests ran. PR remains draft.

## AppDeploy operations

Account overview as of 2026-12-22 08:23 EAT:
- Three applications returned; all are deployed.
- AGFII Research Control: app ID agfii-research-control-31jxoq, snapshot 1797455275182, status ready.
- ADI-OS Pattern Atelier apps: adi-os-pattern-atelier-h8y5dd and adi-os-pattern-atelier-94o4e9, both status ready.
- AGFII supervisor cron enabled every five minutes; latest status success, failure_count 0. This is handler status, not evidence of GitHub dispatch.
- AGFII frontend/backend debug logs query returned zero entries. The other two app status responses contained empty frontend/backend error arrays.
- Traffic: each app had 0 views on 2026-12-21 and 0 on 2026-12-20; percentage change is undefined.
- December account credits spent: 175.929542732. Monthly credits available: 787.152923623. Top-up balance: 0. These are platform credits, not currency.
- AGFII app December credits spent: 175.334018381. Both other apps reported 0.
- Deployment access is expired; deploy_app_allowed=false. No deployment was attempted.
- Revenue, unique users, uptime and external traffic are unavailable.

## Second-pass adversarial evaluation

Performed by the same coordinator, not an independent agent, external reviewer or statistically independent replication.

- AlphaAlgo CI qualification: REJECT — repeated pre-step failures, no test evidence.
- AEAN governance/runner qualification: REJECT — startup_failure with zero jobs.
- AlphaAlgo runner PR #572: INCONCLUSIVE — static controls improved, but no successful workflow and scope-description mismatch.
- AEAN runner PR #13: INCONCLUSIVE — no successful run and torch digest provenance open.
- AGFII dispatcher: REJECT for autonomous activation — atomic claim/idempotency unresolved.
- Neural architecture candidates: INCONCLUSIVE — no new qualifying experiments or independent replication.

## Execution accounting

- Tests executed in this audit invocation: none.
- Security scanners executed: none.
- Workflow dispatches: none.
- Repository code changes: none.
- AppDeploy changes/deployments: none.
- Credentials/secrets accessed or changed: none.
- Training/model-weight changes: none.
- Spend: $0.

## Resume pointer and next actions

1. Recover GitHub administrator-side startup annotation/request ID for AEAN run 50883391378 and prior startup failures.
2. Recover AlphaAlgo failed job logs or startup diagnostics for run 50759645734; do not classify root cause without them.
3. Correct the AlphaAlgo default-branch workflow trigger/security-gate design in a separate reviewed remediation PR only after confirming the complete workflow inventory and intended branches.
4. Independently verify the AEAN torch wheel digest provenance before any runner result is accepted.
5. Keep PRs #13 and #572 draft/unmerged until successful workflow execution and artifact inspection.
6. Design atomic dispatch claim/idempotency and crash-recovery tests for AGFII; do not deploy before review and explicit approval.
7. Keep neural training suspended and preserve NO-GO.

## Final decision

NO-GO. No release, architecture, trading, broker, production, or autonomous execution authority is qualified by this audit.
