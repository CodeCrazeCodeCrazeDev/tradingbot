# AEAN state-contract addendum — 2026-12-18

## Source identities

Repository: `CodeCrazeCodeCrazeDev/aean-private` (GitHub currently reports **public** visibility).

Research branch: `research/swarm-aean/observable-state-gap-20261218`, head `0e0812589318ddf48224e1ada76cc26a79ecc041`.

Exact source blobs:
- `aean/state_encoder.py`: `db94de6d30d3dc78a33ec6e0abeb5b4386baad04`
- `aean/backbone.py`: `49c945faf67afc185642f59c443e4fbd11272ece`
- `aean/model.py`: `66ec74e022ab39aa7b1e3a19321c3477e6176ac0`
- `aean/model_v1.py`: `12c95daf852fadde6cc8a443082d362aaf912900`
- `aean/typed_decision.py`: `ac13f6edd4ed64bb4b2bd1e5dc62b64a43574ed2`
- committed `tests/test_typed_decision.py`: `89123840466c07829f0340af58a8f781b873cd3b`

## Finding AEAN-STATE-001 — silent field aliasing at the state encoder boundary

Severity: High for input integrity / qualification; confidence: High.

The encoder clamps field indices with:
```python
Fidx = torch.arange(Fn, device=state.device).clamp(max=self.n_fields - 1)
```
With `n_fields=19`, a 20-field tensor is accepted and returns 20 embeddings. Feature 19 is silently mapped to field embedding 18. A local CPU reproduction of the exact logic confirmed that zero-valued fields 18 and 19 produce identical embeddings. The type map is positional (0–5 stock, 6–8 flow, 9+ context), not keyed by stable field IDs.

The boundary also lacks field units, source lineage, `observed_at`/`known_at`, decision cutoff, explicit missing/unknown/stale states and catalog version. This is a semantic-integrity gap, not proof that the backbone is inferior.

Failure scenario: a changed field count or ordering is silently accepted; finite tensors continue downstream with the wrong field identity. A shape/finite-only test can miss this.

Tracking issue: https://github.com/CodeCrazeCodeCrazeDev/aean-private/issues/15.

Do not implement guessed economic field semantics. Closure requires a frozen operator-owned field/action catalog, strict ID/order/version/dimension checks, temporal admissibility, explicit missingness and invalid/abstain propagation, mask noninterference and deterministic replay tests.

## Test execution evidence

Environment: Python 3.13.5, PyTorch 2.10.0+cpu, CPU-only, one Torch thread.

- AGFII tests are documented separately in the runner/AGFII addendum.
- AEAN typed-decision component: 14 pytest checks passed against the exact retrieved `typed_decision.py` source, covering schema construction, random/extreme hidden states, verdict grammar, catalog membership, scalar bins, epistemic floor, deterministic decode, malformed-value rejection, non-finite abstention, row isolation and finite-channel checks.
- These 14 checks were reconstructed as a component harness; the committed `tests/test_typed_decision.py` was **not** executed verbatim.
- The full `aean_v1_tiny()` composition and tiny-model tests were **not** run. A complete repository checkout was unavailable; `git clone` failed because the environment could not resolve `github.com`. GitHub file retrieval alone did not provide a local package checkout or connected CI runner.
- No AEAN training, dataset use, or model-weight update occurred.

The current handoff explicitly reports zero tests in the worker's prior run. This coordinator's component harness adds limited structural evidence but does not replace the committed test suite or the tiny-model integration gate.
