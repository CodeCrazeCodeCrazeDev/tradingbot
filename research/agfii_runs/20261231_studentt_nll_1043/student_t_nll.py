"""Stable Student-t negative log likelihood for AGFII research heads.

Research-only numerical primitive. Inputs are unconstrained neural head outputs:
location, raw_scale and raw_df. Scale is positive and df is constrained above 2
so the predictive variance exists. This module grants no execution authority.
"""
import torch
import torch.nn.functional as F


def student_t_nll(y, location, raw_scale, raw_df, reduction="mean"):
    """Return Student-t NLL and constrained scale/df.

    All inputs must be broadcast-compatible tensors. The scale parameter is the
    Student-t scale (not standard deviation); variance = scale**2 * df/(df-2).
    """
    scale = F.softplus(raw_scale) + 1e-6
    df = 2.0 + F.softplus(raw_df)
    z = (y - location) / scale
    log_prob = (
        torch.lgamma((df + 1.0) / 2.0)
        - torch.lgamma(df / 2.0)
        - 0.5 * (torch.log(df) + torch.log(torch.as_tensor(torch.pi, dtype=y.dtype, device=y.device)))
        - torch.log(scale)
        - ((df + 1.0) / 2.0) * torch.log1p(z.square() / df)
    )
    nll = -log_prob
    if reduction == "mean":
        nll = nll.mean()
    elif reduction == "sum":
        nll = nll.sum()
    elif reduction != "none":
        raise ValueError("reduction must be mean, sum, or none")
    return nll, scale, df


def test_against_scipy():
    """Deterministic parity/gradient test; scipy is test-only."""
    import scipy.stats as stats
    torch.set_num_threads(1)
    rows = []
    for value in (0.0, 1.0, 8.0, 50.0, -50.0):
        y = torch.tensor([value], dtype=torch.float64)
        loc = torch.tensor([0.2], dtype=torch.float64, requires_grad=True)
        raw_scale = torch.tensor([-0.3], dtype=torch.float64, requires_grad=True)
        raw_df = torch.tensor([1.0], dtype=torch.float64, requires_grad=True)
        nll, scale, df = student_t_nll(y, loc, raw_scale, raw_df)
        reference = -stats.t.logpdf(
            value, df=float(df.detach()), loc=float(loc.detach()),
            scale=float(scale.detach())
        )
        nll.backward()
        error = abs(float(nll.detach()) - float(reference))
        finite = all(torch.isfinite(p.grad).all().item()
                     for p in (loc, raw_scale, raw_df))
        assert error < 1e-10, (value, error)
        assert finite and float(df.detach()) > 2.0 and float(scale.detach()) > 0
        rows.append({"y": value, "nll": float(nll.detach()),
                     "scipy_nll": float(reference), "abs_error": error,
                     "finite_gradients": finite})
    return rows


if __name__ == "__main__":
    import json
    print(json.dumps(test_against_scipy(), indent=2))
