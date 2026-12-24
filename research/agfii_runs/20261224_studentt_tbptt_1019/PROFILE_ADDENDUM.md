# Stage profiling — 2026-12-24

One-thread CPU profile on the same deterministic synthetic DGP/seeds:
- Student-t GARCH(1,1) fitting: seed 11 0.2056 s (148 Nelder-Mead iterations, success); seed 23 0.2411 s (174, success); seed 47 0.1992 s (138, success). These are isolated repeat timing probes of the same training partition, not additional evaluation samples.
- GRU training mean epoch times across three seeds: [0.2617, 0.3103, 0.3192, 0.3026] s; mean total train time per seed 1.1938 s.
- MLP training mean epoch times: [0.1092, 0.0954, 0.0782, 0.0830] s; mean total train time per seed 0.3658 s.
- Whole original experiment: 6.7063 s; peak RSS 566,416 KiB (<1 GiB target).
- EWMA recursion is linear O(n) per lambda; four candidates were evaluated on the validation interval only. It has no iterative optimizer.
