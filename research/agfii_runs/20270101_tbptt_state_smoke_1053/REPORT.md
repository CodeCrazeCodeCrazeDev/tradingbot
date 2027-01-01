# AGFII bounded worker result — 2027-01-01

## Repository and pinned state
- Repository: `CodeCrazeCodeCrazeDev/tradingbot`, repository ID 1149706893, public, default branch `master`.
- Verified base SHA: `2a956c9095b673a32bbedcbbad0f7f1a809f582f`.
- New isolated branch created from that exact SHA: `research/swarm-agfii/worker-20270101-tbptt-state-smoke-1053`.
- Stable handoff recovered on `research/swarm-agfii/handoff-v1`; pointer blob at read time `8ac42cdbb228ef44ea710cb14a88bbc6d1f6d187`. It pointed to the 2026-12-31 Student-t NLL numerical parity run, source commit `fbd0f8475773f8bfec5b78ba12e8c6cbbbc04dc6`, and retained `NO_QUALIFIED_ARCHITECTURE`.
- Frozen reference: `research/nad_delivery/agfii_backbone.py` at `6554ce180f00293bdc7fab8202a7bb8c3be74893`, blob `0ec25a5238788d96f2cee735dd494d92de0541fd`. It exposes causal Transformer/GRU with joint Gaussian Cholesky output, but no Student-t head and no stateful chunk-training API.
- Frozen delivery gate: `research/nad_delivery/DELIVERY_GATE.md` at the same commit, blob `118f134043a1a0dd9e0c3132e62a325977909641`. Engineering-ready, trainable, trained, evaluated and qualified remain separate states.
- ARC-0044: not recovered. Stable handoff says archive pointer/data terms absent. Prior worker records one targeted exact-path recovery returning 404 and code search returning no match. No further guessed archive paths or permission assumptions were made.

## Existing evidence recovered (not rerun)
- 2026-12-24 synthetic GARCH-t DGP comparison (3 seeds): mean held-out NLL GARCH-t 1.71794, EWMA-t 1.72778, GRU-t 1.78258, MLP-t 1.86970. Small neural candidates lost to both statistical controls; preserve rejection.
- 2026-12-29 TBPTT engineering smoke: 32-step chunks, hidden carry + detach, 32 optimizer steps; full/chunked inference max error 0; peak RSS 372,736 KiB.
- 2026-12-30 deterministic interruption/resume: model SHA and loss sequence exactly matched; peak RSS 320,868 KiB.
- 2026-12-31 Student-t NLL primitive matched SciPy to max absolute error 3.55e-15 with finite location/scale/df gradients; no forecasting or trained checkpoint.
- Recovered prior profiling: Student-t GARCH fit 0.1992–0.2411 s across seeds; GRU epoch 0.2617–0.3192 s; MLP epoch 0.0782–0.1092 s; full synthetic profile peak RSS 566,416 KiB. These are previously recorded synthetic timings, not rerun here.

## Selected work unit
Test a compact stateful Student-t GRU training loop with short chronological chunks, detached hidden state, stage timing, finite-gradient checks, atomic checkpoint serialization/reload and full-vs-chunked inference equivalence.

Predeclared acceptance:
1. One CPU thread, 1 GiB peak RSS target.
2. Chronological chunk length 32; carry hidden state and detach after each optimizer step.
3. Finite losses for all 32 optimizer steps.
4. Atomic checkpoint writes and model/optimizer state reload.
5. Eval-mode chunked inference exactly equals full-sequence inference.
Falsifiers: nonfinite loss, state mismatch, inference mismatch, checkpoint failure, or memory above 1 GiB.

## Executed result
- Runtime: PyTorch 2.10.0+cpu; one thread; seed 20270101.
- Synthetic sequence: 512 steps, three input channels, volatility regime step at t=320. This is an engineering fixture, not market data.
- Model: GRU hidden width 12 + Student-t location/scale/df head; 651 parameters.
- Training: 2 epochs, 16 chunks/epoch, 32 optimizer steps, chunk length 32; hidden state carried and detached at every chunk boundary; hidden reset between epochs.
- Loss: first -0.72483075, last -1.92230344; all finite. Negative NLL is possible for continuous densities and is not itself an error.
- Full vs chunked eval inference max absolute error: 0.0.
- Checkpoint reload: model state exact equality; optimizer state loaded. Checkpoint 21,506 bytes; SHA-256 `6e3aa2cd69f966ea2585a60caf16409af6b8f29009d1ed5f8c1a5f498f614c08`. Temporary checkpoint path was `/tmp/agfii_tbptt_20270101_q5wv521q.pt` and is ephemeral; only its digest/metrics are durable in this report.
- Mean chunk-step 0.00572 s; p95 0.00840 s; elapsed 0.2064 s; peak RSS 373,248 KiB.
- Reproducible source: `tbptt_studentt_smoke.py`, stored alongside this report.

