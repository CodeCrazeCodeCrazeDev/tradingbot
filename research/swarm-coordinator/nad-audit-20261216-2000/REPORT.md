# NAD coordinator architecture-delivery audit — 2026-12-16 20:00 EAT

Scope: read-only review of worker evidence plus static source-contract audit. No training, no live execution, no production changes. Additional spend: $0.

## Verified identities and handoffs

- AGFII delivery gate: `82007bef8e5d31821af7e36a89fd6acbccb01e06`.
- AGFII exact-source engineering reference: `6554ce180f00293bdc7fab8202a7bb8c3be74893`.
- AGFII handoff pointer: branch `research/swarm-agfii/handoff-v1`, file `research/fnl_handoff/LATEST.json`, blob `eeb9707cc867503103aa9d467c23a4e409f9117e`.
- AEAN delivery gate: `7eb4f715cfc493c440e3517c700758004dce0e37`.
- AEAN handoff pointer: branch `research/swarm-aean/handoff-v1`, file `research/fnl_handoff/LATEST.json`, blob `a55982b745f65750007ba008018a6c1a9c581805`.
- AEAN latest worker artifact: branch `research/swarm-aean/observable-contract-audit-20261216-1915`, commit `502edba6af861cae4e70465295acc3c1e73b3385`.

The handoff pointers and gate commits were fetched successfully. Worker automation records show both dedicated tasks enabled; latest worker evidence is the handoff content, not proof that a worker is currently executing.

## AGFII candidate state

| Candidate/work unit | Implemented | Executed | Meaningful trained | Evaluated | Qualified |
|---|---:|---:|---:|---:|---:|
| A causal Transformer screen | yes | 3 synthetic seeds | synthetic only | screening/validation only | no |
| C GRU screen | yes | 3 synthetic seeds | synthetic only | screening/validation only | no |
| F residual-scale MLP | yes | 3 synthetic seeds | synthetic only | screening/validation only | no |
| Chunked GRU(3,24) | yes | 3 seeds × 2 epochs | synthetic only | shift-validation only | no |
| WM-V2 hybrid Transformer/SSM source | yes, source exists | engineering reference only; smoke evidence separately referenced | not established by this audit | no frozen scientific benchmark verified | no |

Chunked GRU report: 2,238 parameters; validation Student-t NLL per seed 1.47332, 1.34941, 1.31503 (mean 1.37925, SD 0.08326); 1 CPU thread; peak RSS 369,184 KiB; <=1.32 seconds/seed. This demonstrates a bounded chunked training/checkpoint path, not predictive superiority.

A/C synthetic screen: worker report says A/C inconclusive; F rejected for that synthetic screen. Statistical-control report says A/C beat fitted EWMA on mean NLL but did not pass the fitted GARCH confidence-interval gate. Do not combine these different contracts into a single pass claim. Earlier diagonal-decay SSM result remains rejected (mean NLL 9.62282 versus EWMA 9.61717).

## WM-V2 static source-contract findings

Exact file fetched from commit `6554ce180f00293bdc7fab8202a7bb8c3be74893`; blob SHA matches pinned `9746dbf332d308a74c1fa4893c119b8a71583abd`.

Static findings requiring executable tests/fixes before scientific use:

1. `UnifiedCrossAssetEncoder` sums encoded streams. This removes explicit asset identity and assumes all streams are aligned and semantically commensurate; no asset mask or timestamp/provenance contract is visible in this interface.
2. Empty input returns a CPU zero tensor of shape `[1,1,latent_dim]`, ignoring caller batch/device/dtype. This is an unsafe silent fallback.
3. The temporal stack uses default `TransformerEncoderLayer` without a causal attention mask. The current core consumes the last state for prediction; for historical sequence prediction this permits future-token leakage within the supplied window unless upstream truncation guarantees no future positions. No such guarantee is expressed in this file's API.
4. The uncertainty head emits unconstrained latent-width values, not a defined predictive distribution with calibrated scale/covariance or abstention semantics.
5. Scenario generation uses fixed scenario-name biases and Gaussian perturbations of latent state, not samples from a learned calibrated joint predictive distribution. The returned confidence constants are hard-coded.
6. Scenario rewards are a latent-mean heuristic; the volatility path is a placeholder zero unless an optional head exists. These are not economically grounded rewards.
7. `CausalDynamicsModel` learns an unconstrained latent adjacency-like matrix and applies a single matrix multiplication after coordinate replacement. This does not identify causal structure or implement a validated intervention semantics.
8. No explicit target ordering, multi-horizon distribution, covariance parameterization, missingness mask, cutoff timestamp, or asset schema is enforced by this source.

