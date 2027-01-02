# AGFII adapter test addendum — 2026-12-18

This addendum supplements the cross-system audit ledger in this branch.

## Additional exact-source checks

Environment: Python 3.13.5, PyTorch 2.10.0+cpu, SciPy available, CPU-only, PyTorch intra-op threads set to 1.

- torch.autograd.gradcheck passed for location, lower-triangular scale parameters and degrees of freedom.
- Per-observation degrees of freedom broadcast over a (2, 3) batch/time grid and produced finite log probabilities.
- The previous audit's SciPy reference comparison, covariance factor, invalid-input rejection, and tiny-fixture GRU chunk/mask checks also passed.

Scope is unchanged: source was copied from the exact retrieved GitHub blob into an isolated temporary module. This is not a full checkout or CI run. The GRU equivalence fixture is not the pinned AGFII backbone. No training, real-data benchmark, resource profiling, or independent qualification occurred.
