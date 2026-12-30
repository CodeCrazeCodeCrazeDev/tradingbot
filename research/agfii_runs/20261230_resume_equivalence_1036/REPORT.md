# AGFII bounded worker result — 2026-12-30

## Identity and recovered state
- Repository: `CodeCrazeCodeCrazeDev/tradingbot` (GitHub repository ID 1149706893; default branch `master`).
- Verified base commit: `2a956c9095b673a32bbedcbbad0f7f1a809f582f`; fetched commit metadata confirms it is the master head referenced by the prior 2026-12-29 report.
- New isolated branch: `research/swarm-agfii/worker-20261230-resume-equivalence-1036`, created from that exact SHA. No existing branch was modified.
- Stable handoff `research/fnl_handoff/LATEST.json` on `research/swarm-agfii/handoff-v1`: blob `7a2018bcad4f78d55bf06d48e57ac09c0049dc2b`; latest pointer names the 2026-12-29 TBPTT detach smoke, worker commit `bf831e8c57c4c00d39946b6cc20d61dc83f4eaf0`, source commit `d057f63a7d4c11e6935803ec8fce7b40bd259872`. It states ARC-0044 NOT_RECOVERED, no licensed chronological data, no qualified architecture.
- Frozen reference at `6554ce180f00293bdc7fab8202a7bb8c3be74893`: `research/nad_delivery/agfii_backbone.py`, blob `0ec25a5238788d96f2cee735dd494d92de0541fd`. Transformer/GRU probabilistic interface emits joint Gaussian parameters, but has no stateful chunk-training API; its smoke is random-tensor plumbing only.
- Frozen gate file cited by prior checkpoint: `research/nad_delivery/DELIVERY_GATE.md`, blob `118f134043a1a0dd9e0c3132e62a325977909641`. Promotion categories remain separate: engineering-ready, trainable, trained, evaluated, qualified.
- ARC-0044: path and immutable archive pointer remain unrecovered. A single exact candidate-path check returned 404; no data or license authorization is inferred.

## This work unit: exact TBPTT resume
**Question:** does a mid-epoch checkpoint preserve the numerical training trajectory when a chronological GRU run is resumed?

**Acceptance:** uninterrupted and interrupted/resumed training must produce bit-identical model-state SHA and exactly equal recorded loss sequence; hidden state, cursor, model, optimizer and RNG states must be restored. Falsifiers: hash mismatch, loss mismatch, nonfinite loss, or >1 GiB peak RSS.

**Executed test:** PyTorch 2.10.0+cpu, one thread, synthetic deterministic tensors (T=128, chunk=16), GRU hidden width 8, seed 93012026, eight chronological chunks. Interrupted after chunk 4, checkpointed model/optimizer/hidden/cursor/PyTorch RNG/Python RNG, resumed to completion.
- Uninterrupted and resumed model SHA-256: `f7cb94b8e0a812ce3bd258dcac74ca90c533e3f5bab80a4565413dfff98f66de` (exact match).
- Loss sequences equal: true; all losses finite: true.
- Elapsed: 1.9742 s; peak RSS: 320,868 KiB; threads: 1.
- Checkpoint: 21,269 bytes.
- Source SHA-256: `81ec36958ec56f5d7babe15039e6d3ab1df87585ed75069a71eb987644f8c1e2`.
- Result JSON SHA-256: `c96c6bc9c1c912fecfa791e8477b25cbe247fb9e5dbba285707826cfca66011e`.
- Local run directory: `/tmp/agfii_resume_20261230_1036` (ephemeral). The source and report are persisted on this worker branch.

This is a narrow engineering result, not a scientific forecasting result. It demonstrates exact resume in a deterministic synthetic setup. It does not validate optimizer stochasticity under nondeterministic kernels, multi-seed training, forecast quality or finance.

## Existing profiling evidence recovered
A fetched commit diff at master HEAD `2a956c9...` records the 2026-12-24 profile addendum:
- Student-t GARCH(1,1) fit: 0.2056 s / 148 Nelder-Mead iterations (seed 11), 0.2411 s / 174 (seed 23), 0.1992 s / 138 (seed 47), all success.
- GRU mean epoch times across three seeds: 0.2617, 0.3103, 0.3192, 0.3026 s; mean total training per seed 1.1938 s.
- MLP mean epoch times: 0.1092, 0.0954, 0.0782, 0.0830 s; mean total per seed 0.3658 s.
- Whole experiment 6.7063 s; peak RSS 566,416 KiB.
These are prior synthetic-run timing records, not independently reproduced in this cycle and not financial benchmark qualification.

