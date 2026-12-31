# AGFII bounded worker result — 2026-12-31

## Identity and immutable recovery
- Repository: `CodeCrazeCodeCrazeDev/tradingbot`, GitHub repository ID 1149706893, public, default branch `master`.
- Verified master HEAD/base: `2a956c9095b673a32bbedcbbad0f7f1a809f582f`.
- Created isolated branch from that exact base: `research/swarm-agfii/worker-20261231-studentt-nll-1043`. No existing research branch, master, production file, or AEAN repository modified.
- Stable handoff at recovery: `research/swarm-agfii/handoff-v1`, pointer blob `7a2018bcad4f78d55bf06d48e57ac09c0049dc2b`. It identified the 2026-12-29 stateful GRU TBPTT smoke as latest and recorded ARC-0044 not recovered, no licensed chronological data, no qualified architecture.
- Latest prior worker packet recovered: 2026-12-30 exact-resume test. Its deterministic synthetic GRU interruption/resume produced identical model SHA and loss sequence; 320,868 KiB peak RSS. This is engineering-only.
- Frozen gate: `research/nad_delivery/DELIVERY_GATE.md` at `6554ce180f00293bdc7fab8202a7bb8c3be74893`, blob `118f134043a1a0dd9e0c3132e62a325977909641`. It explicitly separates engineering-ready, trainable, trained, evaluated and qualified. Random-target optimizer steps do not count as training.
- Frozen backbone: `research/nad_delivery/agfii_backbone.py` at the same pinned commit, blob `0ec25a5238788d96f2cee735dd494d92de0541fd`. It provides causal Transformer/GRU plus joint Gaussian Cholesky output, but no Student-t head or stateful chunk-training interface.
- ARC-0044 source/archive pointer and data-use terms remain unrecovered. Repository code search returned no ARC-0044 hit; prior 2026-12-30 worker documented one exact archive-path recovery attempt returning 404. Do not repeat archive guessing or infer permission.

## Selected bounded deliverable
Implement and numerically validate a constrained Student-t NLL primitive for future probabilistic heads. This addresses a concrete distribution-output correctness gap without pretending that the unavailable financial dataset can be benchmarked.

Acceptance:
1. positive scale and degrees of freedom constrained above 2 (finite variance);
2. Student-t log density matches SciPy reference within 1e-10 at center, moderate, and extreme residuals;
3. finite gradients for location, scale and df parameters;
4. one CPU thread and peak process RSS below 1 GiB.

Falsifiers: parity error >= 1e-10, invalid parameter constraints, nonfinite gradients, or resource cap breach.

## Implemented and persisted
- `research/agfii_runs/20261231_studentt_nll_1043/student_t_nll.py`
- Blob SHA: `b496d46d1cd87489d7a270af97e817e4f0872fc9`
- Source commit: `fbd0f8475773f8bfec5b78ba12e8c6cbbbc04dc6`
- The head parameterizes scale as softplus(raw_scale)+1e-6 and df as 2+softplus(raw_df). The returned scale is the Student-t scale, not standard deviation; variance is scale² × df/(df−2).

## Executed numerical smoke
Runtime: PyTorch 2.10.0+cpu, SciPy reference, float64, one torch thread. Five residual values were tested: 0, 1, 8, 50, −50, with fixed location 0.2, raw scale −0.3, raw df 1.0.

| y | NLL | SciPy NLL | Absolute error |
|---:|---:|---:|---:|
| 0 | 0.4865020228761822 | 0.48650202287618205 | 1.67e-16 |
| 1 | 1.4551805810282834 | 1.4551805810282832 | 2.22e-16 |
| 8 | 9.260267546329793 | 9.260267546329793 | 0 |
| 50 | 17.221676810159867 | 17.221676810159863 | 3.55e-15 |
| −50 | 17.256169039307427 | 17.256169039307423 | 3.55e-15 |

- Maximum absolute parity error: 3.55e-15 (pass).
- All location/scale/df gradients finite (pass).
- Implied df: 3.3132616875; scale: 0.5543562445 (both valid).
- Test elapsed: 0.0471 s; peak process RSS: 350,976 KiB; threads: 1.
- This was a numerical primitive test only, not model training, fitting, forecasting or financial evaluation. No checkpointed weights were produced.

