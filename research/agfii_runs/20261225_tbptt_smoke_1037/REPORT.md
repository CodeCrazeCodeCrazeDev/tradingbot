# AGFII bounded worker run — 2026-12-25

## Identity and provenance
- Repository: CodeCrazeCodeCrazeDev/tradingbot (public; GitHub repository ID 1149706893).
- Default branch: master; base SHA verified before branch creation: 2a956c9095b673a32bbedcbbad0f7f1a809f582f.
- Worker branch: research/swarm-agfii/worker-20261225-tbptt-smoke-1037; isolated from existing research branches.
- Handoff branch read: research/swarm-agfii/handoff-v1.
- Handoff pointer blob SHA read: 543f872905f5306bdfae70407830e2ddb9f6f19e.
- Existing latest cycle: research/fnl_handoff/runs/2026-12-24-agfii-studentt-tbptt.json (run agfii-studentt-tbptt-20261224-1019).
- Frozen reference: commit 6554ce180f00293bdc7fab8202a7bb8c3be74893; backbone source blob 0ec25a5238788d96f2cee735dd494d92de0541fd.
- Frozen benchmark contract: research/swarm-agfii/runs/2026-12-16-reference-audit/CONTRACT.md, blob 8a5b29da7a6b2ff876ddfcf204aa9bae9ad86458.

## Work unit and preregistered engineering acceptance
Question: can the GRU be trained over short chronological chunks while carrying hidden state, detaching it at optimizer boundaries, and saving a resumable checkpoint after each chunk?
Pass criteria: finite loss/gradients; hidden state has no grad_fn at every boundary; exactly reproducible forward outputs between full-sequence and chunked inference for unchanged weights; one CPU thread; peak RSS <1 GiB; atomic per-chunk checkpoint writes.
Falsifier: any state reset/order error, nonfinite gradient, non-detached hidden state, nonzero forward equivalence error, or resource limit breach.

## Execution
- Implemented and executed standalone synthetic PyTorch GRU TBPTT smoke (source: TBPTT_SMOKE.py).
- Environment: PyTorch 2.10.0+cpu; CPU threads=1.
- Input [time,batch,features]=[96,4,5]; hidden=12; chunk=16; 2 epochs.
- Optimizer steps/checkpoints: 12.
- First/last chunk losses: 1.0333381891 / 0.9253297448 (not a scientific metric).
- Maximum pre-clipping gradient norm: 1.1300147772.
- Hidden state detached at all chunk boundaries: true.
- Full-sequence vs carried-state chunked inference max absolute difference: 0.0.
- Runtime: 0.148875587 s.
- Peak RSS: 371712 KiB (<1048576 KiB target).
- Checkpoints were written per chunk to the ephemeral execution workspace; this repository artifact contains the reproducible source and aggregate results, not those ephemeral weight files.
- Data: generated synthetic tensors only. No financial dataset, no statistical fit, no Student-t comparison in this work unit.

## Recovery findings
- Handoff status remains NO_QUALIFIED_ARCHITECTURE.
- Latest 2026-12-24 scalar synthetic screen: mean test NLL GARCH_t 1.717941751; EWMA_t(df=8) 1.7277775235; GRU_t 1.7825846981; MLP_t 1.869698318. Statistical controls beat both neural challengers. Paired seed CIs included zero (n=3); scalar screen does not meet joint multi-asset × multi-horizon frozen scope.
- Reported profile from that run: GARCH fit 0.1992–0.2411 s/seed; GRU epoch 0.2617–0.3192 s; MLP epoch 0.0782–0.1092 s; peak RSS 566416 KiB; one thread.
- Prior chunk-GRU evidence: 3 seeds, 2 epochs, 24 chunks/epoch, chunk length 32, carried/detached state; synthetic only; no GARCH/EWMA comparison in that run.
- ARC-0044 exact source/contract and FNL-001 charter remain unrecovered. Exact ARC-0044/FNL-001 strings yielded no repository code-search hits; do not infer absence globally from search indexing.
- The 2026-12-24 handoff references report/source artifacts that were not retrievable at the recorded paths from handoff-v1; treat those artifact files as not independently inspected in this run.

## Literature-to-hypothesis registry
- Schiller, Julian D.; Heinrich, Malte; Lopez, Victor G.; Müller, Matthias A. “Tuning the burn-in phase in training recurrent neural networks improves their performance.” arXiv:2602.10911, submitted 2026-02-11, version inspected via arXiv full HTML. Not peer-reviewed status verified here. Full text inspected. It formalizes burn-in for TBPTT and reports strong sensitivity to burn-in; it uses zero-initialized subsequences and studies a theoretical regret bound depending on burn-in and overlap. It does not establish financial forecasting superiority or Student-t calibration. License/code/data license not verified from inspected text; no reuse of paper code/data. Reproducibility requires its stated dataset/implementation details, which were not replicated here.
- Project hypothesis: retain carried hidden state across adjacent chronological chunks and detach only at optimizer boundaries; separately tune burn-in/overlap on validation only. Falsifier: no improvement or worse held-out joint NLL/calibration against matched controls, or unstable long-memory behavior. This is a systems correctness test, not evidence of predictive superiority.

## Decisions
- TBPTT engineering smoke: PASS within this isolated toy harness.
- Production/reference adapter integration: NOT IMPLEMENTED.
- Statistical comparison: NOT RUN in this work unit; do not repeat the 2026-12-24 scalar synthetic comparison as if it were fresh evidence.
- ARC-0044 contract closure: BLOCKED.
- Scientific qualification: NOT QUALIFIED; no real-world data, untouched joint confirmation test, or independent reviewer.
- No production modifications, deployment, merge, live trades, credentials, or AEAN edits.

## Next exact action
Recover ARC-0044 and FNL-001 immutable source/contract references through repository commit/tree inspection (not fuzzy search alone); then validate the existing Student-t adapter against the pinned backbone with a TBPTT gradient/training equivalence test. After those contracts are confirmed, run the preregistered joint multi-asset × multi-horizon Student-t benchmark with train-only transforms, GARCH-t/EWMA/MLP controls, at least three seeds, shift strata, calibration and abstention metrics. Do not select on confirmation data.
