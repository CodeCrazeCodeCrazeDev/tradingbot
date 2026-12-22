# AGFII bounded worker evidence — 2026-12-22

## Identity and provenance
- Repository: CodeCrazeCodeCrazeDev/tradingbot (public; connector-visible; default branch master).
- Verified base commit: ba04c279e145ffa22b3f1661c2bda7a3550a8413.
- Isolated worker branch: research/swarm-agfii/chunk-smoke-20261222-01 (created from that exact SHA).
- Scope: AGFII only. No AEAN edits, production paths, deployment, merge, trading or credentials.
- Existing coordinator handoff branch research/swarm-agfii/handoff-v1 was read only. Its latest JSON blob at read time: 97f6aa3b4d1dfe1b302af50a79683fef0e862dc3.

## Recovered frozen contracts and evidence
- NAD-AGFII common benchmark v1.0: research/swarm-agfii/runs/2026-12-16-reference-audit/CONTRACT.md, blob 8a5b29da7a6b2ff876ddfcf204aa9bae9ad86458.
- Pinned reference: commit 6554ce180f00293bdc7fab8202a7bb8c3be74893, source blob 0ec25a5238788d96f2cee735dd494d92de0541fd. Reference has causal Transformer and GRU, but output is location plus lower-triangular scale, not Student-t degrees-of-freedom; distribution() uses MultivariateNormal. It is an engineering reference, not a Student-t forecasting implementation.
- Prior chunk-GRU report: blob e140e558a4d78f260ccdcba0d975dad3324fa876; 3 seeds, 2 epochs, chunk length 32, hidden carried/detached, 2,238 parameters, synthetic-only, no GARCH/EWMA/joint multi-horizon comparison.
- Student-t adapter: blob 60cc671fb0f7309b5c8585713b31098baa0daa24. It supplies a multivariate Student-t log density and stateful chunk forward but has no executed current-cycle regression evidence.
- ARC-0044 exact source/contract: NOT RECOVERED. GitHub code search for ARC-0044 returned no results; known path attempts and handoff record confirm unresolved. NAD contract does not supersede ARC-0044.
- FNL-001: not recovered; coordinator-owned contract remains unavailable.
- Handoff-listed synthetic-volshift report was previously 404 on handoff branch; it remains unverified.

## Work unit and acceptance
Selected work: independently smoke-test chronological GRU chunk carry/detach and verify full-sequence/chunked inference equivalence. This is a bounded engineering prerequisite, not the full Student-t comparison.
Acceptance: 3 seeds complete two epochs; hidden state carried between chronological chunks and detached after optimizer step; full-sequence and chunked inference outputs agree within 1e-6; finite losses; one thread; peak RSS <1 GiB.
Falsifier: non-finite loss/gradient, chunk equivalence error >1e-6, resource cap breach, or inability to complete all seeds.

## Executed result
- Environment: PyTorch 2.10.0+cpu, Linux x86_64, torch threads=1.
- Synthetic tensor shape: x [4,96,3,4], target [4,96,3]; six chronological chunks of 16; two epochs per seed; seed values 136021, 136022, 136023.
- Candidate: 10,302 parameters; GRU hidden state carried across chunks and detached after each optimizer update; Student-t df=5 marginal loss used only as a smoke objective (diagonal scale; NOT a joint multivariate forecast).
- Seed 136021 epoch mean NLL: 2.4794410, 1.4710042; 0.06138 s.
- Seed 136022 epoch mean NLL: 2.2807389, 1.1470719; 0.05767 s.
- Seed 136023 epoch mean NLL: 1.8936033, 1.0725913; 0.05125 s.
- Chunk/full inference maximum absolute difference: 0.0 for all three seeds.
- Peak RSS: 373760 KiB; elapsed total: 0.17742 s.
- All three seeds completed; no resource breach. This is synthetic engineering evidence only; NLLs are not comparable to any prior report because task, dimensions, data generator, chunk length and objective differ.

## Paper inspected this cycle
Kushagra Pandey, Jaideep Pathak, Yilun Xu, Stephan Mandt, Michael Pritchard, Arash Vahdat, Morteza Mardani, “Heavy-Tailed Diffusion Models,” ICLR 2025, proceedings version, full PDF inspected: https://proceedings.iclr.cc/paper_files/paper/2025/file/1d5b9233ad716a43be5c0d3023cb82d0-Paper-Conference.pdf ; arXiv:2410.14171. Peer-reviewed ICLR 2025.
Exact claim inspected: replaces Gaussian perturbation/prior with multivariate Student-t, derives a heavy-tail denoising posterior and gamma-power-divergence objective; reports improved extreme-tail estimation on high-resolution weather data. Limitations: generative diffusion, not causal market forecasting; weather transfer is not financial evidence; expensive and unnecessary for current CPU benchmark. Code/data licenses were not verified; no reuse authorized. Reproducibility requires source/data/license review and faithful objective/sampler implementation.
Derived hypothesis: for AGFII, first test whether a low-dimensional shared Student-t scale-mixture or learned degrees-of-freedom improves joint tail calibration over Gaussian/Student-t statistical controls; do not import diffusion architecture absent evidence. Matched baseline: identical causal features and horizon targets, compare Gaussian vs Student-t likelihood with same GRU/MLP capacity, plus fitted EWMA/GARCH. Reject if held-out joint NLL, tail calibration or shift risk-coverage does not improve under preregistered thresholds.

## Decision and next action
- This work unit PASSED its engineering smoke criteria.
- It does not qualify any architecture. No joint covariance, multi-horizon benchmark, fitted GARCH/EWMA controls, real data, untouched real-world test, confidence intervals, calibration or independent review were executed.
- Keep statistical controllers and all frozen gates intact. ARC-0044 and FNL-001 remain blockers; no real-world data license/authorization was established.
- Next: recover ARC-0044 and FNL-001 from coordinator immutable references; then execute frozen common joint Student-t benchmark on authorized chronological data. Extend this smoke only after contract recovery to validate multi-layer hidden-state semantics and checkpoint resume. No production changes.
