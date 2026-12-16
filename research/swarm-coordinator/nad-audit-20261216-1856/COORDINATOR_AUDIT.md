# NAD coordinator audit — 2026-12-16 18:56 EAT

## Scope and provenance
Coordinator-only, read-only audit of worker outputs. No worker branch, frozen evidence, production code, training weights, broker interface, or execution authority modified.
Repository: CodeCrazeCodeCrazeDev/tradingbot
Coordinator branch: research/swarm-coordinator/nad-audit-20261216-1856
Branch base: 82007bef8e5d31821af7e36a89fd6acbccb01e06 (NAD delivery-gate commit; branch creation succeeded).
AGFII worker pointer: research/swarm-agfii/handoff-v1/research/fnl_handoff/LATEST.json; blob  bfe2c77df666c6779b318a8555f94e0a8b2f1eb0.
AEAN worker pointer: research/swarm-aean/handoff-v1/research/fnl_handoff/LATEST.json; blob 137d0754e6263fce89e5acd3d877ff245cb728a5.
Worker task peeks: both dedicated tasks enabled; latest results are prior completed runs (AEAN run 40e6c7c7-2b50-8330-96d7-81489abea79b, AGFII run 22b11eb3-7ebc-8332-9c17-3377e1515910). These peeks do not prove current worker liveness or shared execution.
The handoff pointers were fetched directly. Gate commits and pinned source were fetched directly. No inference from summary alone.

## AGFII verified status
Handoff records commit base ba04c279e145ffa22b3f1661c2bda7a3550a8413 and status NO_QUALIFIED_ARCHITECTURE.
Coordinator engineering reference: commit 6554ce180f00293bdc7fab8202a7bb8c3be74893, file research/nad_delivery/agfii_backbone.py, fetched blob 0ec25a5238788d96f2cee735dd494d92de0541fd. It defines causal Transformer and GRU candidates with [B,T,A,F] input, boolean availability mask, flattened joint Gaussian output via Cholesky factor. Smoke uses random targets and is engineering-only, not scientific evaluation.
Worker GRU source: research/swarm-agfii/runs/2026-12-16-chunk-gru/chunk_gru.py, fetched blob 8264a3b7767c90cda6cc80911a77e1529ab4438f. Report blob e140e558a4d78f260ccdcba0d975dad3324fa876.
Candidate: GRU(3,24), 2,238 parameters; three synthetic seeds, two epochs, 24 chunks/epoch, chunk length 32, detached hidden state; one CPU thread; reported peak RSS 369,184 KiB.
Reported shift-validation NLL by seed: 1.47332132, 1.34940839, 1.31503344; mean 1.37925438, SD 0.08325774, descriptive t interval [1.17243069,1.58607807]. Coverage reported 0.85398, 0.87815, 0.92548 against nominal 90%.
No matched EWMA/GARCH/DCC comparison for this GRU run; no full joint covariance, multihorizon objective, real licensed chronological data, or independent review. The earlier B01 diagonal-decay result remains rejected (mean NLL 9.62282 vs EWMA 9.61717); do not repeat it.

## Coordinator reproducibility / leakage audit
Preregistered audit question: do training target indices overlap the held-out validation target set in the published GRU script?
Exact source indexing inspected:
- train starts: range(0,768,32), 24 chunks.
- each training target slice: a[lo+1:lo+33].
- final training chunk lo=736 therefore target slice a[737:769], including index 768.
- validation inputs begin at a[768:1099]; validation labels are a[769:1100].
Independent index replay (executed in this coordinator run) confirms index 768 is consumed as a training target and is also the first validation input observation. It is not in the reported validation-label range, so there is no direct duplicate-label overlap; however, the held-out boundary observation has influenced optimizer updates before being used as validation context. Under a strict chronological split with boundary 768, this is one-step label leakage.
Failure criterion: any held-out observation used as a training label fails strict holdout integrity. Result: FAIL for strict boundary=768.
Minimal correction: cap training targets at index 767 (e.g. stop the final training chunk before lo=736, or construct chunks from an explicit train target index set); retain index 768 as validation-time context only after the model is frozen. Then rerun from fresh initialization and checkpoint with corrected split. Do not patch or overwrite the worker branch; worker owns its branch. Recompute all metrics; prior metrics remain exploratory and leakage-contaminated.
No neural retraining was performed by coordinator.

