# Literature note — AGFII cycle 2026-12-19

## FinStressTS: A Parametric Synthetic Benchmark for Time-Series Forecasting in Finance

- Authors: Jiaze Sun, Kelvin J. L. Koa, Ruiyang Ni, Yize Liu, Haonan Chen, Ke-Wei Huang.
- Date/version: arXiv v1, 2026-06-02; arXiv:2606.03184.
- DOI/URL: https://doi.org/10.48550/arXiv.2606.03184 ; https://arxiv.org/abs/2606.03184
- Venue status: search record reports KDD 2026 oral; independently verified peer-review metadata not fetched in this cycle.
- Inspection level: abstract/metadata only. Full HTML endpoint was inaccessible in this run; no claim of full-text inspection.
- Claims visible in abstract: 30 synthetic diagnostic environments across volatility clustering, multi-scale persistence, heavy tails, regime switching, self-exciting jumps and zero-inflated processes; CRPS probabilistic task; 15 model families; linear/classical models competitive and sometimes stronger than Transformers in several volatility/tail/jump environments; neural models often need more data.
- Limits: benchmark is synthetic and diagnostic; it does not establish live-market superiority, calibrated risk forecasts on actual markets, or universal model rankings. Exact benchmark implementation, data-generation code and license were not inspected.
- Code/model/data licenses: not verified. No code, model weights or dataset reused. Before adoption, inspect repository LICENSE and individual data licenses; paper license is not inferred from arXiv hosting.
- Reproducibility requirements: obtain exact generator/version, all 30 DGP definitions, splits, seeds, tuning budgets, metric implementations and benchmark license; independently reproduce statistical baselines before using it as a screening suite.

## Project-specific hypothesis and falsifier

Hypothesis: mechanism-specific screening should precede architecture scaling. A/C/F candidates must be compared against EWMA/GARCH and linear controls separately under volatility clustering, heavy tails, multiscale persistence and structural breaks. A model that wins only on aggregate synthetic scores but fails any tail/shift stratum is not promoted.

Falsifier: neural candidate fails to beat best statistical control on preregistered held-out CRPS/NLL with paired uncertainty bounds, or gains disappear under matched information/compute and regime-stratified scoring.

This entry is deduplicated against the existing handoff's FinStressTS mention; this cycle adds only the explicit inspection level and license/reproducibility limitations.
