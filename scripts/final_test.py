"""Score the locked predictions, then the decision map. Reads the test data."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import evaluate as ev
from evaluate import u, RES, DAILY

SETS = {"United States 2013 to 2025": [f"us_{y}" for y in range(2013, 2026)], "United Kingdom": ["uk"], "Beijing": ["beijing"]}
SHARES = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]


def score(job):
    label, every, transported = job
    g = np.load(RES / "gamma_dev.npy") if transported else None
    return transported, ev.run(label, SETS[label], g, every)


def curve(label):
    """Squared error of the ledger, relative units, along the floor."""
    names = SETS.get(label) or [f"us_{y}" for y in range(2000, 2013)]
    z, _ = ev.relative(ev.load(names)[0])
    out = []
    for k, s in enumerate(SHARES):
        x = u.calendar(365, 6, 600, 31) if s == 0 else u.coin(365, 1 / 6, 600, 32) if s == 1 else u.ledger(365, 1 / 6, s / 6, 600, 40 + k)
        out.append(float(ev.observed(z, x).mean()))
    return label, out


if __name__ == "__main__":
    jobs = [(l, e, t) for l in SETS for e in (6, 3) for t in (True, False)]
    with ProcessPoolExecutor(5) as ex:
        res = list(ex.map(score, jobs)); curves = dict(ex.map(curve, ["dev", *SETS]))
    fixed = [r for t, r in res if t]; own = [r for t, r in res if not t]
    for r in fixed: ev.show(r)
    verdict = {}
    for r in fixed:
        if r["every"] != 6: continue
        v, L = r["rows"], r["label"]
        gap = {k: 100 * (w["pred_ratio"] / w["ratio"] - 1) for k, w in v.items() if k != "calendar"}
        x, site, _ = ev.load(SETS[L]); z, _ = ev.relative(x); p = ev.plans(6)
        half, coin = ev.observed(z, p["ledger 0.5"]), ev.observed(z, p["coin"])
        ci = ev.boot(half, coin, site)
        verdict[L] = dict(P1_worst_gap_pct=max(gap.values(), key=abs), P1=max(map(abs, gap.values())) <= 10, P2_ratio=float(np.sqrt(half.mean() / coin.mean())), P2_ci=list(ci), P2=bool(ci[1] < 1), P3_price=v["ledger 0.5"]["ratio"], P3=v["ledger 0.5"]["ratio"] <= 1.25, P4=v["ledger 0.25"]["ratio"] <= v["stratified"]["ratio"])
    print(json.dumps(verdict, indent=1, default=float))
    json.dump(dict(transported=fixed, own_curve=own, verdict=verdict, floor_curve=dict(shares=SHARES, mse=curves)), open(RES / "test.json", "w"), indent=1, default=float)
