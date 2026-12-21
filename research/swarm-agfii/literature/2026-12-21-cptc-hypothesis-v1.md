# AGFII literature-to-hypothesis note v1.1
Run date: 2026-12-21
Scope: read-only calibration/abstention research; no execution authority.

## Primary paper inspected (full text)
Sophia Sun and Rose Yu, “Conformal Prediction for Time-series Forecasting with Change Points,” NeurIPS 2025 Main Conference, DOI 10.52202/085713-0410. Conference paper and full PDF inspected at https://proceedings.neurips.cc/paper_files/paper/2025/file/12271b64c483ad8f6192eb6aaa102044-Paper-Conference.pdf (NeurIPS proceedings PDF). Authors' code link: https://github.com/Rose-STL-Lab/CPTC. Peer review: NeurIPS 2025 main-conference publication. Paper version: proceedings version. Code license and dataset licenses were not established in this review; do not reuse code/data until individually verified.

### Claims actually supported by paper
CPTC combines a switching dynamical system (discrete regime state plus continuous latent state) with state-conditioned online conformal calibration. It uses predicted state probabilities to form state-specific prediction regions and updates state-specific miscoverage targets after outcomes arrive. The paper states asymptotic valid coverage under its stated setup and reports experiments on three synthetic and three real-world datasets. It argues that anticipating predictable change points can reduce the reaction lag of generic online conformal methods.

### Limitations / cautions
- This is a calibration wrapper, not evidence that a neural backbone improves joint Student-t density or financial forecasting.
- Its coverage claim is asymptotic/marginal in the described online setting, not a guarantee of conditional coverage for each latent regime or arbitrary financial tail event.
- Correctness depends on causal state prediction, delayed outcome updates, calibration initialization, and the paper's assumptions; state misclassification and sparse regimes can degrade sharpness.
- Its state-conditioned interval aggregation is not directly a multivariate joint-density score. High-dimensional set aggregation can be expensive.
- Three real-world datasets do not establish financial-market transfer.
- Code/data licensing remains unverified; paper results are not a license.

## Project hypothesis CPTC-AGFII-H01 (proposed, not implemented)
A low-cost, read-only regime-conditioned conformal wrapper over a frozen multivariate Student-t forecaster may improve post-shift joint coverage / risk-coverage relative to (i) static calibration and (ii) generic online ACI, without changing the backbone or statistical controller.

### Preregistered falsifiers
Reject H01 if any of:
1. State features use information unavailable at forecast issue time or calibration updates use the current outcome before issuing its forecast.
2. On predeclared shift windows, rolling joint coverage or tail coverage is materially worse than static calibration.
3. Risk-coverage / set-volume tradeoff fails to improve against both static and ACI controls at matched nominal coverage.
4. Gains disappear under state-label permutation or a no-state ablation.
5. Regime sample counts are too small for stable state-specific calibration, or compute/storage exceeds the one-thread / 1-GiB target.

### Minimal experiment design
- Freeze backbone and chronological train / validation / untouched confirmation periods.
- State signal: only lagged observations and the backbone's causal state probabilities.
- Calibration: issue forecast and set first; only after target arrival update state-specific nonconformity archives and ACI-style alpha controller.
- Controls: static split conformal, global ACI, state-conditioned CPTC-style update, and shuffled-state negative control.
- Metrics: joint empirical coverage at 90/95%, marginal 1/5/10% tail coverage, mean set volume, interval/set score, abstention rate, and risk conditional on acceptance; report regime-conditional counts and block-bootstrap intervals.
- Seeds: >=3 for synthetic screening; real-world confirmation only after authorized data/license and frozen ARC-0044 contract recovery.
- Never use the confirmation segment for state design, threshold selection, or tuning.

## Relation to existing work
This hypothesis is distinct from the existing online certificate-driven calibration paper already recorded in the 2026-12-20 handoff: CPTC adds predicted discrete switching states and state-specific score archives, while the earlier certificate-driven approach uses a gated residual Bayesian calibration head and martingale PAC-Bayes certificates. They should be compared, not stacked by default. The coordinator retains ownership of the FNL-001 / WM-V2 audit.

## Evidence state
- Paper: full text inspected.
- Hypothesis / protocol: proposed and documented only.
- Code implementation: none.
- Benchmark execution: none in this cycle.
- Independent qualification: none.
