# Pinned GRU + Student-t adapter smoke — 2026-12-25

## Provenance
- Backbone source: commit 6554ce180f00293bdc7fab8202a7bb8c3be74893, blob 0ec25a5238788d96f2cee735dd494d92de0541fd.
- Adapter source: research/swarm-agfii/runs/2026-12-17-student-t-interface/student_t_adapter.py, blob 60cc671fb0f7309b5c8585713b31098baa0daa24.
- Execution used an in-memory faithful reconstruction of the pinned GRU class and adapter implementation from those inspected source files; this was not a full checkout or repository-installed module test.

## Predefined smoke gates
1. GRU only; chronological chunk positions strictly increase.
2. Carried hidden state produces identical outputs to a full-sequence forward pass when weights are unchanged.
3. Student-t joint log likelihood finite and differentiable.
4. Hidden state detached at every optimizer boundary; all gradients finite.
5. One CPU thread and <1 GiB peak RSS.
Falsifiers: output/scale mismatch, nonfinite likelihood/gradient, state graph crossing optimizer boundary, invalid mask/position accepted, or resource cap exceeded.

## Executed
- PyTorch 2.10.0+cpu, one thread.
- Architecture: pinned reference GRU, assets=3, features=4, horizons=2, width=48; 33,915 parameters.
- Synthetic input shape [batch,time,asset,feature]=[2,12,3,4]; target [2,12,6]; chunks of 4 timesteps.
- Full vs chunked maximum absolute difference: location=0.0; scale-tril=0.0.
- Three optimizer chunks with carried then detached hidden state.
- Student-t(df=5) joint log-likelihood losses: 6.5333962440, 5.1633882523, 5.8352489471.
- All gradients finite: true; hidden state detached at every boundary: true.
- Runtime: 0.045691 seconds; peak RSS: 373276 KiB.
- This confirms the adapter's basic state/shape/likelihood plumbing in a synthetic reconstruction. It does not validate the exact checked-out module integration, statistical correctness beyond implementation-level smoke, training convergence, market prediction or benchmark performance.

## Decision
- Adapter engineering smoke: PASS (synthetic, reconstructed source).
- TBPTT gradient-equivalence: NOT established. Forward equivalence is exact, but truncated gradients are intentionally different from full BPTT because cross-chunk credit assignment is cut at detach. The required next test is a gradient-scope assertion: within-chunk gradients flow; no gradient crosses detach; compare against full BPTT to quantify truncation bias, not to demand equality.
- Student-t comparison: NOT RUN in this cycle. The 2026-12-24 scalar synthetic comparison already rejected a neural winner; do not repeat it.
- Qualification: NO_QUALIFIED_ARCHITECTURE.

## Next
Recover ARC-0044 immutable contract/archive source and authorized chronological data terms. Then run the frozen joint multi-asset × multi-horizon Student-t benchmark. Before that, add a gradient-scope test and checkpoint-resume equivalence test against the exact adapter source in a complete pinned checkout.
