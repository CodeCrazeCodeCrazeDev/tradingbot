# Runner qualification addendum — 2026-12-18

## Exact PR state

- AEAN PR #13: open, draft; head `0efcca9963ce9303aa1d1767575fe871dafd0c90`; base master `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`.
- AlphaAlgo PR #572: open, draft; head `8b7fca6b2303ce07227486226617a42da7985d9d`; base master `ba04c279e145ffa22b3f1661c2bda7a3550a8413`.
- Both PRs remain draft and unmerged.

## Shared source findings — RUNNER-QUAL-001

Severity: High for activation; confidence: High.

Both exact workflow files were retrieved from their PR head commits:
- AEAN workflow blob `827a00884e0e9c51986d1d982a405d35a3de89dc`.
- AlphaAlgo workflow blob `b77c3a02943400498440d502add16e311ee5c542`.

Observed in both:
1. `task_type` is validated against an allowlist and written into the run manifest, but does not select a distinct command set or execution policy. Every allowed task type runs the same fixed workflow.
2. `target_sha` is validated only against `^[0-9a-f]{40}$`. No ancestry/reachability check verifies that it belongs to the approved `master` history, despite the input description saying it is on master.
3. `pytest` and `pytest-timeout` are installed without version pins. Python `3.11` is a floating patch-level selector. Actions are pinned to immutable commit SHAs; preserve that positive control.
4. No successful dispatch of either new runner workflow was found.

Positive controls to preserve: `permissions: contents: read`, immutable SHA checkout, `persist-credentials: false`, fixed command strings (no user-provided shell), bounded job timeouts, no broker credentials/secrets and short evidence retention.

## CI failure classification

- AEAN master run `48343061344`: event `push`, branch `master`, SHA `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`, conclusion `failure`. Job `148442592928` has zero recorded steps; direct log retrieval returned `BlobNotFound` / HTTP 404. It completed about four seconds after start. This is a pre-step job/workflow execution failure by observed shape; exact root cause is unknown.
- AEAN PR #13 run `49904739290`: event `pull_request`, workflow `.github/workflows/governance-ci.yml`, conclusion `startup_failure`, zero jobs. This is a Governance and Contract CI check on PR #13, **not** a dispatch of the new secure-runner workflow.
- AlphaAlgo PR #572 head has no associated `pull_request` Actions run in the connected GitHub response. Its inspected combined status contained a Vercel failure; that is not Python test evidence.
- The new secure-runner workflows are `workflow_dispatch` only. Neither has a verified successful dispatch.

No cause is inferred from the absence of logs. Do not label these as test assertion failures.

## Reviews recorded

- AEAN PR #13 review comment: `6407272975`.
- AlphaAlgo PR #572 review comment: `6407273512`.

Both reviews request task routing, approved-ref ancestry enforcement, exact dependency/interpreter pins, successful workflow dispatch and a complete immutable evidence manifest. Neither review approves or activates a runner.

## Closure gate

Keep #13 and #572 draft until all are true:
- every allowed task type maps to an explicit reviewed command policy and tests prove routing;
- unrelated but syntactically valid SHAs are rejected, and approved SHA ancestry is enforced;
- interpreter and dependency resolution are reproducible and pinned;
- successful workflow dispatches run against approved immutable SHAs;
- artifacts include exact commit, environment/dependency versions, task policy, command results, exit codes and worktree state;
- no broker credentials or execution authority are present.

No workflow execution, code modification, merge or activation occurred in this audit.
