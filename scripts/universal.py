"""Worst case of the ledger over every decaying correlation, and what a wrong price does to the advice."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from evaluate import u, RES
from unannounced import bound as b

SHARES, EVERY = (0.25, 0.5, 0.75), (3, 6, 12)
PHI = np.round(np.concatenate([np.arange(0.1, 0.8, 0.1), np.arange(0.8, 0.99, 0.01), [0.99, 0.993, 0.996, 0.998]]), 3)


def gap(job):
    q, s, p = job
    return 100 * (np.sqrt(b.ledger_rate(q, s / q, p) / b.least_rate(q, s / q, p)) - 1)


if __name__ == "__main__":
    jobs = [(q, s, float(p)) for q in EVERY for s in SHARES for p in PHI]
    with ProcessPoolExecutor(6) as ex: g = np.array(list(ex.map(gap, jobs, chunksize=6))).reshape(len(EVERY), len(SHARES), len(PHI))
    worst = {f"{q} {s}": [float(g[i, j].max()), float(PHI[g[i, j].argmax()])] for i, q in enumerate(EVERY) for j, s in enumerate(SHARES)}
    print("percent above the bound, at persistence", {k: [round(x, 3) for x in v] for k, v in worst.items()}, "lowest", round(float(g.min()), 4))
    f = json.load(open(RES / "test.json"))["floor_curve"]; m = f["mse"]["United States 2013 to 2025"]; k = f["shares"].index(0.5)
    price, tip = np.sqrt(m[k] / m[0]), {}
    for wrong in (-0.15, -0.075, 0, 0.075, 0.15):
        extra = m[0] * max((price * (1 + wrong)) ** 2 - 1, 0)
        full, leak = u.leak_bias(0.016, 1 / 6, 0), u.leak_bias(0.016, 1 / 6, 1 / 12)
        tip[wrong] = [float(price * (1 + wrong)), extra / full**2, extra / (full**2 - leak**2)]
    p = json.load(open(RES / "pooling.json"))["10-19"]
    a, z = p["shared calendar"]["rmse_pct"], p["ledger 0.5"]["rmse_pct"]
    for w, v in tip.items(): print(f"price off by {100*w:+.1f}%", np.round(v, 2))
    print("shared calendar", round(a, 2), "ledger", round(z, 2), "advice flips only if the ledger error is worse by", round(a / z, 2), "times")
    json.dump(dict(worst=worst, price_error={str(w): v for w, v in tip.items()}, pooled_margin=a / z), open(RES / "universal.json", "w"), indent=1)
