"""Error of each schedule on complete site-years, predicted and observed."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import unannounced as u

DAILY, RES = ROOT / "data" / "daily", ROOT / "results"
DAYS, DRAWS, MIN_MEAN = 365, 600, 2.0


def plans(every, draws=DRAWS, seed=20261227):
    r = 1 / every
    out = {"calendar": u.calendar(DAYS, every, draws, seed), "stratified": u.stratified(DAYS, every, draws, seed + 1), "coin": u.coin(DAYS, r, draws, seed + 2)}
    for k, f in enumerate((0.25, 0.5, 0.75)):
        out[f"ledger {f}"] = u.ledger(DAYS, r, f * r, draws, seed + 10 + k)
        out[f"cap {f}"] = u.coin_with_cap(DAYS, r, f * r, draws, seed + 20 + k)
    return out


def load(names):
    parts = [np.load(DAILY / f"{n}.npz") for n in names]
    x, site, year = (np.concatenate([p[k] for p in parts]) for k in ("x", "site", "year"))
    # Some site-years are placeholders full of zeros. The rule was set on 2000 to 2012.
    keep = np.nanmean(x, 1) >= MIN_MEAN
    return x[keep].astype(float), site[keep], year[keep]


def relative(x):
    mean = np.nanmean(x, 1, keepdims=True)
    return x / mean - 1, mean[:, 0]


def autocov(z):
    """Pooled lag products of relative anomalies, each site-year weighted alike."""
    ok = np.isfinite(z)
    a, b = np.where(ok, z, 0.0), ok.astype(float)
    f = lambda q: np.fft.irfft((np.abs(np.fft.rfft(q, 1024)) ** 2).sum(0))[:DAYS]
    return f(a) / f(b)


def observed(z, schedule):
    """Mean squared relative error for each site-year, averaged over draws."""
    ok = np.isfinite(z)
    a, s = np.where(ok, z, 0.0), schedule.astype(float)
    n = ok.astype(float) @ s.T
    err = np.where(n > 0, a @ s.T / np.maximum(n, 1), np.nan)
    return np.nanmean(err**2, 1)


def boot(num, den, site, reps=1000, seed=5):
    """Site clustered interval for a ratio of root mean squares."""
    ids, inv = np.unique(site, return_inverse=True)
    N, D = np.bincount(inv, num), np.bincount(inv, den)
    pick = np.random.default_rng(seed).integers(0, len(ids), (reps, len(ids)))
    return np.percentile(np.sqrt(N[pick].sum(1) / D[pick].sum(1)), [2.5, 97.5])


def run(label, names, gamma, every):
    x, site, year = load(names)
    z, mean = relative(x)
    g = autocov(z) if gamma is None else gamma * np.nanvar(z, 1).mean()
    obs = {k: observed(z, s) for k, s in plans(every).items()}
    # Predictions use fresh schedules, never the ones that were scored.
    pred = {k: u.autocovariance_cost(s, g) for k, s in plans(every, seed=77).items()}
    rows = {}
    for k in obs:
        o, p = np.sqrt(obs[k].mean()), np.sqrt(pred[k])
        ci = boot(obs[k], obs["calendar"], site)
        rows[k] = dict(rmse_pct=100 * o, pred_pct=100 * p, err_pct=100 * (p / o - 1), ratio=o / np.sqrt(obs["calendar"].mean()), lo=ci[0], hi=ci[1], pred_ratio=float(np.sqrt(pred[k] / pred["calendar"])), rmse_ug=float(np.sqrt((obs[k] * mean**2).mean())))
    return dict(label=label, every=every, site_years=len(x), sites=len(set(site)), days=int(np.isfinite(x).sum()), mean_ug=float(mean.mean()), rows=rows)


def show(r):
    print(f"\n{r['label']} 1 in {r['every']}  {r['site_years']} site-years {r['sites']} sites {r['days']} days")
    for k, v in r["rows"].items():
        print(f"  {k:12s} rmse {v['rmse_pct']:6.2f}% pred {v['pred_pct']:6.2f}% ({v['err_pct']:+.1f}%) ratio {v['ratio']:.3f} [{v['lo']:.3f},{v['hi']:.3f}] pred {v['pred_ratio']:.3f}")


if __name__ == "__main__" and sys.argv[1] == "dev":
    names = [f"us_{y}" for y in range(2000, 2013)]
    z, _ = relative(load(names)[0])
    g = autocov(z); g = g / np.nanvar(z, 1).mean()
    RES.mkdir(exist_ok=True)
    np.save(RES / "gamma_dev.npy", g)
    print("acf", np.round(g[[0, 1, 2, 3, 6, 7, 14, 30, 90, 180]], 3))
    out = [run("dev", names, g, e) for e in (6, 3)]
    for r in out: show(r)
    json.dump(out, open(RES / "dev.json", "w"), indent=1, default=float)
