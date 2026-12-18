"""AGFII Student-t adapter regression tests (CPU; research-only).

Run from repository root:
  PYTHONPATH=. pytest -q research/swarm-agfii/runs/2026-12-18-student-t-verify/test_student_t_adapter.py
"""
import sys
from pathlib import Path
import torch
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "research/nad_delivery"))
sys.path.insert(0, str(ROOT / "research/swarm-agfii/runs/2026-12-17-student-t-interface"))
from agfii_backbone import Backbone
from student_t_adapter import MultivariateStudentT, StatefulGRUChunkAdapter


def test_student_t_matches_independent_cholesky_formula_and_gradients():
    torch.set_num_threads(1)
    torch.manual_seed(1801)
    b, d = 5, 3
    loc = torch.randn(b, d, dtype=torch.float64, requires_grad=True)
    raw = torch.randn(b, d, d, dtype=torch.float64)
    L = torch.tril(raw).detach()
    L = L - torch.diag_embed(torch.diagonal(L, dim1=-2, dim2=-1))
    L = L + torch.diag_embed(torch.rand(b, d, dtype=torch.float64) + 0.5)
    L.requires_grad_()
    nu = torch.tensor(5.5, dtype=torch.float64, requires_grad=True)
    y = torch.randn(b, d, dtype=torch.float64)
    got = MultivariateStudentT(loc, L, nu).log_prob(y)
    expected = []
    for k in range(b):
        z = torch.linalg.solve(L[k], y[k] - loc[k])
        q = z.square().sum()
        logdet = 2 * torch.log(torch.diagonal(L[k])).sum()
        expected.append(torch.lgamma((nu+d)/2)-torch.lgamma(nu/2)
            - 0.5*(d*torch.log(nu*torch.pi)+logdet)
            - 0.5*(nu+d)*torch.log1p(q/nu))
    assert torch.allclose(got, torch.stack(expected), atol=1e-10, rtol=1e-10)
    (-got.mean()).backward()
    assert all(p.grad is not None and torch.isfinite(p.grad).all()
               for p in (loc, L, nu))


def test_covariance_scale_semantics_and_df_boundary():
    torch.set_num_threads(1)
    L = torch.tensor([[2.0, 0.0], [0.5, 1.0]], dtype=torch.float64)
    loc = torch.zeros(2, dtype=torch.float64)
    dist = MultivariateStudentT(loc, L, 5.0)
    assert torch.allclose(dist.covariance(), (L @ L.T) * (5.0 / 3.0))
    try:
        MultivariateStudentT(loc, L, 2.0).covariance()
    except ValueError:
        pass
    else:
        raise AssertionError("covariance must be undefined for df <= 2")


def test_stateful_gru_chunks_equal_full_sequence_in_eval_mode():
    torch.set_num_threads(1)
    torch.manual_seed(1802)
    model = Backbone("gru").eval()
    x = torch.randn(2, 24, model.assets, model.features)
    mask = torch.rand_like(x) > 0.15
    with torch.no_grad():
        full_mean, full_scale = model(x, mask)
        adapter = StatefulGRUChunkAdapter(model)
        hidden, means, scales = None, [], []
        for start, end in ((0, 5), (5, 11), (11, 17), (17, 24)):
            mu, scale, hidden = adapter(x[:, start:end], mask[:, start:end], hidden, start)
            means.append(mu); scales.append(scale)
        assert torch.allclose(torch.cat(means, 1), full_mean, atol=1e-6, rtol=1e-5)
        assert torch.allclose(torch.cat(scales, 1), full_scale, atol=1e-6, rtol=1e-5)


def test_empty_observation_chunk_rejected():
    torch.set_num_threads(1)
    model = Backbone("gru").eval()
    adapter = StatefulGRUChunkAdapter(model)
    x = torch.zeros(1, 4, model.assets, model.features)
    mask = torch.zeros_like(x, dtype=torch.bool)
    try:
        adapter(x, mask, None, 0)
    except ValueError:
        pass
    else:
        raise AssertionError("empty evidence must be rejected")
