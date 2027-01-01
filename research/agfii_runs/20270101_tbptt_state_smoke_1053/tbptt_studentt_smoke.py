"""AGFII TBPTT state-carry engineering smoke; synthetic, research-only."""
import hashlib, json, os, resource, tempfile, time
import numpy as np
import torch
from torch import nn
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.manual_seed(20270101)
np.random.seed(20270101)

class StudentTGRU(nn.Module):
    def __init__(self, hidden=12):
        super().__init__()
        self.gru = nn.GRU(3, hidden, batch_first=True)
        self.head = nn.Linear(hidden, 3)
    def forward(self, x, h=None):
        z, h = self.gru(x, h)
        o = self.head(z)
        return o[..., 0], torch.nn.functional.softplus(o[..., 1]) + 1e-4, 2 + torch.nn.functional.softplus(o[..., 2]), h

def nll(y, loc, scale, df):
    z = (y - loc) / scale
    lp = (torch.lgamma((df + 1) / 2) - torch.lgamma(df / 2)
          - .5 * (torch.log(df) + np.log(np.pi)) - torch.log(scale)
          - ((df + 1) / 2) * torch.log1p(z.square() / df))
    return -lp.mean()

def main():
    T, chunk = 512, 32
    x = torch.randn(1, T, 3)
    vol = torch.ones(T) * .25
    vol[320:] = .8
    y = (.15 * torch.sin(torch.arange(T) / 19) + torch.randn(T) * vol).view(1, T)
    model = StudentTGRU()
    opt = torch.optim.AdamW(model.parameters(), lr=.004)
    losses, steps = [], []
    start = time.perf_counter()
    h = None
    for epoch in range(2):
        for s in range(0, T, chunk):
            t = time.perf_counter()
            opt.zero_grad(set_to_none=True)
            loc, scale, df, h = model(x[:, s:s+chunk], h)
            loss = nll(y[:, s:s+chunk], loc, scale, df)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step()
            h = h.detach()
            losses.append(float(loss.detach()))
            steps.append(time.perf_counter() - t)
        h = None
    ckpt = {"model": model.state_dict(), "optimizer": opt.state_dict(),
            "rng": torch.get_rng_state(), "epoch": 2}
    fd, path = tempfile.mkstemp(prefix="agfii_tbptt_", suffix=".pt")
    os.close(fd)
    torch.save(ckpt, path)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    clone = StudentTGRU()
    opt2 = torch.optim.AdamW(clone.parameters(), lr=.004)
    state = torch.load(path, map_location="cpu", weights_only=False)
    clone.load_state_dict(state["model"]); opt2.load_state_dict(state["optimizer"])
    assert all(torch.equal(a, b) for a, b in zip(model.state_dict().values(), clone.state_dict().values()))
    model.eval()
    with torch.no_grad():
        full, _ = model.gru(x)
        h = None; parts = []
        for s in range(0, T, chunk):
            z, h = model.gru(x[:, s:s+chunk], h)
            parts.append(z)
        err = float((full - torch.cat(parts, 1)).abs().max())
    assert err == 0.0 and np.isfinite(losses).all()
    out = {"scope":"synthetic engineering smoke only; not financial qualification",
           "seed":20270101,"torch":torch.__version__,"threads":torch.get_num_threads(),
           "sequence_length":T,"chunk_length":chunk,"epochs":2,"optimizer_steps":len(losses),
           "parameters":sum(p.numel() for p in model.parameters()),
           "loss_first":losses[0],"loss_last":losses[-1],"all_losses_finite":True,
           "chunked_vs_full_eval_max_abs_error":err,"checkpoint_bytes":os.path.getsize(path),
           "checkpoint_sha256":digest,"mean_chunk_step_seconds":float(np.mean(steps)),
           "p95_chunk_step_seconds":float(np.quantile(steps,.95)),
           "elapsed_seconds":time.perf_counter()-start,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    print(json.dumps(out, indent=2))
if __name__ == "__main__":
    main()
