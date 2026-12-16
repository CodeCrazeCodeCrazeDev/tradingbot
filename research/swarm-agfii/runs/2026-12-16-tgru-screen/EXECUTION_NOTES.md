# Reproduction source summary
# The executed implementation used torch 2.10.0+cpu and numpy 2.3.5.
# Core architecture: torch.nn.GRU(input_size=2, hidden_size=12, batch_first=True)
# followed by Linear(12,3), mapping to StudentT(df=softplus(raw_df)+2.05,
# loc=raw_mu, scale=softplus(raw_scale)+0.05). 615 trainable parameters.
# Training: chronological train segment only; 32-step chunks; carry h between
# chunks; after each optimizer step set h = h.detach(); AdamW lr=0.004;
# gradient norm clipped to 1.0; 3 epochs; seeds 4201,4202,4203.
# DGP: standard_t(5) innovations; scale 0.7 for t<950, 1.8 thereafter.
# x[t]=[y[t-1], mean(abs(y[max(0,t-32):t]))].
# Control: EWMA variance lambda=.94, initialized with variance(y[:800]);
# zero mean, Student-t df=5, scale=sqrt(var*3/5); update using y[t-1]^2.
# Exact executed metrics and limitations are in METRICS.json. This artifact is
# a concise executable-method record, not a runnable script; no raw data saved.
