# Statistical controls addendum — 2026-12-16

## Pre-registration and method
- Addendum `NAD-AGFII-STAT-ADDENDUM-20261216-01` was written before fitting; source hash is recorded in the local manifest.
- Same deterministic synthetic generator, same train/validation chronology and same [281, 2, 3] forecast targets as A/C/F. All statistical parameters fit on training data only.
- Mean model: ridge VAR(16), using the same 16-step, three-asset observed history. Conditional residuals feed independent per-asset Student-t(df=5) variance models.
- GARCH: fitted Student-t GARCH(1,1) per asset, positivity and alpha+beta<0.999 constrained by parameterization. EWMA: alpha fitted by Student-t likelihood. For horizon four, conditional variances are propagated/aggregated and the sum is scored with Student-t(df=5). These are diagonal marginal controls, not multivariate covariance models.

## Results
| Model | Seed 136021 | Seed 136022 | Seed 136023 | Mean NLL | Mean marginal 90% coverage |
|---|---:|---:|---:|---:|---:|
| A causal Transformer | 1.60408 | 1.65310 | 1.72312 | 1.66010 | 0.91874 |
| C GRU | 1.59723 | 1.64355 | 1.72463 | 1.65514 | 0.92032 |
| F MLP scale | 1.64749 | 1.69789 | 1.75076 | 1.69871 | 0.87090 |
| VAR(16)-GARCH(1,1) | 1.63704 | 1.70189 | 1.74157 | 1.69350 | 0.88434 |
| VAR(16)-EWMA | 1.63813 | 1.70835 | 1.76969 | 1.70539 | 0.87802 |

Paired gain = statistical control NLL minus neural NLL (positive favors neural):
- GARCH minus A: +0.03340; 95% paired t CI [-0.00430, +0.07110].
- GARCH minus C: +0.03836; CI [-0.01317, +0.08989].
- EWMA minus A: +0.04529; CI [+0.01880, +0.07178].
- EWMA minus C: +0.05025; CI [+0.01852, +0.08198].
- GARCH vs EWMA: GARCH mean gain +0.01189; CI [-0.02367, +0.04745].

All six GARCH/EWMA fits converged (GARCH 10–19 iterations/asset; EWMA 2–11). Per-seed control runtime 0.57–0.64 s; max RSS 144,396 KiB; one CPU thread.

## Interpretation / decision
A and C outperform EWMA on mean NLL with positive paired lower confidence bounds in this tiny synthetic screen. Neither clears the GARCH comparison: both paired intervals cross zero. C's small advantage over A is inconclusive. F is worse than both neural sequence models and roughly at GARCH level. **No architecture is promoted.** Three synthetic seeds are insufficient; no held-out confirmation, joint dependence score, real-market benchmark or independent review exists.

## Limitations
- Synthetic generator has a known Student-t(df=5) shock distribution; df was fixed, not estimated, for all models. This is a controlled screen, not a claim about real markets.
- VAR(16)-GARCH and VAR(16)-EWMA share observed information but not identical compute/training budgets with neural networks. In-sample residuals used for variance fitting; validation variance updates are strictly prequential and use only prior observations.
- Independent marginal forecasts omit cross-asset covariance and portfolio-tail dependence. Horizon-four Student-t approximation uses aggregated conditional variance and is not an exact distribution of the sum.
- No separate test split; all results are validation-only. No QLIKE, energy score, PIT histogram, ES/VaR backtest, ablation or abstention evaluation.

## Taste update
Statistical challengers remain mandatory. Neural A/C show a potential conditional-mean/representation gain over EWMA but have not demonstrated an advantage over fitted GARCH. Next experiment should add a joint heavy-tailed output head and true cross-asset dependence, not widen the model. Reversal gate remains >=0.01 paired NLL gain with lower 95% CI >0 against GARCH and EWMA, calibrated tails not degraded, plus an untouched chronological confirmation window and independent review.