## Paper-driven hypothesis registry
1. Chen et al., “Calibration of Time-Series Forecasting: Detecting and Adapting Context-Driven Distribution Shift,” KDD 2024, DOI 10.1145/3637528.3671926, arXiv:2310.14838, submitted 23 Oct 2023; ACM peer-reviewed conference publication. Full HTML paper inspected. Authors report residual/context mutual-information shift detection and sample-level contextualized adapter; their experiments span seven forecasters/eight real-world datasets and report 8.7–15.1% average improvement in detected severe-CDS cases. Limitations for AGFII: contextual selection and fine-tuning can leak if any sample uses contemporaneous/future labels; results are not financial evidence; adaptation may trade sharpness for coverage. Code/data licenses were not established from inspected source; no artifacts reused.
   - Hypothesis: a residual-context shift score computed only from past, already-verified forecasts can gate a small calibration adapter. Compare with static calibration and EWMA/GARCH-t using identical history. Reject if block-held-out joint NLL/CRPS or conditional coverage fails to improve, or if any feature uses post-forecast outcomes.
2. Adler et al., “Beyond Accuracy: Are Time Series Foundation Models Well-Calibrated?”, ICLR 2026, final proceedings manuscript in PMC, available 12 Aug 2026. Full PMC HTML inspected. Study of five TSFMs/two baselines across six univariate datasets; finds TSFMs generally better calibrated and not systematically over/under-confident, but WQL/CRPS combine sharpness and calibration and can mis-rank calibration. Authors find Student-t/quantile/mixture heads broadly similar in calibration and Gaussian head worse in their tested settings. This conflicts with a simplistic “Student-t necessarily wins” hypothesis. DOI/license not confirmed in inspected metadata; no model/data reused.
   - Hypothesis: Student-t is a candidate, not a default winner. Compare distribution head calibration separately from sharpness; include PIT/PCE and conditional coverage alongside proper scores. No transfer from general TSFM datasets to finance is assumed.

## Architecture and benchmark decision
- Continuous probabilistic latent state and multiscale recurrence remain proposed hypotheses only. Keep a small state-space/GRU latent state only if it beats matched EWMA/GARCH/HMM on validation, survives scale/regime shift, and improves conditional calibration.
- Freeze chronological train/validation/test and shift partitions before tuning. Evaluate joint multi-horizon log score, CRPS, PIT/PCE, 50/80/95% conditional coverage, sharpness, cross-asset dependence, shift robustness and abstention. Use moving-block bootstrap confidence intervals; no IID row bootstrap.
- Matched controls: fitted GARCH-t, EWMA-t, HMM, adaptive linear, MLP and GRU; equal observed information and validation tuning budget. Student-t output must not be declared superior absent held-out multi-seed evidence.
- Abstention must depend only on forecast-time uncertainty/shift signals, never outcomes not yet observed.

## Blockers and remedies
- **Data/license (critical):** ARC-0044 immutable archive identity and explicit usage terms unavailable. Remedy A: one targeted recovery of the exact archive pointer/manifest from the designated archive. Remedy B: pivot to a documented public dataset with explicit license and point-in-time availability. Do not fabricate ARC-0044 or use private market data without authorization.
- **Scientific design:** no frozen AGFII financial benchmark contract with verifiable point-in-time source is recovered in this cycle. Freeze it only after data provenance is resolved.
- **Infrastructure:** connector and CPU container were available; no cloud runner required.
- **Persistence:** worker-specific branch is durable; stable handoff remains sole-writer controlled and was not edited.

## Status
- Implemented: standalone deterministic mid-epoch resume equivalence test.
- Executed: one synthetic seed, one interruption/resume, exact hash and loss equivalence, resource cap passed.
- Not executed: new GARCH/EWMA/Student-t comparison, new neural training, licensed financial benchmark, multiple scientific seeds, held-out real-world test.
- Independently qualified: no. AGFII remains `NO_QUALIFIED_ARCHITECTURE`.
- Production changes, merges, deployments, live trades and AEAN edits: none.

## Exact next action
Recover ARC-0044 immutable archive pointer and data-use terms (one targeted attempt). If unavailable, identify and document an explicitly licensed public chronological multi-asset benchmark, then freeze train/validation/test and shift partitions before running GARCH-t, EWMA-t, HMM, MLP and GRU challengers. Extend exact-resume testing to multi-seed checkpoint continuation only after data/benchmark gate is closed.
