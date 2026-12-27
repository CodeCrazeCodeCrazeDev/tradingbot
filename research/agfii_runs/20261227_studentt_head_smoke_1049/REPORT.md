# AGFII bounded worker cycle — 2026-12-27

## Provenance and isolation
- Repository: CodeCrazeCodeCrazeDev/tradingbot (GitHub repo ID 1149706893; default branch master).
- Base SHA verified from the current handoff: 2a956c9095b673a32bbedcbbad0f7f1a809f582f.
- New isolated worker branch: research/swarm-agfii/worker-20261227-studentt-head-smoke-1049.
- No existing research branch modified; no production files, AEAN repository, deployment, merge, live trade or credential touched.
- Prior pinned backbone reference: 6554ce180f00293bdc7fab8202a7bb8c3be74893; source blob 0ec25a5238788d96f2cee735dd494d92de0541fd.
- Frozen NAD screening contract blob: 8a5b29da7a6b2ff876ddfcf204aa9bae9ad86458 (per 2026-12-26 worker checkpoint).

## Recovery
- Read stable handoff at research/swarm-agfii/handoff-v1: blob 7e8c58b0cff96c0ed50adb873b4804f0d3836c09.
- Latest worker report: research/agfii_runs/20261226_tbptt_resume_1009/REPORT.md (blob b98d4f96051d94b638f2bc3f6b485edd4a1a84ee).
- Latest verdict: TBPTT gradient-scope and exact optimizer/model/hidden resume toy smoke PASS; ARC-0044 NOT RECOVERED; no licensed chronological data; NO_QUALIFIED_ARCHITECTURE.
- ARC-0044 exact source, contract and immutable archive pointer still unavailable. Candidate ARC paths and branch search did not resolve it. This is an evidence gap, not proof the archive does not exist.
- Frozen NAD screening gate from prior worker: >=0.01 nat/observation validation joint-NLL improvement over best statistical control; paired seed-level 95% CI lower bound >0; no material tail calibration/CRPS/shift risk-coverage deterioration; beat parameter-matched MLP or document Pareto advantage; >=3 screening seeds. Confirmation data remains untouched.
- Prior synthetic scalar Student-t screen remains rejected for neural winner: mean held-out NLL GARCH-t 1.71794, EWMA-t 1.72778, GRU-t 1.78258, MLP-t 1.86970 (three seeds). Do not rerun as if it were new evidence.

## New bounded experiment: Student-t head and chronological TBPTT plumbing
Preregistered engineering acceptance: (1) 1 CPU thread; (2) short chronological chunks with hidden state carried and detached after each optimizer step; (3) finite gradients/loss; (4) strictly positive scale and df > 2; (5) output shape matches next-step targets; (6) peak RSS <1 GiB. Falsifier: any failed assertion, nonfinite gradient, invalid distribution parameter or resource breach.

- Source: studentt_tbptt_head_smoke.py
- Source SHA-256: e20ed6789fba60ade2ad2dbf47aac0d90b187493bf5e905410eff1adc1cad584
- Environment: Python 3.13-compatible runtime, PyTorch 2.10.0+cpu, one thread.
- Synthetic data: 96-step, two-channel Gaussian innovations with a deterministic variance multiplier after t=48; 95 one-step pairs; chunk length 16; seed 20261227.
- Model: GRU hidden=12, diagonal independent Student-t location/scale head with learned df constrained >2; 713 parameters.
- Executed: six chronological chunks; all gradient/finite/distribution-shape assertions passed; hidden detached after every chunk; observed per-chunk NLL [3.10394, 3.35672, 3.90036, 6.28839, 6.25616, 6.72090].
- Runtime about 0.019 s; peak RSS about 374 MiB.
- Result: PASS_TOY_ENGINEERING_SMOKE_ONLY. The rising chunk losses across the synthetic variance break are not evidence of shift adaptation; the model is not calibrated or evaluated.

## Critical interface audit
The pinned reference backbone outputs a multivariate Gaussian via a Cholesky factor. It does not currently expose a Student-t joint distribution, a learned degrees-of-freedom parameter, or a chunked stateful training API in its forward interface. A Student-t benchmark therefore needs a separately versioned distribution head and explicit stateful training adapter; do not silently relabel the reference Gaussian as Student-t. This cycle implements only a small diagonal Student-t GRU plumbing prototype, not a replacement backbone.

