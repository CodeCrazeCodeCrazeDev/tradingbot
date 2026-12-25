# AGFII Cross-System Audit — 2026-12-24

## Scope and evidence boundary

Read-only audit of GitHub repository metadata, branch/PR state, workflow runs/jobs, selected workflow source, runner lock file, AppDeploy production source/status/logs, and public GitHub/PyTorch status/index information. No checkout, tests, scanners, training, deployment, broker access, or credential operations were performed in this invocation.

AGFII is treated as the cross-system programme/control plane, not a separate repository.

## Repository identity and current refs

- `CodeCrazeCodeCrazeDev/tradingbot`: public, default branch `master`, inspected SHA `ba04c279e145ffa22b3f1661c2bda7a3550a8413`, latest returned default-branch commit dated 2026-12-09T21:20:08Z.
- `CodeCrazeCodeCrazeDev/aean-private`: public, default branch `master`, inspected SHA `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`, latest returned default-branch commit dated 2026-12-09T15:58:22Z.
- AlphaAlgo branch search returned 100 names and continuation cursor `MTAw`; inventory is incomplete.
- AEAN branch search returned 66 branch names and continuation cursor `Njc`; inventory is incomplete until pagination is exhausted.
- Open PRs: AlphaAlgo #572 and #573 remain draft; AEAN #13 and #12 remain draft; AEAN #11 remains open and non-draft. PR #573 head remains `837e538bb8081be8bc1b3ac59b6a93e6d009992a` at inspection.
- AlphaAlgo master combined status contains Vercel failure target `https://vercel.com/codecrazecodecrazedevs-projects/tradingbot/5DTV61Qs4qjAEWNgrazCpR5ZexzE`; AEAN master returned no combined status entries. Absence of status entries is not a pass.

## New/updated findings

### AGFII-RUNNER-003 — High — confirmed pre-step runner failures, root cause unknown

Affected refs: AlphaAlgo runner branch `bdf603d27f71940ea28ff399428f57a78ca6ab9d`; AEAN runner branch `d21b96749886d3c5221cb801be63644fdcc974e1`.

- AlphaAlgo run `50883104405`, workflow `462937559`: `runner-smoke` and `validate-pr` failed; `execute` skipped. Job records had null log URLs and null steps.
- AEAN run `50883382619`, workflow `462937391`: same pattern; `execute` skipped.
- AEAN governance run `50883391378` concluded `startup_failure`; jobs endpoint returned zero jobs.
- AlphaAlgo scheduled run `51285265374` failed. Unit Tests job `158422537034` and Nightly Full Test Suite job `158422536537` failed; six dependent jobs skipped. Both jobs had null logs/steps.
- Four attempted AlphaAlgo job-log fetches returned HTTP 404 `BlobNotFound` during this invocation. New storage request IDs: `dda7ab49-401e-0067-5269-9306f7000000`, `4b93d917-c01e-00a2-5d69-932c12000000`, `1cbcd6e7-801e-00a3-0669-933fda000000`, `03d2032e-401e-0024-2669-9304cf000000`. These are storage request IDs, not confirmed GitHub Actions root-cause correlation IDs.
- Failure scenario: runner startup/provisioning fails before any step, preventing validation and execution. Impact: no trustworthy CI qualification.
- Reproducibility: repeated observed failures on the cited runs; root cause not reproducible without administrator diagnostics.
- Owner: repository owner / GitHub Actions administrator.
- Remediation: retrieve startup annotations, Actions settings, runner eligibility and GitHub-side request/correlation evidence; do not modify application source or repeatedly rerun without new diagnostics.
- Verification: open; no root cause confirmed.

### AA-CI-003 — Medium — default-branch CI trigger mismatch and non-blocking checks

Affected path: `.github/workflows/trading-bot-ci.yml` at master SHA `ba04c279e145ffa22b3f1661c2bda7a3550a8413`; also `.github/workflows/test-coverage.yml` at same SHA.

- Both workflows target push/PR branches `main` and `develop`, while repository default branch is `master`.
- `trading-bot-ci.yml` marks Black, isort, Flake8, Pylint, Bandit and Safety steps `continue-on-error: true` (security scanners also explicitly continue on error).
- `test-coverage.yml` has a daily schedule but push/PR filters also exclude `master`.
- Failure scenario: default-branch changes receive no intended push/PR checks from these workflows; scanner findings do not fail the job.
- Impact: false assurance and incomplete CI/security gating.
- Reproducibility: directly visible in workflow YAML; no workflow was executed.
- Owner: AlphaAlgo CI maintainer.
- Remediation: separate reviewed change to include `master`; make security gates blocking with explicit report artifact handling and controlled exception policy.
- Verification: open; static inspection only.

### AEAN-RUNNER-002 — Medium — wheel digest provenance still unverified

Affected path: `.github/runner-requirements.lock` at AEAN runner branch SHA `d21b96749886d3c5221cb801be63644fdcc974e1`, blob `9261593f18c1dac166eb994e74d326458badbceb`.

