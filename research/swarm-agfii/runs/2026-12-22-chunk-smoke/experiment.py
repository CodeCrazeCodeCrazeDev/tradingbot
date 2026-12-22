"""AGFII chunked-GRU synthetic engineering smoke; no market-data qualification."""
import json, math, resource, time
import torch
from torch import nn
import torch.nn.functional as F

torch.set_num_threads(1)

class TinyGRU(nn.Module):
    def __init__(self, assets=3, features=4, width=24, max_time=96):
        super().__init__()
        self.assets, self.features = assets, features
        self.embed = nn.Linear(2 * assets * features, width)
        self.pos = nn.Parameter(torch.zeros(max_time, width))
        self.core = nn.GRU(width, width, 2, batch_first=True)
        self.norm = nn.LayerNorm(width)
        self.head = nn.Linear(width, 2 * assets)

    def prep(self, x, mask, offset):
        clean = torch.where(mask, x, torch.zeros_like(x))
        z = self.embed(torch.cat((clean.flatten(2), mask.flatten(2).float()), -1))
        return z + self.pos[offset:offset + x.shape[1]]

def student_t_nll(mu, scale, y, df=5.0):
    d = y.shape[-1]
    q = ((y - mu) / scale).square().sum(-1)
    logdet = 2 * torch.log(scale).sum(-1)
    return -(torch.lgamma(mu.new_tensor((df+d)/2)) - torch.lgamma(mu.new_tensor(df/2))
             - 0.5 * (d * math.log(df*math.pi) + logdet)
             - 0.5 * (df+d) * torch.log1p(q/df)).mean()

def run():
    rows, total = [], time.perf_counter()
    for seed in (136021, 136022, 136023):
        torch.manual_seed(seed)
        model = TinyGRU()
        opt = torch.optim.AdamW(model.parameters(), lr=0.002)
        x = torch.randn(4, 96, 3, 4)
        mask = torch.rand_like(x) > 0.1
        y = torch.stack([0.15*x[:,:,a,0] + 0.1*x[:,:,a,1] for a in range(3)], -1)
        y[:, 64:] *= 2.2
        epoch_losses, stage = [], time.perf_counter()
        for _epoch in range(2):
            hidden, losses = None, []
            for start in range(0, 96, 16):
                xb, mb, yb = x[:,start:start+16], mask[:,start:start+16], y[:,start:start+16]
                z = model.prep(xb, mb, start)
                z, hidden = model.core(z, hidden)
                mu, raw = model.head(model.norm(z)).chunk(2, -1)
                scale = F.softplus(raw) + 0.05
                loss = student_t_nll(mu, scale, yb)
                opt.zero_grad(); loss.backward(); opt.step()
                hidden = hidden.detach()
                losses.append(float(loss.detach()))
            epoch_losses.append(sum(losses)/len(losses))
        model.eval()
        with torch.no_grad():
            z = model.prep(x, mask, 0)
            full, _ = model.core(z)
            hidden, pieces = None, []
            for start in range(0, 96, 16):
                zc = model.prep(x[:,start:start+16], mask[:,start:start+16], start)
                part, hidden = model.core(zc, hidden)
                pieces.append(part)
            error = float((full - torch.cat(pieces, 1)).abs().max())
        rows.append(dict(seed=seed, epoch_mean_nll=epoch_losses,
                         chunk_equivalence_max_abs=error,
                         train_seconds=time.perf_counter()-stage,
                         parameters=sum(p.numel() for p in model.parameters())))
    return dict(scope="synthetic engineering smoke only", torch=torch.__version__,
                threads=torch.get_num_threads(), records=rows,
                total_seconds=time.perf_counter()-total,
                maxrss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
