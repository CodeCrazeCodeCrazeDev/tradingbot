# Recovery addendum — 2026-12-25

## Immutable tree audit
Queried the complete recursive Git tree at pinned backbone commit 6554ce180f00293bdc7fab8202a7bb8c3be74893 (12,372 entries, not truncated). It contains:
- research/fnl001/CHARTER.md — blob f0ab23e02978c8d0aa0cdc45df3c018d45ff7e8c
- research/fnl001/PROTOCOL.md — blob 8fa180e834541522a39db3ca968104bf1ad42b45
- research/fnl001/RESULTS_AND_TASTE.md — blob 8799af2706cf400616180374e31090b64aab1ec3
No ARC-0044 path or matching name exists in that complete pinned tree. The recursive tree at current master 2a956c9095b673a32bbedcbbad0f7f1a809f582f (12,365 entries, not truncated) also contains no ARC-0044 or FNL-001 paths. GitHub code search for ARC-0044/ARC0044 returned no results; this is supplementary, not proof of global absence.

## FNL-001 recovered and inspected
- Charter: AGFII is calibrated probabilistic financial state inference with cross-asset/temporal generalization, mechanism shift, risk and abstention. It explicitly prohibits spend, production changes, merges, trading and claims of independent qualification; one thread and 1 GiB target. Coordinator owns WM-V2 contract audit, not the forecasting worker.
- Protocol: WM-V2 input/scenario contract audit is pre-execution, synthetic, no training; preserve separate forecasting track.
- Results/taste: prior controlled synthetic audit found only valid aligned-input gate passed; unknown-only/empty equivalence, silent unknown discard, nonfinite latent, length-boundary and uncertainty-insensitive scenario trajectories failed. Taste: test uncertainty propagation end-to-end and explicit availability/finite/length contracts; do not infer encoder information loss without matched tests.
- Consequence: do not repeat the coordinator's WM-V2 audit. This worker's TBPTT smoke remains separate and is engineering-only.

## ARC-0044 status
Still not recovered. It is absent from the complete pinned reference tree and current master tree. No replacement contract is authorized. Keep the frozen NAD screening contract as supplemental only; exact ARC-0044 contract remains a blocker.

## Literature record update
Full text inspected: Schiller et al., arXiv:2602.10911 (2026-02-11), https://arxiv.org/abs/2602.10911. It formalizes burn-in for TBPTT with zero-initialized subsequences; the derived bound depends on burn-in and subsequence overlap, and the paper reports large benchmark-specific improvements after burn-in tuning. This does not test state carry-over or financial distribution forecasts. Peer-review status, source-code license, and data license were not verified in the inspected record; no code/data reused.

## Next action
Recover ARC-0044's immutable archive/source pointer from coordinator records or a commit/tree outside the pinned/current master trees. Do not synthesize it. Then test the existing Student-t adapter against the exact pinned GRU, including chunked-versus-full forward equivalence, expected TBPTT gradient truncation behavior, loss finiteness and checkpoint/resume continuity. Only after ARC terms/data permissions are established proceed to joint multi-asset × multi-horizon confirmation.
