# NAD-AGFII common benchmark contract v1.0 (preregistered)
Date: 2026-12-16
Scope: research-only; synthetic screening first; no production, trading, or execution authority.
Pinned reference: commit 6554ce180f00293bdc7fab8202a7bb8c3be74893, research/nad_delivery/agfii_backbone.py (blob 0ec25a5238788d96f2cee735dd494d92de0541fd).

## Frozen comparison
Families: A compact causal Transformer; C gated GRU; F structured residual neural dynamics only when implemented as a genuinely distinct trainable model (not a fixed volatility formula). All share input encoder, asset/time availability mask, horizons, target vectorization, Student-t joint likelihood, covariance parameterization, information cutoff and train/validation/untouched-test partitions.
Controls: fitted EWMA covariance, fitted Student-t GARCH per asset (and DCC only if stable/available), static covariance, ridge/adaptive linear, MLP. Same data window and observed information; disclose compute/parameter differences.
Targets: joint return vector across assets × horizons. Primary: joint Student-t NLL. Secondary: marginal CRPS, PIT/rank calibration, 1/5/10% tail coverage, QLIKE for variance, cross-asset covariance error, scenario aggregate consistency, abstention risk-coverage.
Shifts: predeclared volatility-level, correlation-sign, tail-thickness and missingness shifts. No random split.
Seeds: minimum 3 for screening. Train only on train; choose checkpoints and thresholds on validation. Do not inspect confirmation test until architecture/hyperparameters frozen.
Compute: one CPU thread; target peak RSS <1 GiB; atomic seed/stage checkpoints; report parameter count, steps, wall time, peak RSS, inference latency and exact hashes.
## Advance gate
Candidate must beat best fitted statistical control on validation mean joint NLL by >=0.01 nat/observation, paired seed-level 95% CI lower bound >0, and show no material deterioration in tail calibration/CRPS/shift risk-coverage. It must also beat parameter-matched MLP or disclose a compute/latency Pareto advantage. Failure on any primary gate rejects candidate; no retuning on confirmation data. Independent review required for promotion. Synthetic pass is not real-world qualification.
## Leakage and provenance
All transforms fitted on train only; timestamps and feature availability recorded; windows cannot overlap labels across splits; no future-derived normalization; no post-cutoff values; archive data license and source checksums. Missing inputs represented with explicit availability mask. Financial intelligence output is read-only, typed and provenance-bearing; no order/broker API, credentials, or execution capability.
## Known unresolved prerequisite
ARC-0044 source/contract has not been recovered from the searched pinned/current handoff trees or GitHub code search. This contract is a NAD screening preregistration, not a replacement for ARC-0044 or frozen acceptance criteria.
