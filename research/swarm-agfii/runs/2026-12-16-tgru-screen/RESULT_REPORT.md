# AGFII T-GRU heavy-tail screen — 2026-12-16

## Preregistered question
Does a compact causal recurrent Student-t forecaster outperform a causal EWMA Student-t volatility baseline under a heavy-tailed volatility-regime transition?

## Frozen protocol
- Synthetic DGP only: iid Student-t(5) innovations, scale 0.7 through t=949 and 1.8 thereafter.
- Inputs at t: previous return and trailing-32 absolute-return mean, computed strictly from observations before t.
- Chronological split: train [1,800), validation [800,1,050), untouched test [1,050,1,400).
- GRU(2->12) + Student-t location/scale/df head; 615 parameters; three seeds; 3 epochs; chunks of 32; hidden state carried across training chunks and detached after every chunk.
- Control: zero conditional mean, Student-t df=5, EWMA variance lambda=.94 initialized on training segment; only past squared returns update variance.
- Primary metric: mean Student-t negative log likelihood (lower is better). Fail if neural mean test NLL is not below control and validation does not support selection.

## Executed results
Neural test NLL by seeds 4201/4202/4203: 2.97415 / 2.65120 / 2.64651.
EWMA Student-t test NLL: 2.31488 / 2.22623 / 2.17988.
Paired neural-minus-control test NLL: +0.65927 / +0.42497 / +0.46662; mean +0.51695; SD 0.12499; descriptive paired t 95% interval [+0.20645,+0.82745]. Neural loses on every seed. Validation also loses on every seed (neural 1.832-1.858; EWMA 1.665-1.687).

## Decision
**REJECT this GRU Student-t challenger for this synthetic screen.** It is materially worse than the simpler volatility controller. Training loss decreases, but out-of-sample NLL deteriorates under the volatility shift. This is evidence against this specific small recurrent configuration/training budget, not against recurrent models generally.

## Resource evidence
PyTorch 2.10.0+cpu; one thread; 615 parameters; training wall time 0.286-0.344 s per seed; observed process RSS at result capture 406.17 MiB (not a strict peak sampler).

## Leakage and scope checks
- Input features use only lagged returns and trailing values ending at t-1.
- Split is chronological; test is evaluated after all model choices; no tuning on test.
- Recurrent state is reset at validation/test segment boundaries, avoiding state carry across splits. This also limits available recurrent context.
- Synthetic data only; no market data, no cross-asset dependence, no fitted GARCH, no CRPS/PIT coverage, no abstention study, no independent review.
- Not an architecture qualification or real-world result.

## Literature-driven hypothesis
Gu, Goel & Ré, “Efficiently Modeling Long Sequences with Structured State Spaces,” ICLR 2022, arXiv:2111.00396, full OpenReview PDF inspected this cycle. The paper's continuous latent SSM and dual recurrent/convolutional computation motivate a future *true structured SSM* candidate; a plain GRU or diagonal decay pool is not S4. S4 claims near-linear state/convolution computation and long-range benchmark gains, but these do not establish financial forecast quality. Official code repository is Apache-2.0; paper arXiv distribution license is non-exclusive distribution (not a blanket reuse license for all assets).

## Next action
Do not repeat this exact GRU setup. Build a common multivariate Student-t likelihood benchmark with covariance output and identical input cutoff/splits across A/C/F plus fitted EWMA/GARCH/DCC. Before real-world confirmation, verify dataset redistribution/use license and retrieve the exact ARC-0044 frozen contract. Keep architecture status NO_QUALIFIED_ARCHITECTURE.
