# Statistical addendum — paired seed deltas

For each synthetic seed, paired difference is model test NLL minus fitted GARCH-t test NLL (positive means worse):
- EWMA-t: [0.008418, 0.006564, 0.014525], mean 0.009836, descriptive seed-level t 95% CI [-0.000512, 0.020183].
- GRU-t: [0.032656, 0.062137, 0.099137], mean 0.064643, descriptive seed-level t 95% CI [-0.018107, 0.147393].
- MLP-t: [0.078989, 0.136989, 0.239291], mean 0.151757, descriptive seed-level t 95% CI [-0.049869, 0.353382].

All intervals include zero because only three independent DGP seeds were run. These are descriptive, not a qualification CI. In particular, the NAD frozen gate requires the lower bound of the candidate's paired 95% CI for improvement over the strongest statistical control to exceed zero and a >=0.01 nat/observation validation gain; neither neural candidate comes close to that criterion. No architecture advance.