## AEAN verified status
AEAN handoff says AWI-MECH-V5 raw archive recovery returned 404 and ARC-0046 remains unresolved; training pause remains binding.
Binding NAD gate fetched at 7eb4f715cfc493c440e3517c700758004dce0e37, file research/nad_delivery/DELIVERY_GATE.md, blob 118f134043a1a0dd9e0c3132e62a325977909641.
Exact AEAN model file fetched from devin/research-swarm-jepa-controls: aean/model_v1.py blob 12c95daf852fadde6cc8a443082d362aaf912900; typed decision head aean/typed_decision.py blob ac13f6edd4ed64bb4b2bd1e5dc62b64a43574ed2.
These are explicitly untrained reference machinery. Model composition is K3 backbone + EFM + typed decision head. The file documents that the seed preset at vocab 4096 is ~895.7M parameters and vocabulary reduction alone cannot meet its <=200M target; mid-scale starts ~15M. Do not treat the candidate as CPU-small or trained.
AEAN worker latest output confirms no fresh CPU inference tests, adapter implementation, numerical benchmark, durable handoff update, or independent qualification in that work unit. It reports a binding identifiability preflight and positive prospective preflight/reviewer/operator authorization requirement. No training or synthetic experiment authorized by this audit.

## Literature checked this cycle
Gu, Albert; Goel, Karan; Ré, Christopher. “Efficiently Modeling Long Sequences with Structured State Spaces.” arXiv:2111.00396 v1, 2021-10-31; published ICLR 2022. DOI 10.48550/arXiv.2111.00396. Abstract and conference-paper page/PDF source inspected in this cycle (not independently replicated). Claim: DPLR parameterization of continuous-time SSM A enables stable diagonalization/Cauchy-kernel computation and efficient sequence modeling; claims concern established sequence benchmarks, not finance. Limits: no financial regime calibration or economic causal planning evidence; transfer must be tested. Code repository state-spaces/s4 is Apache-2.0; arXiv manuscript license is non-exclusive distribution, not blanket rights to third-party data. Reproducibility requires the exact S4 parameterization, discretization, initialization and kernel implementation—not a generic learned scalar decay.
Sources: https://arxiv.org/abs/2111.00396 ; https://github.com/state-spaces/s4
Derived hypothesis: for AGFII, only a faithful structured SSM challenger is worth screening after the joint probabilistic benchmark contract and clean holdout are fixed; a diagonal-decay surrogate is not S4. Matched controls must include GRU, causal Transformer, EWMA and GARCH/DCC, same input cutoff, task head and tuning budget. Failure if no validation gain with calibration no worse. For AEAN, this paper does not justify overriding identifiability/training gates.

## NAD candidate accounting (evidence visible to coordinator)
AEAN:
- Designed: K3/EFM + typed decision surface (documented).
- Implemented: source exists; no fresh coordinator-run smoke executed.
- Trained: 0 verified under current authorization.
- Evaluated: no new frozen task benchmark verified in this cycle.
- Qualified: 0.
AGFII:
- Designed: common Transformer/GRU probabilistic interface (documented).
- Implemented: reference source; GRU training source.
- Engineering smoke: reference reported previously; source fetched and reviewed, not rerun here.
- Trained: one compact GRU on synthetic data, three seeds, two epochs.
- Evaluated: synthetic shifted validation only; strict holdout audit fails due boundary leakage; no matched comparator.
- Qualified: 0.

## Blockers and next actions
AGFII: worker must repair the split on its own isolated branch, rerun fresh seeds, then execute a preregistered common multi-horizon joint probabilistic benchmark with matched Transformer/GRU/F structured SSM and EWMA/GARCH/DCC. Add cross-asset dependence, tail calibration, PIT/CRPS/QLIKE, regime-shift and abstention metrics. Resolve ARC-0044 exact source/contract and lawful chronological data provenance. No promotion until held-out confirmation and independent review.
AEAN: obtain ARC-0046/CAUSEE admissibility and prospective identifiability decision, official license and ethics determination, and reviewer/operator signoff. Only then reconsider authorized training. Before adding modules, inventory existing K3/EFM/typed interfaces and tests; implement only a demonstrably missing observable-state adapter under current authorization.
Coordinator: no changes to worker branches or frozen releases; no training, deployment, live trading, spend, or authority changes. Additional spend $0.
