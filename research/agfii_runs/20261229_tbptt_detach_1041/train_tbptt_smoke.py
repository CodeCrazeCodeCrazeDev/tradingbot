"""AGFII research-only truncated-BPTT engineering smoke.

One-thread CPU; synthetic stream only. Hidden state is carried numerically and
detached at every chronological chunk boundary. No production imports.
"""
import hashlib, json, os, resource, tempfile, time
import torch
from torch import nn

class RecurrentForecaster(nn.Module):
    def __init__(self, features=8, hidden=16):
        super().__init__()
        self.gru = nn.GRU(features, hidden, batch_first=True)
        self.head = nn.Linear(hidden, 2)  # location, log-scale

    def forward(self, x, hidden=None):
        z, hidden = self.gru(x, hidden)
        return self.head(z), hidden

def train_seed(seed=20261229, chunk=32, epochs=2, checkpoint_dir=None):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    model = RecurrentForecaster()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    T = 512
    x = torch.randn(1, T, 8)
    y = torch.zeros(1, T, 1)
    noise = torch.randn(1, T, 1)
    for t in range(1, T):
        sigma = 0.02 if t < 320 else 0.05
        y[:, t] = 0.65 * y[:, t-1] + sigma * noise[:, t]

    timings, losses = [], []
    start = time.perf_counter()
    for epoch in range(epochs):
        hidden = None
        for offset in range(0, T, chunk):
            tick = time.perf_counter()
            xb, target = x[:, offset:offset+chunk], y[:, offset:offset+chunk]
            output, hidden = model(xb, hidden)
            mu = output[..., :1]
            log_scale = output[..., 1:2].clamp(-8, 2)
            loss = (0.5 * ((target-mu) / log_scale.exp()).square() + log_scale).mean()
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            hidden = hidden.detach()
            losses.append(float(loss.detach()))
            timings.append(time.perf_counter() - tick)

        if checkpoint_dir:
            os.makedirs(checkpoint_dir, exist_ok=True)
            final = os.path.join(checkpoint_dir, f"seed_{seed}_epoch_{epoch+1}.pt")
            tmp = final + ".tmp"
            torch.save({"seed": seed, "epoch": epoch+1,
                        "model": model.state_dict(),
                        "optimizer": optimizer.state_dict()}, tmp)
            os.replace(tmp, final)

    model.eval()
    with torch.no_grad():
        full, _ = model(x)
        hidden, pieces = None, []
        for offset in range(0, T, chunk):
            out, hidden = model(x[:, offset:offset+chunk], hidden)
            pieces.append(out)
        chunked = torch.cat(pieces, dim=1)
        max_error = float((full-chunked).abs().max())

    elapsed = time.perf_counter() - start
    return {
        "seed": seed, "parameters": sum(p.numel() for p in model.parameters()),
        "chunk_length": chunk, "epochs": epochs,
        "optimizer_steps": epochs * (T // chunk),
        "first_loss": losses[0], "last_loss": losses[-1],
        "all_losses_finite": all(torch.isfinite(torch.tensor(v)) for v in losses),
        "full_vs_chunked_inference_max_abs_error": max_error,
        "mean_chunk_step_seconds": sum(timings)/len(timings),
        "elapsed_seconds": elapsed,
        "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "threads": torch.get_num_threads(), "torch": torch.__version__
    }

if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="agfii_tbptt_") as d:
        result = train_seed(checkpoint_dir=d)
        print(json.dumps(result, indent=2))