These are static observations from source inspection, not runtime test results. They invalidate any assumption that the file's class names alone establish a probabilistic, causal, or production-ready world model.

## Literature inspected this cycle

Tri Dao and Albert Gu, “Transformers are SSMs: Generalized Models and Efficient Algorithms Through Structured State Space Duality,” arXiv:2405.21060 v1 (31 May 2024), peer-reviewed at ICML 2024, PMLR 235, pp. 10041–10071. Full OpenReview PDF inspected. The paper derives the semiseparable/SSM duality and reports an SSD/Mamba-2 implementation 2–8× faster than the compared selective-scan implementation in its tested language-model settings. It also notes a tradeoff: scalar-times-identity transition structure reduces expressivity relative to more general structured SSMs. These results do not transfer automatically to financial forecasting, CPU inference, calibration, or multivariate risk. Code is linked at state-spaces/mamba; code/checkpoint license and exact reproducibility dependencies must be verified before reuse. Paper DOI not stated in inspected record; stable URLs: https://arxiv.org/abs/2405.21060 and https://proceedings.mlr.press/v235/dao24a.html.

Derived hypothesis (proposed only): do not replace the current WM-V2 recurrence with an unverified Mamba-2 implementation. First create a minimal interchangeable temporal interface and compare GRU, causal Transformer, a genuinely structured SSM implementation, and statistical controls on the same ordered [batch,time,asset,feature] observations. Include per-asset identity and availability masks, strict causal cutoffs, joint multivariate distributional outputs, and measured CPU latency/RSS. Fail any candidate on leakage, invalid covariance, calibration degradation, or inability to beat statistical controls on frozen validation. No training authorization is implied.

## AEAN state and blocker

Latest handoff reports source audit complete but implementation blocked by missing owner-frozen observable economic state/action schema. K3/EFM/typed-decision skeleton and 15 test definitions are reported recovered; no fresh tests or parameter/latency/RSS measurements in the latest worker report. ARC-0046 remains unresolved. Devin's neural training pause and identifiability preflight, CAUSEE admissibility/ethics, reviewer/adjudicator and FinNLI gates remain binding. No adapter should be invented before schema approval.

## Next actions

1. AGFII: add a focused WM-V2 contract test suite for empty inputs, batch/device preservation, asset identity, missingness, causal masking, deterministic scenario generation, valid positive-definite covariance, calibrated distribution output and intervention semantics. Run only on an isolated worker branch with exact source provenance; no duplicate training.
2. AGFII: define one common joint multivariate Student-t or other justified heavy-tail head and compare it with Gaussian and marginal Student-t controls, fitted EWMA/GARCH/VAR controls under identical input cutoffs. Recover ARC-0044 contract first; no real-world qualification until lawful chronological data and license are verified.
3. AEAN: obtain owner-approved canonical observable-state/action-catalog schema, then implement deterministic adapter tests; keep training paused until positive preflight and required reviewer/operator authorization.
4. Coordinator: preserve project separation; no merge, deployment, live trades, external contact, restricted-data download, or self-ratification.

## Evidence classification

- Executed by workers: synthetic A/C/F screen; synthetic chunked GRU training/checkpoint path.
- Executed by coordinator this cycle: GitHub handoff/gate/source retrieval; full-text inspection of the cited SSM paper; static source-contract audit of WM-V2.
- Not executed by coordinator: local Python tests, model training, native WM-V2 smoke, real-data evaluation.
- No architecture is qualified. No superiority claim is made.
