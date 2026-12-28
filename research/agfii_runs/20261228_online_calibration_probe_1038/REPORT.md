# AGFII worker cycle — 2026-12-28

## Provenance and recovery
- Repository: CodeCrazeCodeCrazeDev/tradingbot, repository ID 1149706893, public, default branch master.
- Verified master HEAD before branch creation: 2a956c9095b673a32bbedcbbad0f7f1a809f582f (commit dated 2026-12-24T07:25:05Z; unsigned).
- New isolated branch created from that exact SHA: research/swarm-agfii/worker-20261228-online-calibration-probe-1038.
- Existing worker branches were read only. Stable handoff prior blob: 7e8c58b0cff96c0ed50adb873b4804f0d3836c09. Latest worker checkpoint: 20261227_studentt_head_smoke_1049.
- Pinned reference: 6554ce180f00293bdc7fab8202a7bb8c3be74893. Frozen NAD delivery gate: research/nad_delivery/DELIVERY_GATE.md, blob 118f134043a1a0dd9e0c3132e62a325977909641. It requires a coherent research-only backbone, explicit masks/provenance/time cutoff, output/uncertainty/abstention contract, reproducible training and independent stage distinctions. Random-target optimizer smoke is plumbing, not trained intelligence.
- ARC-0044 recovery: targeted GitHub code search for ARC-0044 and ARC0044 returned no source match. This does not prove nonexistence; immutable archive pointer and data terms remain missing. The repo has ARC-0005/0006 folders, not a verified ARC-0044 mapping.

## Selected work unit
Test a paper-derived causal online calibration mechanism against a frozen source-fitted Student-t baseline under a controlled synthetic scale + location shift. The update is strictly predict-then-update: current y is scored using prior state, then used for later forecasts. No future outcome is used early.

## Preregistered screening interpretation
- Synthetic source: 1,200 Student-t(df=5) observations, scale 0.01.
- Test stream: 900 observations; first 150 source-like, then location shift +0.004 and scale 0.025.
- Five independent RNG seeds: 11, 23, 47, 89, 101.
- Baseline: fixed source-fitted location/scale, Student-t(df=5).
- Challenger: EWMA location and variance updates with alpha in {0.02, 0.05, 0.10}; score first, update second.
- Metrics: mean Student-t NLL and post-shift 90% interval coverage. Paired seed t-interval is descriptive only (n=5). No alpha is selected from this test; all three are exploratory.
- Falsifiers: prefix-invariance failure; nonfinite score/scale; adaptive mean NLL not better on average; or coverage worsening relative to static baseline. A positive result only justifies a separately frozen confirmatory experiment.

## Executed results
- All 15 seed/alpha runs completed.
- For alpha=0.02: mean paired delta NLL (adaptive - static) = -0.24205; descriptive paired-seed 95% t interval [-0.28567, -0.19843].
- alpha=0.05: -0.23004; interval [-0.27440, -0.18568].
- alpha=0.10: -0.20952; interval [-0.25415, -0.16490].
- Mean post-shift 90% coverage: static 0.64827; adaptive 0.94373 (alpha=.02), 0.94267 (.05), 0.93627 (.10).
- Future-suffix perturbation did not alter earlier scores: PASS.
- Runtime 0.1168 s; peak process RSS 349,184 KiB; CPU thread cap was not relevant to NumPy's small scalar loops and no neural training occurred.
- These results are synthetic, scalar, and use a deliberately abrupt known shift. They do not establish financial utility or general calibration validity. Coverage can improve by widening intervals; sharpness/CRPS and decision utility are not measured. The adaptive location/scale controller is a simple EWMA mechanism, not a reproduction of the paper's Bayesian/PAC certificate.

## Literature registry update
1. Chenfeng Huang, Zixuan Ma, George Michailidis, “Model-Agnostic Online Certificate-Driven Calibration for Time Series Forecasting Under Distribution Shift,” arXiv:2609.31960v1, 2026-09-25. Full HTML text inspected. DOI not listed in retrieved record. Peer review not established. The paper describes martingale PAC-Bayes calibration with a gated Bayesian residual head, input-only mismatch sensing, and predict-then-update outcome feedback. Limitation: finite-sample statements rely on specified martingale/sub-gamma and complexity assumptions; the authors note ordinary unbounded forecasting losses violate bounded-increment assumptions. Code link: https://github.com/chenfeng-huang/OMPB-UAI-2026; license was not verified, so no code reused. Data license not verified.
2. Jie Yang, Yifan Hu, Yuante Li, Kexin Zhang, Kaize Ding, Philip S. Yu, “From Observations to States: Latent Time Series Forecasting,” ICML 2026, PMLR 306, pages 144796–144819, DOI not shown in retrieved record. Publisher page and abstract inspected; not full PDF. Peer-reviewed ICML proceedings. Claims latent-state prediction mitigates latent chaos and improves representation/forecasting on standard benchmarks. Limitations: not evidence of financial transfer or probabilistic tail calibration. Code link https://github.com/Muyiiiii/LatentTSF; code/data license not verified, no reuse.
3. Contrast retained: previous OMPB paper's gated adaptation may preserve a fixed backbone; latentTSF emphasizes state continuity, but neither establishes financial benefit. New falsifiable AGFII hypothesis: a compact continuous latent state is justified only if it adds validation joint NLL/calibration benefit over a matched EWMA/GARCH/HMM controller and recurrent baseline, including regime-conditional scores.

## Decision
- Implemented: standalone scalar predict-then-update EWMA location/scale challenger.
- Executed: 15 synthetic seed/alpha runs; prefix leakage test passed; resource measurement recorded.
- Not implemented: Bayesian residual head, continuous latent state, multiscale backbone, joint multivariate Student-t.
- Not executed: ARC-0044, licensed real financial data, GARCH/HMM matched comparison, joint multi-horizon forecasting, abstention/CRPS, confirmation benchmark.
- Independent qualification: none. Overall AGFII status remains NO_QUALIFIED_ARCHITECTURE.
- No production, trading, broker, or execution-authority interface added.

## Next action
Obtain ARC-0044 immutable archive pointer and explicit data-use terms, or coordinator/operator approval for a named public dataset with verified license, timestamp policy, corporate-action treatment and point-in-time provenance. Then freeze a chronological confirmatory test before tuning; compare GARCH-t, EWMA-t, HMM, MLP and GRU with joint multi-asset/multi-horizon scores, coverage, sharpness, shift and abstention. Keep the confirmation split untouched.
