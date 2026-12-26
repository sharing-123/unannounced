"""Error of a state mean when every site shares one calendar. Not pre-specified."""
import json
import numpy as np
import evaluate as ev
from final_test import SETS
from evaluate import u, RES

X, S, Y = ev.load(SETS["United States 2013 to 2025"]); Z, _ = ev.relative(X)
ok = np.isfinite(Z); A = np.where(ok, Z, 0.0)
state = np.array([s[:2] for s in S]); rng = np.random.default_rng(3); DR = 300
cal = np.stack([(np.arange(365) + k) % 6 == 0 for k in range(6)]).astype(float)
def errs(rows, sched):  # sched (draws, sites, days)
    n = np.einsum("sd,ksd->ks", ok[rows].astype(float), sched, optimize=True)
    return np.einsum("sd,ksd->ks", A[rows], sched, optimize=True) / n
bins = [(1, 1), (2, 4), (5, 9), (10, 19), (20, 200)]
acc = {b: {k: [] for k in ("shared calendar", "staggered calendar", "ledger 0.25", "ledger 0.5", "coin")} for b in bins}; size = {b: [] for b in bins}
led = {f: u.ledger(365, 1 / 6, f / 6, 20000, int(100 * f)).astype(np.float32) for f in (0.25, 0.5)}
coin = u.coin(365, 1 / 6, 20000, 8).astype(np.float32)
for y in np.unique(Y):
    for st in np.unique(state):
        rows = np.flatnonzero((Y == y) & (state == st)); m = len(rows)
        if not m: continue
        b = next(b for b in bins if b[0] <= m <= b[1]); size[b].append(m)
        put = lambda k, e: acc[b][k].append(float((e.mean(1) ** 2).mean()))
        put("shared calendar", errs(rows, np.repeat(cal[:, None], m, 1)))
        put("staggered calendar", errs(rows, cal[rng.integers(0, 6, (DR, m))]))
        for f in led: put(f"ledger {f}", errs(rows, led[f][rng.integers(0, 20000, (DR, m))]))
        put("coin", errs(rows, coin[rng.integers(0, 20000, (DR, m))]))
out = {}
for b in bins:
    base = np.array(acc[b]["shared calendar"]); idx = rng.integers(0, len(base), (1000, len(base)))
    out[f"{b[0]}-{b[1]}"] = dict(state_years=len(base), median_sites=float(np.median(size[b])), **{k: dict(rmse_pct=100 * float(np.sqrt(np.mean(v))), ratio=float(np.sqrt(np.mean(v) / base.mean())), ci=[float(q) for q in np.percentile(np.sqrt(np.array(v)[idx].mean(1) / base[idx].mean(1)), [2.5, 97.5])]) for k, v in acc[b].items()})
json.dump(out, open(RES / "pooling.json", "w"), indent=1)
for k, v in out.items(): print(k, v["state_years"], v["median_sites"], *[f"{n} {w['rmse_pct']:.2f}% {w['ratio']:.2f}[{w['ci'][0]:.2f},{w['ci'][1]:.2f}]" for n, w in v.items() if isinstance(w, dict)], sep=" | ")