## Paper inspected this run
Jakub Michańków, “Forecasting Probability Distributions of Financial Returns with Deep Neural Networks,” arXiv:2508.18921v1, submitted 26 Aug 2025; full arXiv HTML inspected, not abstract-only. URL: https://arxiv.org/abs/2508.18921. No DOI or peer-reviewed status was established from inspected metadata. The record describes CNN/LSTM distribution heads (Normal, Student-t, skewed Student-t), walk-forward daily returns for six indices (2000–2021), and NLL/LPS/CRPS/PIT/VaR evaluation. The paper reports skewed Student-t LSTM gains. Important internal consistency issue: it treats PIT p-values such as 2.41e-07 and 5.08e-06 as evidence of good calibration, although such small p-values under a uniformity null indicate rejection, not support for calibration. Its architecture (128/64/32 LSTM, up to 300 epochs) is not compute-matched to compact AGFII models. Underlying data vendor/provenance and data license are not established in the inspected text; linked source code license was not verified. No code/data reused.

Additional primary paper inspected at abstract level: Zexuan Yin and Paolo Barucca, “Neural Generalised AutoRegressive Conditional Heteroskedasticity,” arXiv:2202.11285, submitted 23 Feb 2022. Abstract states time-varying GARCH coefficients parameterized by an RNN, including Student-t innovations, with reported superiority. Full text not inspected this run; code/data/model licenses not verified. This supports only a falsifiable hypothesis, not a result.

## Literature-to-hypothesis update
- H-TBPTT-02: state carry + detach is an engineering-correct streaming implementation, but optimizer updates between chunks make carried hidden states stale relative to the updated weights. Compare detached-state TBPTT against state recomputation/warm-up and overlapping windows on fixed chronological validation. Reject the stateful design if validation proper scores/calibration degrade or if inference equivalence fails.
- H-DF-01: Student-t df learning is not automatically beneficial. Keep df constrained above 2 and test df stability across regimes/seeds; compare Normal and Student-t heads under identical inputs.
- H-SHIFT-01: any adaptive uncertainty/abstention logic must use forecast-time covariates and lagged observed residuals only. Predict first, update only after outcome arrival.

## Blockers and remedy comparison
- Data/license blocker: ARC-0044 immutable pointer and usage terms unavailable. Remedy A: ask the designated archive owner for exact immutable pointer + permission statement. Remedy B: independently nominate a public dataset only after confirming source, license, redistribution/processing terms, timestamp policy and point-in-time availability. Remedy B is safer than guessing an archive path; no public dataset was silently substituted.
- Execution environment: CPU tool was available; no remote runner or paid compute needed.
- Persistence: branch-specific artifacts are durable; no production or AEAN paths touched.

## Decision
- Implemented: standalone Student-t GRU TBPTT smoke source with detached hidden state, checkpoint reload and inference equivalence test.
- Executed: one synthetic seed, two epochs, 32 steps; all engineering checks passed under resource cap.
- Not executed: licensed real-data benchmark, fitted GARCH/EWMA comparison, HMM, multi-seed financial training, held-out financial evaluation, calibration/abstention qualification.
- Independently qualified: no. AGFII remains `NO_QUALIFIED_ARCHITECTURE`.
- No production modifications, deployments, merges, live trades, credential changes, or AEAN edits.

## Exact next action
Recover ARC-0044 immutable archive pointer and explicit data-use terms from its designated owner. If unavailable, obtain approval for a named public dataset and verify its license/provenance and point-in-time data policy before freezing chronological splits. Then run matched GARCH-t, EWMA-t, HMM, MLP and GRU comparisons with multi-seed block-bootstrap uncertainty; preserve the existing synthetic neural rejection. Next recurrent-specific ablation: compare carried detached hidden state with hidden-state recomputation under updated weights, because exact checkpoint resume and inference equivalence do not remove cross-chunk optimizer-state staleness.
