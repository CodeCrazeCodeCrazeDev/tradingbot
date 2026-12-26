# AGFII worker run — 2026-12-26 — TBPTT gradient scope and resume

## Provenance
Repository CodeCrazeCodeCrazeDev/tradingbot, ID 1149706893. Default branch master. Base SHA verified from latest AGFII handoff before branch creation: 2a956c9095b673a32bbedcbbad0f7f1a809f582f. Isolated worker branch: research/swarm-agfii/worker-20261226-tbptt-resume-1009. Prior handoff pointer blob read: f8e9c5bb9fcb5027dfffc9c1c489951d703cdec5. Pinned backbone reference: 6554ce180f00293bdc7fab8202a7bb8c3be74893, source blob 0ec25a5238788d96f2cee735dd494d92de0541fd. NAD frozen contract recovered by blob SHA 8a5b29da7a6b2ff876ddfcf204aa9bae9ad86458.

## Work unit
Test the missing TBPTT gradient-boundary and exact optimizer checkpoint-resume invariants. This deliberately does not repeat the rejected synthetic Student-t ranking.

## Preregistered acceptance and falsifiers
Pass only if: hidden state detached; chunk-2 backward does not alter chunk-1 input gradients; current chunk and model gradients finite; restoring model + optimizer + detached hidden after chunk 1 gives exactly identical next-chunk loss, hidden state and updated parameters; one thread; peak RSS <1 GiB. Any leakage, nonfinite values, mismatch or resource breach falsifies.

## Executed results
- Python 3.13.5; PyTorch 2.10.0+cpu; one thread.
- Fixed-seed synthetic input [1,24,3], chronological chunks length 8.
- Hidden detached: true.
- Prior chunk input gradient unchanged after chunk-2 backward: true.
- Current chunk and model gradients finite: true.
- Chunk 1 loss uninterrupted/restored: 0.3909969627857208 / 0.3909969627857208.
- Chunk 2 loss uninterrupted/resumed: 0.2730451822280884 / 0.2730451822280884.
- Max parameter difference after resumed chunk: 0.0.
- Max hidden difference: 0.0.
- Runtime: 0.015274229 s; peak RSS 371712 KiB.
- Result: PASS for the toy engineering harness only.

## Primary papers inspected
1. Natalia Acevedo-Prins and Juan D. Velásquez, “ARCH–LSTM Structural Equivalence with Hybrid Student-t Likelihood Loss for Financial Volatility Forecasting,” Journal of Risk and Financial Management 19(9), 688; published 2026-09-04; DOI https://doi.org/10.3390/jrfm19090688. Full 27-page article inspected. Accepted 2026-08-23. Claims ARCH(p) maps to a linear MLP under stated restrictions and GARCH(1,1) to a constrained LSTM; Student-t hybrid-loss LSTM matches strong GARCH/neural competitors on six daily series. It does not dominate the strongest GARCH family. One-step only; commodity tail coverage fails notably for Gold; FX/fixed income not studied. Article CC BY. Data stated available from Yahoo Finance; authors' code repo https://github.com/Nataliaprins/arch-lstm-hybrid; its LICENSE is MIT. Yahoo terms and redistribution permissions still require separate verification. Reproduction requires exact code, library versions, seeds and cutoffs.
2. Jason B. Cho and David S. Matteson, “Improving Conditional Coverage in Time-Series Foundation Models via Direct Volatility Modeling,” ICLR 2026 Workshop TSALM. Full workshop PDF inspected; accepted workshop listing found. Shows marginal coverage can conceal conditional undercoverage in high-volatility regimes; proposes GARCH multiplicative correction to forecast scale and reports better conditional calibration on four real datasets than native intervals/adaptive conformal. Workshop evidence, not financial qualification. Code/data licenses not identified in inspected paper; no reuse. https://openreview.net/attachment?id=dZx0R4Cm8d&name=pdf
3. Jakub Michańków, “Forecasting Probability Distributions of Financial Returns with Deep Neural Networks,” arXiv:2508.18921, submitted 2025-08-26. Full arXiv HTML inspected. Preprint; peer-review status not established. CNN/LSTM with Normal, Student-t and skewed Student-t on six equity indices; results are paper claims only, not independently replicated. License/code/data terms not established; no reuse.

## Hypotheses
H1: recurrent training requires explicit detached-state and resume invariants. Passed only in this toy harness; exact adapter integration remains untested.
H2: conditional volatility calibration should be evaluated by regime, not marginal coverage alone. Add volatility-stratified PIT/coverage and a post-hoc GARCH scale correction ablation.
H3: constrained GARCH-like recurrence may be more interpretable than generic RNN; it must pass frozen NAD comparisons against fitted GARCH-t and MLP, not be presumed superior.

## Contracts, blockers and prior evidence
ARC-0044 source/contract NOT RECOVERED. Connector searches for ARC-0044, ARC0044 and a financial-data-contract query returned no results. This does not prove no external archive exists. The recovered NAD v1.0 contract is a screening contract, not a substitute for ARC-0044.
NAD advance gate: validation joint NLL improvement >=0.01 nat/observation over best statistical control; paired seed-level 95% CI lower bound >0; no material tail calibration/CRPS/shift risk-coverage deterioration; beat parameter-matched MLP or disclose Pareto advantage; minimum 3 screening seeds. Keep confirmation untouched.
No verified licensed chronological dataset and terms were available in this run.
Prior 2026-12-24 scalar synthetic ranking is retained, not rerun: GARCH-t 1.71794, EWMA-t 1.72778, GRU-t 1.78258, MLP-t 1.86970; statistical controls beat neural challengers; paired seed intervals included zero. Not a joint benchmark.

## Status
Implemented: standalone gradient-scope and resume smoke source.
Executed: all toy engineering assertions passed.
Not implemented: integration into pinned production/reference backbone.
Not executed: fresh forecasting comparison, due to ARC-0044/data provenance blocker and no value in repeating rejected scalar synthetic ranking.
Independent qualification: none. Overall remains NO_QUALIFIED_ARCHITECTURE.
No production changes, merges, deployments, trades, credentials or AEAN modifications.

## Next exact action
Recover ARC-0044 immutable archive pointer and data license/provenance. Then run these tests against a complete pinned checkout of the exact adapter, followed by the frozen joint multi-asset × multi-horizon Student-t benchmark with volatility-conditional calibration and GARCH-scale correction ablation.
