# AGFII Cross-System Audit — 2026-12-25

## Scope and evidence rules
Read-only inspection of GitHub repositories, workflow metadata/source, public GitHub status, and AppDeploy account/apps. No repository test execution, security scanner, training, live execution, credential operation, deployment, merge, or paid operation occurred in this run. AGFII is treated as the shared control/governance plane, not a separate repository. Historical findings are carried forward only where current evidence was rechecked.

## Repository identity and exact default refs
- AlphaAlgo: `CodeCrazeCodeCrazeDev/tradingbot`; public; default branch `master`; current master SHA `2a956c9095b673a32bbedcbbad0f7f1a809f582f`; commit 2026-12-24T07:25:05Z, message: remove accidentally default-branch AGFII profile artifact; parent `37eff96943e47f13d426314b99a2179f2ce36d51`.
- AEAN: `CodeCrazeCodeCrazeDev/aean-private`; **public**; default branch `master`; current master SHA `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`; latest default-branch commit 2026-12-09T15:58:22Z.
- Repository metadata reports admin/push permissions for the connected identity. This does not grant access to organization-level billing or all Actions administrator diagnostics.
- AlphaAlgo branch search returned pages 1 and 2 (200 branches) with another cursor; inventory remains incomplete. AEAN returned 66 branch entries and a continuation cursor; inventory remains incomplete. Relevant branches include AlphaAlgo `agfii/secure-runner-bootstrap`, `audit/agfii-system-audit-2026-12-18`; AEAN `agfii/secure-runner-bootstrap`, `infra/persistent-research-runtime-stage1`, `research/swarm-aean/worker-20261224-cosmic-interface-contract`.
- Open PRs include AlphaAlgo #572 (runner, draft), #573 (audit ledger, draft), #570 and #569 (AUTH-08 work, draft); AEAN #13 (runner, draft), #12 (runtime stage 1, draft), #11 (open, non-draft). No PR merged or modified in this run.

## Findings register (deduplicated)

### AGFII-REPO-PRIV-001 — High — CONFIRMED
- Affected: AEAN repository, default branch `master`, SHA `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`.
- Evidence: GitHub repository metadata says `visibility=public`, `private=false`, while the repository description calls it a private backup. The entire repository tree (1,236 entries) is publicly retrievable, including source and frozen evaluation artifacts.
- Scenario/impact: proprietary research, architecture, data schemas, unpublished methodology and internal operating details are exposed to anyone. No actual credential leak was established by this metadata/tree inspection.
- Reproducibility: direct repository metadata and recursive tree read.
- Owner: repository owner.
- Remediation: owner must decide whether the repository is intended to be private. If yes, explicitly approve a visibility change and separately audit forks, clones, caches and prior public history. No visibility change performed; explicit approval required.
- Verification: current public visibility confirmed; remediation not performed.

### AGFII-GOV-001 — High — CONFIRMED
- Affected: both repositories' `master` branches.
- Evidence: branch metadata for AlphaAlgo and AEAN reports `protected=false`; required status-check enforcement is off. AlphaAlgo ruleset endpoint returns ruleset `pey` with enforcement `disabled`; AEAN ruleset endpoint returns an empty list.
- Scenario/impact: direct pushes and unreviewed changes can bypass intended PR/CI controls. Failed CI does not prevent a default-branch change through branch protection.
- Reproducibility: current branch metadata and rulesets API.
- Owner: repository owner.
- Remediation: configure active rulesets or branch protection requiring PR review, required current CI checks, stale approval dismissal and appropriate bypass restrictions. Preserve an audited emergency bypass. Do not enable protection until the required checks are identified and actually functioning.
- Verification: absence of active protection confirmed. No settings changed.

### AA-CI-003 — Medium — CONFIRMED
- Affected: AlphaAlgo `.github/workflows/trading-bot-ci.yml` and `.github/workflows/test-coverage.yml`, master SHA above.
- Evidence: push and pull_request filters in both workflows list `main` and `develop`, not the actual default branch `master`. Security steps in `trading-bot-ci.yml` mark Bandit and Safety `continue-on-error: true`; lint steps also continue on error.
- Scenario/impact: master changes may not receive the expected validation; security scan failures do not fail the job.
- Remediation: separately reviewed trigger correction and explicit blocking policy for security checks, with documented exceptions and retained artifacts.
- Verification: static source inspection only; no workflow run caused by this audit.

### AGFII-RUNNER-003 — High — CONFIRMED FAILURE, ROOT CAUSE UNKNOWN
- Affected: AlphaAlgo secure runner and scheduled tests; AEAN secure runner/governance CI.
- Evidence: AlphaAlgo latest scheduled run `51544059817`, on master SHA `2a956c...`, failed on 2026-12-24T08:18:27Z. Unit Tests job `159299740339` and Nightly Full Test Suite job `159299740750` have `runner_id=0`, empty steps; remaining six jobs skipped. Run log endpoint returned an empty payload. Earlier AlphaAlgo runner runs `50883104405` and AEAN runs `50883382619` failed before steps. AEAN governance run `50883391378` had startup_failure and zero jobs.
- Scenario/impact: no reliable committed test evidence can be produced through the proposed runner path; dependent work can be falsely assumed validated.
- Reproducibility: run/job API records. No new dispatch was attempted.
- Owner: repository owner / GitHub Actions administrator.
- Remediation: obtain administrator-side startup annotation, runner eligibility/configuration evidence and GitHub correlation IDs; fix the actual cause before another bounded qualification run. Do not edit application code based on this symptom.
- Verification: failed jobs and skipped jobs confirmed; root cause unresolved.

