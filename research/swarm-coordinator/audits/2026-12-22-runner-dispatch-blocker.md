# AGFII Control-Plane Dispatch Blocker — 2026-12-22

## Finding AGFII-CTRL-004

- Severity: High.
- Confidence: High for the current source/configuration state.
- Affected: AGFII Research Control snapshot 1797455275182; both repositories' default branches; workflow path `.github/workflows/agfii-secure-runner.yml`.
- Evidence:
  - The exact workflow path exists on AlphaAlgo branch `agfii/secure-runner-bootstrap` (blob `da715288e8eba40ea16cf5e77ab68743bc1dfeda`) and AEAN branch `agfii/secure-runner-bootstrap` (blob `53c2cf453b7fa82f08b40bd79804e55f93c631ed`).
  - GitHub Contents API returned 404 Not Found for that exact path on `master` in both repositories during this audit.
  - AppDeploy backend `backend/index.ts`, snapshot `1797455275182`, calls `GET /repos/{repo}/actions/workflows/agfii-secure-runner.yml` and returns early when the workflow is not active. It does not persist a blocked event or task error in that early-return path.
  - The same cron handler returns HTTP 200 after the candidate loop, including when dispatchTask returns early.
- Failure scenario: a queued task reaches the supervisor, but the workflow cannot be discovered as active because it is absent from the default branch. The task remains queued while the cron handler reports success. This is independent of whether the dispatch token is configured.
- Impact: repository execution is not currently dispatchable through the existing AppDeploy supervisor. The control plane's success signal is not evidence of work.
- Reproducibility: statically evidenced by exact default-branch 404s and backend control flow; no live task was submitted and no dispatch was attempted.
- Owner: AGFII control-plane maintainer and repository owners.
- Remediation: keep the runner PRs draft. Review and explicitly approve a minimal default-branch activation workflow or merge plan, preserving exact PR-head validation, fixed task routing, read-only permissions, immutable actions, hash-locked dependencies, and evidence artifacts. Then perform a harmless qualification dispatch and inspect the complete artifact before enabling research task dispatch. Do not bypass default-branch workflow requirements or widen permissions.
- Verification status: open; no workflow dispatch executed.

## Decision

This finding blocks autonomous repository dispatch. It does not authorize merging either runner PR or changing AppDeploy. The earlier duplicate-dispatch race (AGFII-CTRL-002) and false-success semantics (AGFII-CTRL-003) remain separate defects; resolving workflow availability alone does not resolve them.