- Lock file explicitly states the PyTorch CPU wheel digest was copied from a published wheel-lock reference and has not been independently re-hashed.
- Public official PyTorch CPU index lists the matching PyTorch 2.14.1 CPU CPython 3.11 manylinux x86_64 wheel filename, but the retrieved index rendering did not expose the checksum for independent comparison.
- Failure scenario: an incorrectly sourced digest can pin an unintended artifact; hash locking alone does not prove publisher provenance.
- Impact: supply-chain trust gap in runner dependency installation.
- Reproducibility: declaration in lock file verified; mismatch not established.
- Owner: AEAN runner maintainer.
- Remediation: verify exact downloaded wheel bytes against digest in a controlled environment, independently verify publisher/provenance and record evidence before accepting runner test results.
- Verification: open; artifact bytes were not downloaded or hashed.

## Reaffirmed findings (not duplicated)

- AGFII-CTRL-002: dispatcher still lacks an atomic claim/lease before external workflow dispatch; concurrent cron invocations could dispatch the same queued task.
- AGFII-CTRL-003: missing dispatch secret path returns HTTP 200, so handler success can be confused with work dispatch.
- AGFII-CTRL-004: backend checks workflow activation before dispatch; runner workflow files remain on PR branches, not master. The PR descriptions themselves state default-branch activation is required.
- AEAN-STATE-001/002: positional field aliasing and missing observation-validity mask concerns remain open from prior static audits; no new AEAN model source was re-audited in this invocation.
- AA-OPS-001: AlphaAlgo master Vercel status is failure; underlying deployment logs were not available here.

## AGFII control-plane source verification

AppDeploy production snapshot `1797455275182`, `backend/index.ts`:
- Lines 152–215 show `dispatchTask` verifies all workflows are active, resolves master commit SHA, dispatches workflow, then updates task/event state.
- Lines 501–535 show `researchQueueTick` returns HTTP 200 immediately if `GITHUB_RUNNER_DISPATCH_TOKEN` is absent; otherwise polls one running task or selects queued/awaiting tasks and calls `dispatchTask`.
- No source changes were made. The concurrency race was not dynamically reproduced.

## Public status cross-check

GitHub Status page checked 2026-12-24: all systems, including Actions, reported operational; no incidents reported for Dec 24. The Dec 22 Code Scanning/Quality missing-runs incident was marked resolved at 16:43 UTC on Dec 22. This does not explain the repository-specific pre-step failures. Sources: https://www.githubstatus.com/ and https://www.githubstatus.com/history.

Official PyTorch CPU index lists the relevant `torch-2.14.1+cpu-cp311-cp311-manylinux_2_28_x86_64.whl` artifact, but this invocation did not establish the digest independently. Source: https://download.pytorch.org/whl/cpu/torch.

## AppDeploy operations — read-only

Three apps were returned; all deployment statuses were `ready`:
- AGFII Research Control `agfii-research-control-31jxoq`, snapshot `1797455275182`.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-h8y5dd`, snapshot `1795685441135`.
- ADI-OS Pattern Atelier `adi-os-pattern-atelier-94o4e9`, snapshot `1795622585928`.

All three had zero recorded frontend/backend errors and zero debug logs in the inspected queries. AGFII cron `research-queue-supervisor` is enabled every five minutes (Africa/Nairobi), last status `success`, failure count 0. This does not prove GitHub dispatch succeeded.

AppDeploy account snapshot at `2026-12-24T05:40:28.984Z`:
- December credits spent: 236.603777537.
- Monthly credits remaining: 726.478688818; reset at `2026-12-25T15:58:11.025Z`.
- Top-up balance: 0; free plan.
- AGFII app December credits: 235.57570344; other two apps: 0.
- Views for Dec 23: all three apps 0; previous day Dec 22: all three 0.
- Deployment access expired; `deploy_app_allowed=false`.
- Revenue, uptime, unique users and external traffic unavailable.

## Adversarial second-pass review

This is the coordinator's own second-pass review, not an independent agent, external reviewer or statistically independent replication.

- Runner PRs #572 and #13: REJECT for qualification; both push-triggered runs failed before steps.
- AlphaAlgo default-branch CI: REJECT as sufficient master coverage; triggers exclude master and scanner/lint steps are non-blocking.
- AEAN PyTorch dependency lock: INCONCLUSIVE; official index confirms artifact filename, not digest match or wheel-byte integrity.
- AGFII dispatcher: REJECT for autonomous activation; atomicity and blocked-state semantics remain unresolved.
- Neural architecture candidates: INCONCLUSIVE; no new experiments or qualifying data were produced.

## Work performed and not performed

- Performed: GitHub repository metadata, recent commit search, branch search, open PR search, commit statuses, selected workflow source and runner lock inspection, workflow run/job inspection, job-log retrieval attempts, AppDeploy app/status/log/source inspection, public GitHub status and PyTorch index lookup.
- Not performed: repository checkout, tests, security scanners, workflow dispatch, source remediation, PR merge, deployment, training, model-weight changes, data acquisition, reviewer recruitment, secret access/modification or spend.
- No worker was dispatched in this invocation.

## Release decision and resume pointer

Qualification remains `NO-GO`. No finding was technically closed.

Next prioritized action: recover GitHub administrator-side startup annotations and Actions request/correlation IDs for AlphaAlgo run `50883104405`, AEAN run `50883382619`, and AEAN governance run `50883391378`. Then correct the default-branch CI trigger/security-gate design in a separate reviewed branch. Do not activate runner PRs until the startup root cause and supply-chain verification gates are resolved.
