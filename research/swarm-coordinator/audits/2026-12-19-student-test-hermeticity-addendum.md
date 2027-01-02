# AGFII Student-t test hermeticity and evaluator correction — 2026-12-19

This note supplements and, where stated, supersedes the Student-t candidate evaluation in `2026-12-19-daily-audit-addendum.md`.

## Finding AGFII-TEST-001 — committed regression test imports a pinned backbone file absent from its own worker branch
- Severity: Medium (reproducibility/test-integrity blocker); confidence: High.
- Affected system/path: AlphaAlgo worker branch `research/swarm-agfii/student-t-verify-20261218-01`, test `research/swarm-agfii/runs/2026-12-18-student-t-verify/test_student_t_adapter.py`; imported dependency `research/nad_delivery/agfii_backbone.py`.
- Evidence:
  1. The committed test computes repository root and inserts `ROOT / "research/nad_delivery"` into `sys.path`, then imports `Backbone` from `agfii_backbone`.
  2. The exact file exists at pinned commit `6554ce1800...` with reported blob `0ec25a5238788d96f2cee735dd494d92de0541fd`.
  3. Read-only retrieval of that same path at the worker branch head returned HTTP 404. The test artifact does not itself pin, fetch, vendor or verify the referenced backbone commit/blob.
- Failure scenario / impact: running the committed pytest file from the worker branch as checked out fails at import before any assertions unless an operator manually adds the external pinned file. That manual assembly is not encoded in the test artifact, so the committed test is not hermetic or independently reproducible from its stated branch.
- Reproducibility: source-level path check performed in this audit; no pytest execution attempted.
- Owner: AGFII research worker / test maintainer.
- Remediation: make the test reproducible with a deterministic fixture or an explicit pinned dependency materialization step that verifies commit and blob SHA before import. Prefer a small fixture implementation if the test only needs the interface; otherwise encode the exact source acquisition and integrity check. Do not silently copy a mutable master file.
- Verification: unresolved. No source was changed.

## Adversarial evaluator correction

The Student-t/GRU candidate is **INCONCLUSIVE**, not yet ACCEPT_FOR_NEXT_SCREEN as a reproducible test package. The numerical assertions and synthetic smoke are described in the worker's immutable report, and the adapter source was read, but this coordinator did not execute them. The committed pytest test cannot currently run from its own worker branch because its pinned backbone dependency is absent there. The worker report itself correctly says pytest was not run as a suite. The direct worker-session checks remain useful reported engineering evidence, not independently replicated evidence.

A future test screen may proceed only after:
1. the dependency is materialized and SHA/blob verified by the test harness;
2. the committed pytest suite passes from a complete immutable checkout;
3. the worker reports exact checkout SHA, dependency blob, interpreter/package lock, command, raw output and resource limits;
4. statistical controls, lawful chronological data, preregistered OOS protocol, untouched confirmation and independent review are available.

No architecture is accepted or ranked. Synthetic training loss reduction is only a plumbing smoke and supplies no financial forecasting evidence.