## Literature-to-hypothesis registry update
1. Zijian Li et al., “Online Time Series Forecasting with Theoretical Guarantees,” NeurIPS 2025, DOI 10.52202/085713-4480. Full 45-page proceedings PDF inspected. Paper claims latent shift variables can tighten Bayes risk under stated identifiability assumptions and develops a model-agnostic latent/temporal-decoder blueprint. Key limitations for AGFII: theorem assumptions (including injectivity/continuity/sparsity) may not hold in financial returns; empirical support includes synthetic and general benchmarks, not proof of financial benefit. Code/data license not established from inspected proceedings; no code/data reused. Hypothesis: continuous latent state is worth testing only if it improves validation joint NLL and regime-conditional calibration beyond GARCH/HMM and a matched recurrent model; ablate latent state and adjacent-observation estimator.
2. Echo Diyun Lu et al., “Adaptive Regime-Switching Forecasts with Distribution-Free Uncertainty: Deep Switching State-Space Models Meet Conformal Prediction,” arXiv:2512.03298v1, submitted 2025-12-02. Abstract only inspected this cycle. Proposes deep switching state-space forecasting with ACI/AgACI conformal wrappers and reports near-nominal marginal coverage with competitive band efficiency on synthetic and real datasets. Peer review not established. An external ResearchGate listing indicates CC BY 4.0, but canonical arXiv license was not verified; do not reuse code/data. Hypothesis: compare a post-hoc adaptive conformal wrapper against frozen static conformal and GARCH scale correction, scoring local high-volatility coverage and risk-coverage under chronological shift.
3. Tingting Wang, Yunyi Zhang, Benyou Wang, “ProbRes: Volatility Learning for Probabilistic Time-Series Forecasting,” arXiv:2606.02117, submitted 2026-06-01. Abstract only inspected; peer review and code/data licenses not established. Claims architecture-agnostic residual volatility learning and resampling can improve probabilistic calibration under heteroskedasticity. Hypothesis: test a post-hoc volatility-residual calibration layer before adding backbone complexity; falsify if no conditional coverage/CRPS gain over fitted GARCH scale correction.

## Blocker classification and remedy comparison
- Data/license/contract blocker: ARC-0044 immutable archive and terms unavailable; no verified authorized financial dataset in recovered handoff.
- Coordination/persistence: handoff branch exists; stable pointer must be updated by its sole writer after this worker artifact commit.
- Remedy A: continue guessing ARC paths/archives. Rejected after targeted path and branch lookup because it produces no evidence and risks wrong dataset selection.
- Remedy B: use a public market dataset immediately. Not authorized yet because provenance, redistribution/license and exact timestamp/adjustment policy are not verified.
- Safe action taken: synthetic engineering smoke only; preserve statistical controllers and frozen gates.

## Decision
- Implemented: isolated diagonal Student-t GRU head + chunked training smoke source.
- Executed: toy smoke passed under one thread and <1 GiB RSS.
- Not executed: real-data Student-t comparison, fitted GARCH/EWMA benchmark, multivariate joint score, multiple-seed held-out confirmation, confidence intervals, calibration/abstention benchmark.
- Independently qualified: none. Overall architecture remains NO_QUALIFIED_ARCHITECTURE.
- No market inference, execution authority or trading interface was added. Research output remains read-only and non-authoritative.

## Exact next action
Recover ARC-0044 archive pointer plus data-use terms from its canonical coordinator archive, or obtain explicit approval for a named public dataset with verifiable license and point-in-time provenance. Then integrate TBPTT adapter against complete pinned source and run the frozen joint multi-asset × multi-horizon Student-t benchmark with GARCH-t, EWMA-t, HMM, MLP and GRU challengers, volatility-conditional PIT/coverage, CRPS, shift and abstention metrics. Keep confirmation split untouched.


## Additional numerical correctness check
- Compared the handwritten diagonal Student-t log-density against `torch.distributions.StudentT.log_prob` over a fixed random tensor (3 × 5 × 2), including broadcast degrees of freedom.
- Maximum absolute log-density error: 4.76837158203125e-07; assertion threshold 2e-6; PASS.
- This validates only the univariate density formula used per channel. It does not validate a multivariate joint Student-t, dependence structure, calibration or forecasting skill.
