"""After the second test. Was the formula wrong, or had the curve moved?"""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import evaluate as ev, second as s


def one(r):
    x, _, _ = ev.load(s.names(r["network"], r["pollutant"], "late")); z, _ = ev.relative(x)
    g = ev.autocov(z); P = ev.plans(6, seed=77); base = ev.u.autocovariance_cost(P["calendar"], g)
    gap = {k: 100 * (float(np.sqrt(ev.u.autocovariance_cost(v, g) / base)) / r["rows"][k]["ratio"] - 1) for k, v in P.items() if k != "calendar"}
    k = max(gap, key=lambda q: abs(gap[q]))
    return dict(network=r["network"], pollutant=r["pollutant"], borrowed=r["worst"], own=[k, gap[k]])


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as ex: out = list(ex.map(one, json.load(open(ev.RES / "second.json"))))
    json.dump(out, open(ev.RES / "second_diagnosis.json", "w"), indent=1)
    for r in out: print(r)
