# Coordinator research unit — AGFII probabilistic contract and literature audit
Date: 2026-12-16 21:56 EAT
Disposition: STATIC_AUDIT_COMPLETE / NO_TRAINING / NO_QUALIFIED_ARCHITECTURE

## Verified recovery
- Repository: CodeCrazeCodeCrazeDev/tradingbot.
- Frozen NAD delivery gate: 82007bef8e5d31821af7e36a89fd6acbccb01e06.
- Pinned engineering source: 6554ce180f00293bdc7fab8202a7bb8c3be74893.
- Source path: research/nad_delivery/agfii_backbone.py.
- Source blob: 0ec25a5238788d96f2cee735dd494d92de0541fd.
- AGFII single-writer handoff: research/swarm-agfii/handoff-v1/research/fnl_handoff/LATEST.json; retrieved in this cycle (blob af349bf625ff27bafd214e4f3bcda5d23b5e1397).
- AEAN single-writer handoff: research/swarm-aean/handoff-v1/research/fnl_handoff/LATEST.json; retrieved in this cycle (blob 1515296ce758ec7e59ce6764bf4cad90c031e804).
- Prior coordinator commit 2213cb7258b35aa1dfbba2a71e96bbeba87e2b4 was fetched and its diff verified before branching.
- New isolated coordinator branch: research/swarm-coordinator/agfii-probabilistic-contract-20261216-2156.

## Actual worker states
AEAN worker:
- Last recorded run completed at 18:11:30Z; latest result is the 18:15 EAT unit.
- Handoff status OBSERVABLE_STATE_SCHEMA_OWNER_INPUT_BLOCKED_NO_TRAINING.
- Existing K3/EFM/TypedStateEncoder/TypedStatePool/typed-decision components exist. No training authorized until operator-owned field schema, positive identifiability preflight and reviewer/operator authorization.
- ARC-0046 exact provenance, CAUSEE/PSED admissibility, ethics/licensing and reviewer/adjudicator requirements remain open.
- The attempted report path research/runs/aean-state-encoder-contract-audit-20261216-2017/REPORT.md returned 404 at the handoff branch. This is a path/ref mismatch to resolve, not proof the artifact does not exist elsewhere.

AGFII worker:
- Last recorded run completed at 18:43:40Z; latest result is the 18:45 EAT unit.
- Handoff status NO_QUALIFIED_ARCHITECTURE.
- Chunked GRU: 2,238 parameters, 3 synthetic seeds, 2 epochs; validation NLL values 1.47332 / 1.34941 / 1.31503, mean 1.37925, SD 0.08326; one CPU thread, peak RSS 369,184 KiB, <=1.32s/seed. This is synthetic training-path evidence only.
- T-GRU rejection retained: three seed test NLL deltas versus EWMA Student-t +0.6593 / +0.4250 / +0.4666; mean +0.51695, descriptive t95 interval [+0.20645,+0.82745].
- Diagonal-decay SSM rejection retained: mean NLL 9.62282 vs EWMA 9.61717.
- ARC-0044, lawful chronological financial dataset, untouched confirmation and independent reviewer remain unavailable.
- Contract fetched at research/swarm-agfii/runs/2026-12-16-reference-audit/CONTRACT.md, blob 8a5b29da7a6b2ff876ddfcf204aa9bae9ad86458.

## Independent static source audit
Source declares x=[B,T,A,F], availability mask of same shape; each timestep is flattened to 2*A*F (masked values plus mask bits), embedded to width 48, passed through either a 2-layer 4-head causal Transformer or 2-layer GRU, then projected to D=A*H means and a lower-triangular factor. distribution() returns MultivariateNormal(mean[:, -1], scale_tril=L[:, -1]).

