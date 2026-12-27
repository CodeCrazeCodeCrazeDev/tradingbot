"""AGFII Student-t head + chronological TBPTT smoke; synthetic engineering only."""
import math, time, resource, json
import torch
from torch import nn
torch.set_num_threads(1)

class DiagStudentTGRU(nn.Module):
    def __init__(self, d=2, h=12):
        super().__init__()
        self.gru = nn.GRU(2*d, h, batch_first=True)
        self.head = nn.Linear(h, 2*d+1)
        self.d = d
    def forward(self, x, hidden=None):
        z, hidden = self.gru(x, hidden)
        q = self.head(z)
        mu = q[..., :self.d]
        scale = torch.nn.functional.softplus(q[..., self.d:2*self.d]) + 1e-3
        df = 2.05 + torch.nn.functional.softplus(q[..., -1:])
        return mu, scale, df, hidden

def nll(y, mu, scale, df):
    z = (y-mu)/scale
    lp = (torch.lgamma((df+1)/2)-torch.lgamma(df/2)
          -0.5*torch.log(df*math.pi)-torch.log(scale)
          -((df+1)/2)*torch.log1p(z.square()/df))
    return -lp.sum(-1).mean()

def run(seed=20261227):
    torch.manual_seed(seed)
    T, d, chunk = 96, 2, 16
    ret = torch.randn(T, d)
    ret[T//2:] *= 2.5  # deterministic variance shift
    x = torch.cat((ret[:-1], ret[:-1].abs()), -1)[None]
    y = ret[1:][None]
    model = DiagStudentTGRU(d=d, h=12)
    opt = torch.optim.Adam(model.parameters(), lr=2e-3)
    hidden, rows = None, []
    t0 = time.perf_counter()
    for start in range(0, x.shape[1], chunk):
        opt.zero_grad(set_to_none=True)
        mu, scale, df, hidden = model(x[:, start:start+chunk], hidden)
        loss = nll(y[:, start:start+chunk], mu, scale, df)
        loss.backward()
        assert all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters())
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        hidden = hidden.detach()
        rows.append({"start": start, "loss": float(loss.detach()),
                     "df_min": float(df.min().detach()), "df_max": float(df.max().detach())})
    mu, scale, df, _ = model(x)
    assert mu.shape == y.shape and scale.shape == y.shape and (scale > 0).all() and (df > 2).all()
    assert torch.isfinite(nll(y, mu, scale, df))
    return {"status":"PASS_TOY_ENGINEERING_SMOKE_ONLY", "torch":torch.__version__,
            "threads":torch.get_num_threads(), "parameters":sum(p.numel() for p in model.parameters()),
            "chunk_rows":rows, "elapsed_seconds":time.perf_counter()-t0,
            "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "limitations":"synthetic; diagonal conditional Student-t, no cross-asset dependence; no benchmark/qualification"}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
