# AGFII bounded research unit — 2026-12-16

## Identity and recovery
- Repository: `CodeCrazeCodeCrazeDev/tradingbot`.
- NAD source commit `6554ce180f00293bdc7fab8202a7bb8c3be74893`; smoke commit `d537d44dc87d831b08ec1ef3ec07911360a281ca`.
- Source blob `research/nad_delivery/agfii_backbone.py`: `0ec25a5238788d96f2cee735dd494d92de0541fd`.
- Current master: `ba04c279e145ffa22b3f1661c2bda7a3550a8413`. Existing handoff branch head before this run: `9aadb42d6830453b8d02ff659057a6e244efcbc4`.
- FNL-001 charter, protocol and results read. Coordinator owns WM-V2 input/scenario audit; this worker owns forecasting track.
- ARC-0044: absent from recursive trees at pinned NAD commit, current master and current handoff branch. Targeted commit search returned no ARC-0044 commit. Contract/source unresolved; do not invent its contents.

## Existing evidence recovered
- Chunked GRU run `agfii_chunk_gru_20261216T1844`: 3 seeds, 2 epochs, 24 chronological chunks/epoch, chunk length 32, hidden state carried within epoch and detached at every chunk boundary. Per-seed shifted validation Student-t marginal NLL: 1.47332, 1.34941, 1.31503; mean 1.37925; mean marginal 90% coverage 0.8859; 2,238 parameters; one thread; peak RSS 369,184 KiB. All six epoch checkpoints verified against SHA256SUMS and load with model/seed/epoch metadata. Synthetic only; no statistical comparator or joint covariance.
- Archived B01 diagonal-decay comparison remains FAIL. Its own gate required >=0.01 improvement over EWMA and fixed decay with lower 95% t CI >0. Mean NLLs: B 9.62282, EWMA 9.61717, fixed .5 9.63010. Do not repeat.

## Executed competitive synthetic screen
- Preregistered before run. Three seeds (136021–136023), three epochs, common synthetic generator, chronological train/validation split, 16-step input, two forecast horizons x three assets, Student-t(df=5) independent marginal NLL, Adam lr .003, 39 optimizer steps per model/seed.
- A causal Transformer: 18,124 params; mean validation NLL 1.66010; mean marginal 90% coverage 0.9187.
- C GRU: 38,988 params; mean validation NLL 1.65514; mean marginal 90% coverage 0.9203.
- F feature-conditioned MLP residual-scale challenger: 15,308 params; mean validation NLL 1.69871; mean marginal 90% coverage 0.8709.
- Paired NLL difference (first minus second), n=3 seeds: A-C +0.00496, 95% t CI [-0.00937,+0.01930]; A-F -0.03862, CI [-0.06229,-0.01494]; C-F -0.04358, CI [-0.08147,-0.00569]. A-C inconclusive and below preregistered >=0.01 meaningful gain. F underperforms and undercovers. No promotion.
- Max measured RSS 433,676 KiB (<1 GiB); one CPU thread. Mean training wall time 1.56s A, 1.51s C, 0.94s F. Validation latency is microbenchmark-only, not production performance.
- The outer command timed out after 8/9 calls; remaining jobs were resumed separately under 15s timeouts. All 9 model/seed runs completed and checkpoint JSON/weights exist locally.

## Limitations / gates not met
- Synthetic only; no GARCH, EWMA, HMM matched fit in this run; no separate untouched test; no ablation; independent marginal Student-t only, not joint covariance; no financial reasoning or real-world data. This is not the frozen NAD joint benchmark.
- Reference `Backbone` is a per-time-step joint Gaussian output with Cholesky scale; `distribution()` uses final step only. It has no Student-t df, provenance/time-cutoff metadata, calibrated abstention or native read-only API. Engineering smoke is not scientific training.
- No model family qualified. Keep production and execution authority untouched.

## Literature inspected and hypothesis
1. Albert Gu, Karan Goel, Christopher Ré, “Efficiently Modeling Long Sequences with Structured State Spaces,” arXiv:2111.00396 (2021), ICLR 2022, DOI 10.48550/arXiv.2111.00396. Full OpenReview PDF inspected. S4's normal-plus-low-rank parameterization enables recurrent and convolutional representations with near-linear sequence complexity; long-range benchmark gains do not prove finance gains. Hypothesis: stable continuous-time/diagonal SSM latent with learned time step and multiscale readouts may help under irregular bar spacing. Falsify if it fails matched GRU/Transformer/EWMA/GARCH validation joint scores or worsens calibration under time-step perturbation. Official code repository Apache-2.0 per existing handoff; no code or weights copied.
2. Mouxiang Chen et al., “Calibration of Time-Series Forecasting: Detecting and Adapting Context-Driven Distribution Shift,” arXiv:2310.14838 (2023), KDD 2024, DOI 10.1145/3637528.3671926. Full article text inspected. Reconditionor uses residual-context mutual information; SOLID adapts prediction head from preceding context-similar samples; reports 7 models/8 datasets. Practical detector assumes Gaussian residuals; online adaptation must use only labels available before prediction. Hypothesis: prequential context-conditioned calibration and abstention may reduce conditional tail miscoverage without changing backbone. Falsify on leakage, unstable thresholds or no chronological validation lift. No code/data reused.

## Next action
Recover ARC-0044 exact immutable path/branch from coordinator archive. Then build common joint multivariate Student-t head (learned df + positive-definite scale) and run A/C plus fitted GARCH/EWMA/HMM controls on the same chronological folds, as-of data and compute budget. Verify lawful real-market data license before use; otherwise remain synthetic and non-qualifying. Require >=0.01 paired NLL gain with lower 95% CI >0, tail calibration not degraded, separate untouched confirmation and independent review before promotion.