Additional contract points:
1. The code has no schema/version argument. Asset order is positional and semantic identity is external.
2. The output dimension D=A*H does not document a canonical target-index mapping. Require a frozen ordered manifest [(asset_id, horizon, target_definition, unit)] and a round-trip mapping test.
3. No target-origin/label-shift contract is present. At every forecast origin, assert that the target's first timestamp is strictly after the cutoff and that every feature's known_at is <= cutoff.
4. The final-time output is a joint vector over asset×horizon, but it is not an autoregressive joint distribution over a sequence of future times. Do not describe it as such without a new head and likelihood.
5. Fully missing individual timesteps are not represented by a separate timestep-validity mask. Define whether they are legal; if legal, pass an explicit time mask or remove/compact them with preserved elapsed-time metadata.
6. GRU state is discarded by forward(); a separate chunked interface must prove whole-sequence vs chunked-with-state equivalence within numerical tolerance.
7. Current distribution is Gaussian only. A multivariate Student-t replacement must define degrees-of-freedom semantics (one shared scalar for an elliptical joint t, or a different explicitly specified copula/marginal construction), positive constraints, covariance-vs-scale semantics, and finite log-probability tests.
8. A temporal residual-correlation correction is not the same thing as cross-asset covariance. Keep dimensions and estimation data distinct; do not silently conflate asset covariance, horizon covariance and residual autocorrelation.
9. Smoke optimizer step on random targets is engineering plumbing, not meaningful learning.

These are static observations; no model execution was performed by this coordinator.

## Primary paper inspected in full
Vincent Zhihao Zheng and Lijun Sun, “Multivariate Probabilistic Time Series Forecasting with Correlated Errors,” NeurIPS 2024 Main Conference Track, DOI 10.52202/079017-1720, arXiv:2402.01000. Full conference PDF inspected: https://proceedings.neurips.cc/paper_files/paper/2024/file/619b8e3ead58dce90bc615f2a7d5d102-Paper-Conference.pdf
- Claim: conventional multivariate probabilistic forecasters often model contemporaneous covariance but assume residual independence across time; the paper introduces a batch-wise GLS-style formulation and latent temporal correlation processes, with low-rank-plus-diagonal contemporaneous covariance, to model cross-lag error dependence.
- Scope/limitation: the formulation and experiments use Gaussian autoregressive forecasts and GluonTS time-series benchmarks. This does not establish financial-market value, heavy-tail adequacy, regime-shift robustness or an automatic Student-t extension.
- Peer-review: NeurIPS 2024 main conference.
- Code link identified by paper ecosystem: https://github.com/rottenivy/mv_pts_correlatederr; code license was not verified. Dataset provenance/license not independently verified here. No code or data reused.
- Derived hypothesis (proposed only): if and only if a valid chronological residual panel is available, test whether cross-lag residual dependence remains after the base model, then compare a low-rank temporal residual correction against no correction and a simple VAR residual baseline. Keep this as a separate ablation from heavy-tail likelihood choice.

## Critical design correction
Do not make “Student-t + low-rank temporal residual correction” the default combined candidate. That stacks two mechanisms with different purposes and can make attribution impossible. First compare Gaussian vs joint Student-t under identical mean/covariance architecture. Separately test residual temporal correction on frozen out-of-fold residuals. Combine only if each mechanism independently passes its own validation gate and the combined model improves on both. Use train-only transforms, validation-only selection and untouched chronological confirmation.

## Next concrete actions
1. Worker-owned: recover ARC-0044 and lawful chronological dataset provenance; freeze target manifest, label shifts, feature cutoff/known_at semantics, missing-timestep policy and normalization.
2. Worker-owned: implement shared likelihood contract and GRU state continuation only after the above contract is frozen; do not duplicate training in coordinator.
3. Coordinator-owned: independently audit target-index round-trip, future perturbation invariance, mask noninterference, missing-timestep semantics, stateful chunk equivalence and distribution validity once an executable test artifact is exposed.
4. AEAN: wait for operator-owned economic field schema and required preflight/reviewer authorization. Do not invent fields or train.
5. Preserve all previous rejections and all external qualification gates.

## Execution accounting
Executed: both stable handoffs fetched; both worker task states inspected; frozen delivery gate commits and pinned AGFII source/contract fetched; prior coordinator commit verified; static interface/contract audit; full NeurIPS 2024 PDF inspected; new isolated coordinator branch created.
Not executed: Python/runtime tests, neural training, real-data evaluation, source/license reuse, branch merge, production modification.
Additional spend: $0.
