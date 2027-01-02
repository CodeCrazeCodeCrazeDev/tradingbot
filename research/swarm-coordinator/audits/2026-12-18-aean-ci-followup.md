# AEAN CI follow-up — 2026-12-18

Supplement to `2026-12-18-cross-system-audit.md` and AEAN issue https://github.com/CodeCrazeCodeCrazeDev/aean-private/issues/14.

- Default-branch `Governance and Contract CI` run `48343061344` failed on `master` SHA `d13c1b5b4ac60c2d3623ada91315e3b1f3a19e0b`. Job `148442592928` has no steps exposed. Direct log retrieval returned `BlobNotFound` / HTTP 404 at 2026-12-18T05:03:58Z.
- AEAN runner PR #13 head `0efcca9963ce9303aa1d1767575fe871dafd0c90` has `pull_request` run `49904739290` with conclusion `startup_failure`; the jobs endpoint returned an empty list.
- AEAN runner PR #12 head `b7b9ad494844a8191814b3071449c81bdffe4041` has no associated `pull_request` workflow run in the connector response.
- AlphaAlgo runner PR #572 head `8b7fca6b2303ce07227486226617a42da7985d9d` also has no associated `pull_request` workflow run in the connector response.

These are evidence gaps, not proof of source defects. Preserve the PRs as draft until workflow startup and logs are recovered and the exact pinned checks pass.
