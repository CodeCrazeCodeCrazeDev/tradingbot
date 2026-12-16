"""Research-only backbone interface. No execution authority or claimed calibration."""
import json
import math
import time
import torch
from torch import nn
import torch.nn.functional as F


class Backbone(nn.Module):
    def __init__(self, family, assets=3, features=4, horizons=2, width=48):
        super().__init__()
        self.assets, self.features, self.horizons = assets, features, horizons
        self.dim = assets * horizons
        self.family = family
        self.embed = nn.Linear(2 * assets * features, width)
        self.pos = nn.Parameter(torch.zeros(64, width))
        if family == 'transformer':
            self.core = nn.TransformerEncoder(nn.TransformerEncoderLayer(
                width, 4, width * 2, dropout=0, batch_first=True), 2)
        elif family == 'gru':
            self.core = nn.GRU(width, width, num_layers=2, batch_first=True)
        else:
            raise ValueError('unknown family')
        self.norm = nn.LayerNorm(width)
        self.head = nn.Linear(width, self.dim + self.dim * (self.dim + 1) // 2)
        i, j = torch.tril_indices(self.dim, self.dim)
        self.register_buffer('ii', i)
        self.register_buffer('jj', j)

    def forward(self, x, available):
        if x.ndim != 4 or x.shape[2:] != (self.assets, self.features):
            raise ValueError('expected [batch,time,asset,feature]')
        if not 1 <= x.shape[1] <= 64 or x.shape[0] == 0:
            raise ValueError('invalid batch/time length')
        if available.shape != x.shape or available.dtype != torch.bool:
            raise ValueError('invalid availability mask')
        if not torch.isfinite(x[available]).all() or not available.flatten(1).any(1).all():
            raise ValueError('nonfinite observed input or empty evidence')
        clean = torch.where(available, x, torch.zeros_like(x))
        z = self.embed(torch.cat((clean.flatten(2), available.flatten(2).to(x.dtype)), -1))
        z = z + self.pos[:x.shape[1]]
        if self.family == 'transformer':
            mask = torch.ones(x.shape[1], x.shape[1], dtype=torch.bool, device=x.device).triu(1)
            z = self.core(z, mask=mask)
        else:
            z, _ = self.core(z)
        out = self.head(self.norm(z))
        mean, raw = out.split((self.dim, self.dim * (self.dim + 1) // 2), -1)
        L = raw.new_zeros(*raw.shape[:-1], self.dim, self.dim)
        L[..., self.ii, self.jj] = torch.where(self.ii == self.jj, F.softplus(raw) + 0.05, raw)
        if not torch.isfinite(mean).all() or not torch.isfinite(L).all():
            raise ValueError('nonfinite predictive distribution')
        return mean, L

    def distribution(self, x, available):
        mean, L = self(x, available)
        return torch.distributions.MultivariateNormal(mean[:, -1], scale_tril=L[:, -1])


def smoke():
    torch.set_num_threads(1)
    torch.manual_seed(771)
    results = []
    x = torch.randn(4, 16, 3, 4)
    mask = torch.rand_like(x) > .2
    target = torch.randn(4, 6)  # random target: software plumbing only
    for family in ('transformer', 'gru'):
        start = time.perf_counter()
        m = Backbone(family)
        opt = torch.optim.AdamW(m.parameters(), lr=.001)
        y, L = m(x, mask)
        assert y.shape == (4, 16, 6) and L.shape == (4, 16, 6, 6)
        assert torch.linalg.cholesky_ex(L @ L.transpose(-1, -2)).info.eq(0).all()
        masked = x.clone(); masked[~mask] = float('nan')
        assert torch.allclose(m(masked, mask)[0], y)
        future = x.clone(); future[:, 8:] += 100
        assert torch.allclose(m(future, mask)[0][:, :8], y[:, :8], atol=1e-5)
        for bad_x, bad_mask in ((x, torch.zeros_like(mask)), (torch.full_like(x, float('nan')), mask)):
            try:
                m(bad_x, bad_mask)
                raise AssertionError('invalid evidence accepted')
            except ValueError:
                pass
        d = m.distribution(x, mask)
        assert d.sample((8,)).shape == (8, 4, 6)
        loss = -d.log_prob(target).mean()
        opt.zero_grad(); loss.backward()
        assert all(p.grad is not None and torch.isfinite(p.grad).all() for p in m.parameters())
        opt.step()
        assert torch.isfinite(m.distribution(x, mask).log_prob(target)).all()
        results.append(dict(family=family, parameters=sum(p.numel() for p in m.parameters()),
                            software_checks=8, optimizer_steps=1, elapsed_seconds=time.perf_counter()-start))
    return {'scope':'random tensor engineering smoke only; no intelligence evaluation',
            'torch':torch.__version__, 'threads':torch.get_num_threads(), 'results':results}


if __name__ == '__main__':
    print(json.dumps(smoke(), indent=2))
