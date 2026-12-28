import json, time, resource
import numpy as np
from scipy.special import gammaln
from scipy.stats import t as student_t

DF = 5.0
SEEDS = (11, 23, 47, 89, 101)
N_SOURCE, N_TEST, SHIFT_AT = 1200, 900, 150
ALPHAS = (0.02, 0.05, 0.10)

def student_nll(y, mu, scale):
    z = (y - mu) / scale
    return -(gammaln((DF + 1) / 2) - gammaln(DF / 2)
             - 0.5 * np.log(DF * np.pi) - np.log(scale)
             - ((DF + 1) / 2) * np.log1p(z * z / DF))

def one_seed(seed, alpha):
    rng = np.random.default_rng(seed)
    source = rng.standard_t(DF, N_SOURCE) * 0.01
    target = np.r_[rng.standard_t(DF, SHIFT_AT) * 0.01,
                   0.004 + rng.standard_t(DF, N_TEST - SHIFT_AT) * 0.025]
    mu0 = float(source.mean())
    scale0 = float(np.sqrt(np.mean((source - mu0) ** 2)))
    static = student_nll(target, mu0, scale0)
    mu, var = mu0, scale0 * scale0
    adaptive = []
    inside = []
    q = float(student_t.ppf(0.95, DF))
    for y in target:
        scale = max(float(np.sqrt(var)), 1e-8)
        adaptive.append(float(student_nll(y, mu, scale)))
        inside.append(abs(y - mu) <= q * scale)
        error = y - mu
        # Score first; update only after the current outcome is observed.
        mu = (1 - alpha) * mu + alpha * y
        var = (1 - alpha) * var + alpha * error * error
    return {
      "seed": seed, "alpha": alpha,
      "static_nll_all": float(static.mean()),
      "adaptive_nll_all": float(np.mean(adaptive)),
      "static_nll_pre_shift": float(static[:SHIFT_AT].mean()),
      "adaptive_nll_pre_shift": float(np.mean(adaptive[:SHIFT_AT])),
      "static_nll_post_shift": float(static[SHIFT_AT:].mean()),
      "adaptive_nll_post_shift": float(np.mean(adaptive[SHIFT_AT:])),
      "static_90_coverage_post_shift": float(np.mean(np.abs(target[SHIFT_AT:] - mu0) <= q * scale0)),
      "adaptive_90_coverage_post_shift": float(np.mean(inside[SHIFT_AT:]))
    }

def main():
    start = time.perf_counter()
    results = [one_seed(s, a) for a in ALPHAS for s in SEEDS]
    summaries = {}
    for a in ALPHAS:
        subset = [r for r in results if r["alpha"] == a]
        delta = np.array([r["adaptive_nll_all"] - r["static_nll_all"] for r in subset])
        m, se = float(delta.mean()), float(delta.std(ddof=1) / np.sqrt(len(delta)))
        summaries[str(a)] = {
          "mean_paired_delta_nll": m,
          "paired_seed_ci95_t4": [m - 2.7764451051977987 * se, m + 2.7764451051977987 * se],
          "mean_static_post_shift_nll": float(np.mean([r["static_nll_post_shift"] for r in subset])),
          "mean_adaptive_post_shift_nll": float(np.mean([r["adaptive_nll_post_shift"] for r in subset])),
          "mean_static_post_shift_90_coverage": float(np.mean([r["static_90_coverage_post_shift"] for r in subset])),
          "mean_adaptive_post_shift_90_coverage": float(np.mean([r["adaptive_90_coverage_post_shift"] for r in subset]))
        }
    # Future-suffix perturbation must not alter any earlier online score.
    rng = np.random.default_rng(SEEDS[0])
    source = rng.standard_t(DF, N_SOURCE) * .01
    target = np.r_[rng.standard_t(DF, SHIFT_AT)*.01, .004+rng.standard_t(DF,N_TEST-SHIFT_AT)*.025]
    mu0 = float(source.mean()); scale0 = float(np.sqrt(np.mean((source-mu0)**2)))
    def prefix_scores(values, k):
        mu, var, out = mu0, scale0**2, []
        for y in values[:k]:
            scale=max(float(np.sqrt(var)),1e-8)
            out.append(float(student_nll(y,mu,scale)))
            e=y-mu; mu=(1-ALPHAS[0])*mu+ALPHAS[0]*y; var=(1-ALPHAS[0])*var+ALPHAS[0]*e*e
        return np.asarray(out)
    altered=target.copy(); altered[SHIFT_AT:]+=10.0
    return {"scope":"synthetic scalar predict-then-update calibration diagnostic; not financial qualification",
      "seeds":list(SEEDS),"alphas":list(ALPHAS),"source_n":N_SOURCE,"test_n":N_TEST,
      "shift_at":SHIFT_AT,"df":DF,"results":results,"summaries":summaries,
      "future_suffix_prefix_invariance":bool(np.array_equal(prefix_scores(target,SHIFT_AT),prefix_scores(altered,SHIFT_AT))),
      "elapsed_seconds":time.perf_counter()-start,
      "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}

if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
