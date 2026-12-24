# AGFII Student-t TBPTT synthetic screening — 2026-12-24

## Preregistered design
- DGP: synthetic Student-t GARCH(1,1), nu=6, omega=.04, alpha=.08, beta=.90; seeds 11, 23, 47; 2,800 points each.
- Chronological split: train [0,1800), validation [1800,2300), test [2300,2800).
- Candidate GRU: 12 hidden units, 579 parameters; Student-t location/scale/df head; 64-step chronological chunks; hidden state carried and detached at each boundary; four epochs.
- Nonrecurrent challenger: 32-lag MLP, 24 hidden units, 867 parameters.
- Controls: train-fitted Student-t GARCH(1,1); EWMA variance with lambda selected on validation from {0.90,0.94,0.97,0.99}, df=8.
- Primary metric: held-out one-step Student-t NLL. Test forecasts are rolling and use only observations available before each forecast. No test tuning.

## Results — held-out NLL (lower is better)
| Seed | GARCH-t | EWMA-t(df=8) | GRU-t | MLP-t |
|---|---:|---:|---:|---:|
| 11 | 1.48149 | 1.48991 | 1.51415 | 1.56048 |
| 23 | 1.76518 | 1.77174 | 1.82731 | 1.90217 |
| 47 | 1.90716 | 1.92168 | 2.00629 | 2.14645 |
| Mean | **1.71794** | 1.72778 | 1.78258 | 1.86970 |

The fitted GARCH-t control beat GRU-t by 0.06464 mean NLL and MLP-t by 0.15176. EWMA-t also beat both neural challengers. Reject these small neural configurations as winners on this synthetic DGP. This does not falsify neural forecasting generally.

## Engineering and resource evidence
- Runtime 6.7063 s; peak RSS 566,416 KiB; PyTorch CPU, one intra/inter-op thread.
- GRU loss decreased on all three seeds; per-epoch timings and optimizer/model checkpoints saved. MLP loss also decreased on all three seeds.
- Source SHA256: 4efa059bf215d91921ceb95847052b906cb247f91aa7c2d6a3931c7e4ac3fe3d
- Summary SHA256: 1ceb937dd2714462a3a926b1bf3f20242db4fe1f5ba378fa3e5595d6a2448769

## Repository recovery / blockers
- Current master pinned at base SHA ba04c279e145ffa22b3f1661c2bda7a3550a8413.
- ARC-0044 is absent from the recursive tree at this pinned master; GitHub code search for ARC-0044 returned zero matches. The exact ARC source/contract and its data/license terms remain unavailable.
- FNL handoff research/fnl_handoff/LATEST.json and coordinator branch research/swarm-coordinator/fnl-001-20261213 were not found in current master / visible branch listing.
- Reference source exists at commit 6554ce180f00293bdc7fab8202a7bb8c3be74893, blob 0ec25a5238788d96f2cee735dd494d92de0541fd. Frozen gate says engineering-ready, trainable, trained, evaluated and qualified are separate states; random-target optimizer steps are plumbing only. Prior smoke (d537d44dc87d831b08ec1ef3ec07911360a281ca) was random-target engineering smoke, not scientific training.
- Synthetic only; no market dataset, multivariate dependence, multi-horizon joint calibration, distribution-shift or abstention benchmark. Three seeds do not support generalization confidence intervals. Not independently reviewed or qualified.

## Literature-derived hypothesis and reversal criteria
- Michańków (2025), arXiv:2508.18921v2, DOI 10.48550/arXiv.2508.18921: CNN/LSTM distribution heads for Normal, Student-t and skew-Student-t; reports LSTM skew-t gains on six equity indices with LPS/CRPS/PIT and VaR checks. Full arXiv HTML inspected. It is an arXiv preprint, not verified peer-reviewed here. Limitations include 300-epoch model tuning and limited architecture scope; source-code and data licenses were not verified. Hypothesis: learned conditional df/scale may help only when the DGP has asymmetry or non-GARCH mechanisms; falsify if it fails against matched GARCH/skew-t on chronological real data.
- Salinas, Flunkert & Gasthaus (2017/2020), DeepAR, arXiv:1704.04110, DOI 10.1016/j.ijforecast.2019.07.001: global autoregressive RNN with likelihood heads and joint sample paths; paper experiments use Gaussian and negative-binomial, not Student-t. Full arXiv text inspected; peer-reviewed in International Journal of Forecasting. It motivates explicit state carry and multi-step scenario evaluation, but its demand datasets are not financial evidence.
- Huang, Ma & Michailidis (2026), PMLR 337:2244-2273, UAI 42: predict-then-update gated residual calibration using martingale certificates under temporal dependence/shift. Abstract/proceedings page inspected. Hypothesis for later work: only update calibration after outcomes arrive, with a gate that reverts to frozen backbone under uncertain shift. Do not implement before a real benchmark contract.
- No external pretrained model or data used. Run code and weights are original; PyTorch and SciPy are upstream dependencies. Tradingbot repository metadata reports no declared repository license.

## Decision / next action
Retain the chunked GRU as an engineering implementation only; validate TBPTT against full-sequence or overlapping-window reference gradients and check hidden-state staleness caused by optimizer updates between chunks. Next recover ARC-0044 exact immutable source and usage contract; if unavailable, select a lawful public daily-return benchmark with documented terms and preregister walk-forward multi-asset Student-t/cross-asset dependence, shift and abstention evaluation. No production interface or execution authority was changed.
