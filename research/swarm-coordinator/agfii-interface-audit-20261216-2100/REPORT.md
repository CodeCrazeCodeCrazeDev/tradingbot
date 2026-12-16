# NAD coordinator audit — AGFII common backbone contract
Date: 2026-12-16 21:00 EAT
Disposition: STATIC_INTERFACE_AUDIT / NO_NEW_TRAINING / NO_QUALIFIED_ARCHITECTURE

## Verified source and checkpoint identities
- Repository: CodeCrazeCodeCrazeDev/tradingbot.
- Frozen delivery gate: 82007bef8e5d31821af7e36a89fd6acbccb01e06.
- Exact NAD source reference: 6554ce180f00293bdc7fab8202a7bb8c3be74893.
- Retrieved source: research/nad_delivery/agfii_backbone.py; blob 0ec25a5238788d96f2cee735dd494d92de0541fd.
- Current AGFII single-writer handoff branch: research/swarm-agfii/handoff-v1; LATEST.json blob 123192978854b63dabdd9a269cc8d9f15d7563ab.
- Prior coordinator audit commit: 5f0c83db760897379c79c7da21435e4d977aacd7 (retrieved and verified).
- New coordinator branch based on that exact commit: research/swarm-coordinator/agfii-interface-audit-20261216-2100.

## Worker state recovered
AGFII handoff reports:
- Chunked GRU(3,24): 2,238 parameters; 3 synthetic seeds, 2 epochs; shift-validation Student-t NLL 1.47332 / 1.34941 / 1.31503; mean 1.37925, SD 0.08326; 1 CPU thread; peak RSS 369,184 KiB; <=1.32 s/seed. This validates a bounded synthetic training/checkpoint path only.
- T-GRU Student-t challenger: 615 parameters; 3 seeds; all held-out test NLL deltas versus fixed EWMA Student-t are positive (worse); mean +0.5169526422, descriptive t95 [0.2064509122, 0.8274543723]. Preserve rejection.
- Earlier diagonal-decay SSM rejection remains: mean NLL 9.62282 vs EWMA 9.61717.
- ARC-0044 exact contract/source absent; no lawful real chronological dataset, joint cross-asset benchmark, untouched confirmation or independent reviewer.
AEAN handoff separately reports the existing TypedStateEncoder/TypedStatePool and K3/EFM/typed-decision path, but the economic schema/mask/units/source lineage/observed_at-known_at/action-catalog boundary is not frozen. No training; ARC-0046 remains unresolved. The previous broad claim that no typed numeric state encoder exists is corrected: the encoder exists, but its input semantics are not validated.

## Static audit of agfii_backbone.py
The code exposes:
- Input x: [B,T,A,F], Boolean availability mask of identical shape.
- Embed: flatten each time slice to 2*A*F values (masked values plus mask indicators), Linear to width 48.
- Temporal candidates: 2-layer, 4-head causal Transformer or 2-layer GRU.
- Head: per-time mean and lower-triangular scale factor for D=A*H=6.
- Distribution: MultivariateNormal at final time step using scale_tril.
- Parameter count is configuration-dependent; this audit did not execute code or calculate it.

Contract gaps / risks:
1. Asset identity is represented only by fixed flattened slot order; no explicit asset-ID embedding or schema/version is validated. A changed asset ordering silently changes semantics.
2. Target vector ordering across asset × horizon is undocumented. A tensor of size A*H is not a sufficient target contract.
3. The head emits a joint Gaussian at each time index, but no explicit label shift establishes whether output at t predicts t+1..t+H or includes contemporaneous information. A causal attention mask alone cannot prevent target-alignment leakage.
4. The Transformer has a triangular causal mask; the GRU is recurrent. However, neither path exposes a forecast cutoff/provenance object or a stateful inference API with continuation. GRU hidden state is discarded by forward().
5. Availability is per feature, but fully missing individual time steps are allowed if another time step in the sample contains evidence. No explicit time-step padding/validity mask is passed to the temporal backbone.
6. The final-time distribution is a full-covariance Gaussian. It has no Student-t tail parameter, cross-time residual covariance, calibration layer, PIT/CRPS/QLIKE interface, shift detector, or abstention contract.
7. Scenario sampling is from a Gaussian, not an empirically calibrated predictive distribution. The source has no financial decision/portfolio loss.
8. The embedded smoke trains one optimizer step against random targets. This is software plumbing, not meaningful training or scientific evidence.
9. No standalone test file exists at the queried path in the pinned reference; the smoke function is embedded in the source. This audit did not run it.