## Paper actually inspected
Jakub Michańków, “Forecasting Probability Distributions of Financial Returns with Deep Neural Networks,” arXiv:2508.18921, submitted 26 Aug 2025, version shown in retrieved record as v1. Full arXiv HTML text inspected (not merely abstract). URL: https://arxiv.org/abs/2508.18921. No DOI or peer-reviewed publication status was established from the inspected record. The page links source code at https://github.com/jmichankow/deep_learning_probability; its code license and the underlying market-data license/provenance were not verified. No code or data were reused.

Exact paper claims: CNN and LSTM forecast Normal, Student-t and skewed Student-t parameters using NLL; evaluation reports LPS, CRPS, PIT and VaR/ES checks over six equity indices, 2000–2021. It reports LSTM with skewed Student-t as strongest across several metrics and competitive with GARCH variants.

Critical limitations relevant to AGFII:
- The paper's narrative describes PIT p-values as evidence of improved calibration, yet reported values include very small p-values (for example 2.41e-07 and 5.08e-06), which are evidence against uniform PIT under the stated tests, not evidence of calibration. Its interpretation needs independent verification.
- The GARCH comparison table shown emphasizes VaR exceedance rates rather than a matched full probabilistic score comparison; this is insufficient to establish density superiority.
- The inspected HTML does not establish raw data vendor, point-in-time data availability, data license, or reproducible acquisition. A walk-forward description alone does not close those provenance gaps.
- Model capacity/training schedule (three-layer 128/64/32 LSTM, up to 300 epochs) is not a CPU-matched comparator to compact AGFII candidates.
- No code/model/data license was verified. The paper's results are a hypothesis source, not evidence transferable to AGFII.

Literature-to-hypothesis update:
- H-ST-01: Student-t is a candidate output family, not a default winner. Compare Normal vs Student-t with identical backbone/input, and compare neural Student-t against fitted GARCH-t and EWMA-t under identical information.
- H-DF-01: Learned df may improve tail calibration only if validation-selected df is stable across chronological regimes. Reject if it collapses to the boundary, oscillates across seeds, or fails held-out PIT/coverage and proper scores.
- H-SHIFT-01: Any adaptive calibration/abstention signal must use only forecast-time inputs and lagged, already-observed residuals; post-outcome features are leakage.

## Prior profiling evidence (recovered, not rerun)
A master commit diff for `2a956c9...` documents synthetic profiling from 2026-12-24:
- Student-t GARCH(1,1) fit: 0.2056 s / 148 iterations (seed 11), 0.2411 s / 174 (seed 23), 0.1992 s / 138 (seed 47), all optimizer success.
- GRU mean epoch times across three seeds: 0.2617, 0.3103, 0.3192, 0.3026 s; mean total training per seed 1.1938 s.
- MLP mean epoch times: 0.1092, 0.0954, 0.0782, 0.0830 s; mean total training per seed 0.3658 s.
- Whole synthetic experiment 6.7063 s; peak RSS 566,416 KiB.
- EWMA recursion O(n) per lambda, with four candidates reportedly validation-only.
These are prior recorded synthetic timings, not reproduced in this run and not evidence of financial superiority.

## Decision and next exact action
- Implemented: Student-t NLL primitive with constrained parameters and SciPy parity test.
- Executed: five-value numerical/gradient smoke; all checks passed.
- Not executed: GARCH/EWMA/MLP/GRU comparative forecasting, multi-seed training, Student-t learned-head training, real-world held-out evaluation, calibration/shift/abstention tests.
- Independently qualified: no. AGFII remains `NO_QUALIFIED_ARCHITECTURE`.
- No production changes, deployments, merges, trades, credentials or execution authority changed.

Next: obtain ARC-0044's immutable archive reference plus explicit data-use terms from its designated owner. If that cannot be recovered, select a public dataset only after confirming license, source provenance, point-in-time availability and redistribution/processing rights. Then freeze chronological train/validation/test and shift partitions before any GARCH-t/EWMA-t/HMM/MLP/GRU comparison. Use joint multi-horizon NLL, CRPS, PIT/PCE, conditional coverage, sharpness, cross-asset dependence, shift robustness and pre-outcome abstention; use time-block bootstrap confidence intervals. Do not use the paper's reported advantage as a prior winner.
