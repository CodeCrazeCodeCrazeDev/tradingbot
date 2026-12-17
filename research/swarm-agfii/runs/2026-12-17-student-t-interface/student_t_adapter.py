"""AGFII research-only multivariate Student-t likelihood and stateful GRU chunk adapter.
No broker, order, or execution interfaces. PyTorch CPU compatible.
"""
from __future__ import annotations
import torch
from torch import nn
import torch.nn.functional as F


class MultivariateStudentT:
    """Student-t with location mu and lower-triangular scale factor L.

    scale_matrix = L @ L.T; covariance exists only when df > 2 and equals
    df/(df-2) * scale_matrix. The likelihood never calls scale_matrix covariance.
    """
    def __init__(self, loc: torch.Tensor, scale_tril: torch.Tensor,
                 df: torch.Tensor | float):
        if loc.ndim < 1 or scale_tril.shape != loc.shape + (loc.shape[-1],):
            raise ValueError("loc [...,d] and scale_tril [...,d,d] required")
        if not torch.isfinite(loc).all() or not torch.isfinite(scale_tril).all():
            raise ValueError("nonfinite distribution parameters")
        d = loc.shape[-1]
        if not torch.allclose(scale_tril, torch.tril(scale_tril)):
            raise ValueError("scale_tril must be lower triangular")
        diag = torch.diagonal(scale_tril, dim1=-2, dim2=-1)
        if not (diag > 0).all():
            raise ValueError("scale_tril diagonal must be positive")
        self.loc, self.scale_tril = loc, scale_tril
        self.df = torch.as_tensor(df, dtype=loc.dtype, device=loc.device)
        if not torch.isfinite(self.df).all() or not (self.df > 0).all():
            raise ValueError("df must be finite and positive")
        self.d = d

    def log_prob(self, value: torch.Tensor) -> torch.Tensor:
        if value.shape != self.loc.shape:
            raise ValueError("value shape must equal loc shape")
        delta = (value - self.loc).unsqueeze(-1)
        solved = torch.linalg.solve_triangular(self.scale_tril, delta, upper=False)
        q = solved.squeeze(-1).square().sum(-1)
        logdet_scale = 2 * torch.log(torch.diagonal(
            self.scale_tril, dim1=-2, dim2=-1)).sum(-1)
        nu = self.df
        return (torch.lgamma((nu + self.d) / 2) - torch.lgamma(nu / 2)
                - 0.5 * (self.d * torch.log(nu * torch.pi) + logdet_scale)
                - 0.5 * (nu + self.d) * torch.log1p(q / nu))

    def covariance(self) -> torch.Tensor:
        if not (self.df > 2).all():
            raise ValueError("finite covariance requires df > 2")
        scale = self.scale_tril @ self.scale_tril.transpose(-1, -2)
        return scale * (self.df / (self.df - 2))[..., None, None]


class StatefulGRUChunkAdapter:
    """Run the pinned GRU Backbone in chronological chunks without resetting h.

    position_offset must increase by each chunk length. Detach hidden state
    between optimizer steps to implement truncated BPTT. This adapter deliberately
    refuses Transformer models and never mutates the pinned reference.
    """
    def __init__(self, backbone: nn.Module):
        if getattr(backbone, "family", None) != "gru":
            raise ValueError("stateful adapter supports GRU family only")
        self.model = backbone

    def __call__(self, x: torch.Tensor, available: torch.Tensor,
                 hidden: torch.Tensor | None = None, position_offset: int = 0):
        m = self.model
        if x.ndim != 4 or x.shape[2:] != (m.assets, m.features):
            raise ValueError("expected [batch,time,asset,feature]")
        if available.shape != x.shape or available.dtype != torch.bool:
            raise ValueError("invalid availability mask")
        t = x.shape[1]
        if t < 1 or position_offset < 0 or position_offset + t > m.pos.shape[0]:
            raise ValueError("chunk position outside positional embedding")
        if not available.flatten(1).any(1).all():
            raise ValueError("each sample requires at least one observed input")
        if not torch.isfinite(x[available]).all():
            raise ValueError("nonfinite observed input")
        clean = torch.where(available, x, torch.zeros_like(x))
        z = m.embed(torch.cat((clean.flatten(2),
                               available.flatten(2).to(x.dtype)), -1))
        z = z + m.pos[position_offset:position_offset+t]
        z, hidden_out = m.core(z, hidden)
        out = m.head(m.norm(z))
        tri = m.ii.numel()
        mean, raw = out.split((m.dim, tri), -1)
        L = raw.new_zeros(*raw.shape[:-1], m.dim, m.dim)
        L[..., m.ii, m.jj] = torch.where(
            m.ii == m.jj, F.softplus(raw) + 0.05, raw)
        if not torch.isfinite(mean).all() or not torch.isfinite(L).all():
            raise ValueError("nonfinite output")
        return mean, L, hidden_out