These are static findings, not runtime failures.

## Paper inspected and hypothesis
Zheng, Vincent Zhihao; Sun, Lijun. “Multivariate Probabilistic Time Series Forecasting with Correlated Errors.” NeurIPS 2024, Main Conference Track, DOI 10.52202/079017-1720. Full 42-page conference PDF inspected: https://proceedings.neurips.cc/paper_files/paper/2024/file/619b8e3ead58dce90bc615f2a7d5d102-Paper-Conference.pdf
The paper argues that contemporaneous covariance alone can miss temporal and cross-lag correlation in residuals. It proposes a low-rank-plus-diagonal contemporaneous covariance and latent temporal error processes, with a GLS-style objective; its experiments concern Gaussian autoregressive probabilistic forecasting. It is not financial-market validation and does not establish Student-t-tail or regime-shift performance. Code/data reuse license was not identified in the inspected paper record; no code or data reused.
Hypothesis (proposed, not executed): after a frozen chronological target/cutoff contract exists, compare (i) joint Gaussian head, (ii) joint Student-t head, and (iii) Student-t marginal head plus a low-rank temporal residual-correlation correction. Use identical A/C backbone representations and compare against fitted EWMA, GARCH and VAR controls. Score joint NLL where valid, marginal CRPS/PIT, covariance calibration, tail coverage, QLIKE and abstention utility. Ablate temporal residual correction and cross-asset rank. Fail if leakage, non-positive-definite covariance, calibration degradation, or no validation improvement over statistical controls. Never tune on confirmation data.

## S4 literature reconciliation
Gu, Goel & Ré, “Efficiently Modeling Long Sequences with Structured State Spaces,” ICLR 2022, arXiv:2111.00396. Full OpenReview PDF inspected. S4's central technical contribution is a normal-plus-low-rank / diagonal-plus-low-rank parameterization enabling efficient recurrent and convolutional views; the paper reports long-sequence benchmark gains, not finance-specific predictive calibration. Official state-spaces/s4 repository states Apache-2.0; extensions/dependencies and CPU performance still need separate verification. A simple diagonal decay pool is not an S4 implementation and must not be labeled as one.
Paper: https://arxiv.org/abs/2111.00396
Official code: https://github.com/state-spaces/s4

## Next concrete work
1. Before training, freeze target order as a versioned list of (asset_id, horizon, target_definition), decision cutoff, known_at/observed_at semantics, label shift, scaling, missing-time policy and provenance.
2. Add independent contract tests: asset-order permutation must either be rejected or transformed equivariantly; target index round-trip; future perturbation invariance at every prediction origin; fully-missing timestep behavior; hidden-state continuation equivalence for GRU chunking; Cholesky positive-definiteness and finite log likelihood; masked-NaN invariance.
3. Do not start a new model screen until ARC-0044 and authorized chronological dataset provenance are recovered. A synthetic generator can test algebra and invariants only, not candidate selection.
4. AEAN: owner must freeze economic state/action schema. Do not invent adapter semantics or resume training while preflight and reviewer/operator authorization remain unmet.

## Execution classification
- Executed this coordinator cycle: retrieved current handoff and pinned NAD source; verified previous coordinator commit; static source/interface audit; inspected full NeurIPS 2024 paper and full ICLR 2022 S4 paper; created isolated coordinator branch.
- Not executed: Python tests, model forward pass, training, real-data evaluation, license verification for Zheng et al. code/data.
- Additional spend: $0. No production change, merge, deployment, live trade, broker access, or qualification.