### AGFII-CTRL-002 — High — OPEN, historical source evidence requires fresh runtime reproduction
- Affected: AGFII Research Control backend snapshot `1797455275182`.
- Prior source inspection found external dispatch before durable task-state update and no atomic lease/claim around dispatch. This can permit duplicate dispatch under concurrent ticks or crash/retry.
- Remediation: transactionally claim task with lease, unique idempotency key and durable intent; reconcile ambiguous external outcomes before retry.
- Verification: no concurrency or crash-injection test run in this invocation. Retained as open, not newly reproduced.

### AGFII-CTRL-003 — Medium — OPEN, historical source evidence
- Prior source inspection found missing dispatch token can be reported as HTTP 200 by the supervisor handler, conflating handler success with actual dispatch.
- Remediation: explicit blocked/error state and response semantics; event record must distinguish accepted, dispatched, running, completed and failed.
- Verification: no dynamic test run in this invocation.

## AlphaAlgo manifest spot-check
- `deploy/kubernetes/secrets.yaml` at master blob `bcb0437295d562ea4a75c5612f2a26040c9d50be` contains literal `REPLACE_WITH_...` placeholders, not actual credential values in this file.
- This is a single-file spot-check, not a repository-wide secret scan. No conclusion about other files, Git history, GitHub secret-scanning alerts or external credential reuse is made.

## CI and public infrastructure
- Latest AlphaAlgo run inspected: `51544059817`, Test Coverage, scheduled, failure; 2 of 8 jobs failed before runner assignment, 6 skipped. Run: https://github.com/CodeCrazeCodeCrazeDev/tradingbot/actions/runs/51544059817
- Latest AEAN run inventory returned `50883391378` governance startup_failure and `50883382619` runner failure (both 2026-12-21). No later AEAN run appeared in the latest 8 returned runs.
- GitHub official status page checked 2026-12-25: all systems operational; no incident reported for Dec 25. Prior Dec 22 Code Scanning/Quality incident was resolved at 16:43 UTC. This does not establish repository-specific runner root cause. Source: https://www.githubstatus.com/
- GitHub documentation confirms workflow_dispatch requires the workflow file to exist on the default branch: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows

## AppDeploy operations — read-only
Account snapshot as of 2026-12-25T05:51:02Z:
- Free plan; deployment access expired 2026-12-19T20:56:49Z; `deploy_app_allowed=false`.
- December credits spent: 245.551248854; monthly credits available: 717.531217501; top-up balance: 0; reset at 2026-12-25T15:58:11Z.
- AGFII Research Control app `agfii-research-control-31jxoq`: deployed/ready; version `1797455275182`; December app credits 245.274300381; views Dec 24 = 0, Dec 23 = 0.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-h8y5dd`: deployed; December credits 0; views Dec 24 = 0, Dec 23 = 0.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-94o4e9`: deployed; December credits 0; views Dec 24 = 0, Dec 23 = 0.
- Production status queries returned ready for all three. Debug-log queries returned zero error logs for all three. This is not proof of uptime or absence of unlogged errors.
- Revenue, unique users and external traffic unavailable.
- No app changes, deployments, setting changes or credit spend performed.

## Separate adversarial second-pass evaluation
This pass was performed by the same coordinator, not an independent agent, external reviewer or statistically independent replication.
- AEAN privacy posture: REJECT for safe publication assumptions; public exposure is established, but actual sensitive credential exposure is not established. Owner intent and full data/IP classification are missing.
- Default-branch controls: REJECT for release qualification; no active branch protection/ruleset was observed on either master.
- AlphaAlgo CI: REJECT as adequate default-branch protection; trigger filters omit master and scanner steps are non-blocking.
- Secure runners: REJECT for qualification; no runner started, no test steps executed.
- AGFII dispatcher: INCONCLUSIVE for runtime behavior in this run; previously observed ordering concern still requires concurrency/crash reproduction.
- Neural architecture candidates: INCONCLUSIVE; no fresh experiment, training or independent replication occurred.

## Changes and test accounting
- No source code, workflow, repository settings, secrets, credentials, deployment or model weights changed.
- No tests, builds, security scanners, training or runner dispatch executed.
- No worker was spawned or dispatched in this invocation.
- This document is a documentation checkpoint only.

## Resume pointer and next actions
1. Highest priority: owner decision on AEAN public visibility; do not change it without explicit approval.
2. Establish effective branch protections for both default branches, only after current CI checks are viable.
3. Obtain GitHub Actions administrator-side diagnostics for AlphaAlgo run `51544059817` and AEAN runs `50883382619`, `50883391378`.
4. Correct AlphaAlgo CI trigger/security-gate design on a reviewed isolated branch.
5. Reproduce AGFII dispatch race with deterministic concurrent tick and crash-between-dispatch-and-persist tests.
6. Keep all neural training and architecture promotion suspended until data rights, ethics, canonical ARC contracts, identifiability preflight and independent review are complete.

**Release/qualification: NO-GO retained.**
