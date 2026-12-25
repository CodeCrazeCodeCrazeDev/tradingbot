"""Reproducible CPU-only TBPTT engineering smoke; synthetic tensors only."""
import json, time, resource
import torch

def run():
    torch.set_num_threads(1)
    torch.manual_seed(20261225)
    T, B, F, H, C = 96, 4, 5, 12, 16
    x = torch.randn(T, B, F)
    model, head = torch.nn.GRU(F, H), torch.nn.Linear(H, 1)
    opt = torch.optim.Adam(list(model.parameters()) + list(head.parameters()), lr=1e-3)
    losses, steps, max_grad = [], 0, 0.0
    start_time = time.perf_counter()
    for epoch in range(2):
        hidden = None
        for start in range(0, T, C):
            xb = x[start:start+C]
            opt.zero_grad(set_to_none=True)
            out, hidden = model(xb, hidden)
            pred = head(out)
            target = torch.roll(xb[:, :, :1], -1, 0)
            loss = (pred[:-1] - target[:-1]).square().mean()
            loss.backward()
            norm = torch.nn.utils.clip_grad_norm_(list(model.parameters()) + list(head.parameters()), 1.0)
            max_grad = max(max_grad, float(norm))
            opt.step()
            losses.append(float(loss.detach()))
            steps += 1
            hidden = hidden.detach()
            assert hidden.grad_fn is None
            assert all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters())
            torch.save({"epoch": epoch, "chunk_start": start, "model": model.state_dict(),
                        "head": head.state_dict(), "optimizer": opt.state_dict(),
                        "hidden": hidden.detach()}, f"seed20261225-e{epoch}-c{start}.pt")
    elapsed = time.perf_counter() - start_time
    with torch.no_grad():
        full, _ = model(x)
        h, chunks = None, []
        for start in range(0, T, C):
            y, h = model(x[start:start+C], h)
            chunks.append(y)
        diff = float((full - torch.cat(chunks, 0)).abs().max())
    return {"torch": torch.__version__, "threads": torch.get_num_threads(),
            "shape": [T, B, F], "hidden": H, "chunk": C, "epochs": 2,
            "optimizer_steps": steps, "loss_first_last": [losses[0], losses[-1]],
            "max_grad_norm": max_grad, "hidden_detached_each_boundary": True,
            "full_vs_chunked_forward_max_abs_error": diff, "elapsed_seconds": elapsed,
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "checkpoint_count": steps, "data": "generated synthetic tensor only"}

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
