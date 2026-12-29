# AGFII bounded worker result — 2026-12-29

## Identity and recovery
- Repository ID: 1149706893; public repository `CodeCrazeCodeCrazeDev/tradingbot`; default branch `master`.
- Verified master HEAD before branch creation: `2a956c9095b673a32bbedcbbad0f7f1a809f582f`.
- New isolated branch: `research/swarm-agfii/worker-20261229-tbptt-detach-1041`, created from that exact SHA. Existing worker branches were read-only.
- Stable handoff branch HEAD at recovery: `e7276f815fbc4d74548c7966514493a94a23b8c5`; latest checkpoint branch HEAD: `1342e5eec0ef5e467bf38b87a6e24576f9690247`.
- Latest pointer `research/fnl_handoff/LATEST.json` blob `993bca30237bbf1a51ed372e8cc9d01ed5e10670`: latest cycle 2026-12-28 online calibration probe; decision exploratory synthetic EWMA location/scale PASS, ARC-0044 not recovered, no licensed chronological data, no qualified architecture.
- Frozen delivery gate at pinned commit `6554ce180f00293bdc7fab8202a7bb8c3be74893`, `research/nad_delivery/DELIVERY_GATE.md`, blob `118f134043a1a0dd9e0c3132e62a325977909641`. It explicitly separates engineering-ready, trainable, trained, evaluated and qualified; random-target optimizer steps are plumbing only.
- Reference backbone at same pinned commit: `research/nad_delivery/agfii_backbone.py`, blob `0ec25a5238788d96f2cee735dd494d92de0541fd`. Transformer/GRU joint Gaussian head; no stateful chunk-training interface; known limitations include Gaussian tails and no financial benchmark.
- ARC-0044: not recovered from verified repository evidence in this cycle. Latest handoff says immutable archive pointer and data-use terms missing. No source or data permission inferred.

## Selected work unit
Implement and execute a minimal stateful GRU truncated-BPTT engineering smoke. Acceptance:
1. chronological chunks of 32, hidden state carried forward and detached at each boundary;
2. finite loss/gradients and 32 optimizer steps over two epochs;
3. chunked inference exactly reproduces full-sequence inference in eval mode;
4. atomic checkpoint write; one CPU thread; peak RSS below 1 GiB.
Falsifier: nonfinite loss, inference mismatch, checkpoint failure, or resource cap breach.

## Executed local smoke
- Runtime: PyTorch 2.10.0+cpu, one thread.
- Candidate: GRU hidden 16, input width 8, output width 2; 1,282 parameters.
- Synthetic chronological sequence length 512, volatility step at t=320; not financial data.
- 32 chunks/epoch? 16 chunks per epoch, chunk length 32; two epochs; 32 optimizer steps.
- First loss -0.02633096; last loss -0.24124736; all losses finite.
- Full-vs-chunked inference max absolute error: 0.0.
- Checkpoint saved atomically in unique local run directory; 23,401 bytes; SHA-256 `d3d4492e318699dab889921c4ba9ac7154a80719dcac53c65cbd5d57c157a4fa`.
- Elapsed 0.1439 s; peak RSS 372,736 KiB; mean chunk-step 0.00401 s.
- Local runtime path: `/tmp/agfii_tbptt_20261229_9a0643ip` (ephemeral to this execution environment; repository source is durable).

## Interpretation
This closes a narrow recurrent state/gradient plumbing gap: numerical state continuity across chunks is correct, and the hidden-state graph is detached at each boundary. It does not prove convergence, useful forecasts, calibrated Student-t output, regime robustness or financial intelligence. The synthetic target and two-epoch run are only an engineering smoke. No statistical fitting or GARCH/EWMA/Student-t comparison was run here because ARC-0044 permissions and a lawful chronological benchmark are still unverified.

## Paper-driven hypothesis
Huang, Chenfeng; Ma, Zixuan; Michailidis, George. “Model-Agnostic Online Certificate-Driven Calibration for Time Series Forecasting Under Distribution Shift.” UAI 2026, PMLR 337:2244–2273; publisher page dated 2026, paper listed in proceedings. DOI not shown on publisher page. Publisher HTML/abstract inspected; PDF retrieval failed, so full-text inspection is NOT claimed. Exact abstract claims: online martingale PAC-Bayes certificates for temporally dependent shifted series; gated Bayesian residual calibration; predict-then-update. Limitations to test: assumptions behind finite-sample guarantees, shift-dependent loss behavior, and whether adaptive calibration improves sharpness/CRPS rather than merely widening intervals. Code link listed by publisher is not independently verified; no code or data reused and no license asserted.
- Hypothesis H-TBPTT-01: stateful chunked GRU training can reduce activation retention while preserving causal inference semantics. Falsify if chunked inference differs from full-sequence inference or validation joint NLL/calibration fails to improve against matched statistical controls.
- Next architecture hypothesis: continuous latent state is only worth retaining if it adds validation benefit over EWMA/GARCH/HMM with identical observed information and chronological splits. Multiscale representations must be ablated against single-scale recurrence. Abstention should be triggered by pre-outcome uncertainty/shift diagnostics, not post-outcome leakage.

## Status
- Implemented: standalone GRU chunked-training helper and atomic per-epoch checkpoint path in this worker artifact.
- Executed: one synthetic seed, two epochs, 32 chunk steps; engineering smoke passed.
- Not executed: multi-seed scientific training, Student-t forecast comparison, GARCH fit, licensed real-world benchmark, joint multi-asset/multi-horizon calibration, abstention benchmark.
- Independently qualified: no. Overall AGFII remains `NO_QUALIFIED_ARCHITECTURE`.
- No production code, trading authority, deployment, merge or live action changed.

## Exact resume
1. Recover ARC-0044 immutable archive pointer and explicit data-use terms; one targeted archive recovery attempt only, then request approved public dataset and point-in-time protocol.
2. Freeze chronological train/validation/test and shift splits before tuning.
3. Run matched GARCH-t, EWMA-t, HMM, MLP and GRU challengers; report joint NLL, CRPS, PIT, conditional coverage, sharpness, shift and abstention; bootstrap by time blocks, not IID rows.
4. Extend this TBPTT helper to multi-seed checkpoint/resume and compare gradient accumulation/chunk lengths as an ablation; verify exact checkpoint resume before combining seed results.
