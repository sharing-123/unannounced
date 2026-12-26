"""Rehearse the second test inside the calibration years. Reads no test year."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import evaluate as ev, second as s


def one(key):
    c, p = key
    x, site, year = ev.load(s.names(c, p, "early")); z, _ = ev.relative(x)
    cut = min(year) + 3; a, b = z[year < cut], z[year >= cut]
    P, Q = ev.plans(6, seed=77), ev.plans(6)
    out = []
    for label, w in (("pooled", np.ones(len(a))), ("standardised", 1 / np.nanstd(a, 1))):
        g = ev.autocov(a * w[:, None]); base = u_cost(P["calendar"], g)
        o = {k: ev.observed(b, v).mean() for k, v in Q.items()}
        gap = {k: 100 * (np.sqrt(u_cost(v, g) / base) / np.sqrt(o[k] / o["calendar"]) - 1) for k, v in P.items() if k != "calendar"}
        k = max(gap, key=lambda q: abs(gap[q])); out.append((label, k, round(gap[k], 1), round(gap["ledger 0.5"], 1)))
    e = np.sort(ev.observed(b, Q["ledger 0.5"]))[::-1]
    return c, p, len(a), len(b), out, "top 1% share of squared error", round(e[: max(1, len(e) // 100)].sum() / e.sum(), 2)


u_cost = ev.u.autocovariance_cost
if __name__ == "__main__":
    with ProcessPoolExecutor(5) as ex:
        for r in ex.map(one, s.SETS): print(*r)
