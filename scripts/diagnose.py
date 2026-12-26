"""Why Beijing missed. Run after the locked test and labelled as such."""
import json, sys
import numpy as np
import evaluate as ev
from final_test import SETS, SHARES
from evaluate import u, RES

out = {}
t = json.load(open(RES / "test.json"))
own = next(r for r in t["own_curve"] if r["label"] == "Beijing" and r["every"] == 6)
out["own_curve_half"] = {k: own["rows"]["ledger 0.5"][k] for k in ("ratio", "pred_ratio")}
x, site, year = ev.load(SETS["Beijing"]); z, _ = ev.relative(x)
c = np.ma.corrcoef(np.ma.masked_invalid(z.reshape(len(z), -1)[year == 2015])); off = np.asarray(c)[np.triu_indices(len(c), 1)]
out["median_correlation_between_stations"] = float(np.median(off))
g = ev.autocov(z); out["acf_beijing"] = [float(g[k] / g[0]) for k in (1, 2, 3, 6, 7, 12)]
gd = np.load(RES / "gamma_dev.npy"); out["acf_dev"] = [float(gd[k] / gd[0]) for k in (1, 2, 3, 6, 7, 12)]
p = ev.plans(6); per = {}
for y in sorted(set(year)):
    k = year == y
    per[int(y)] = float(np.sqrt(ev.observed(z[k], p["ledger 0.5"]).mean() / ev.observed(z[k], p["calendar"]).mean()))
out["price_by_year"] = per
# What three years at a single place look like when the theory holds on average.
X, S, Y = ev.load(SETS["United States 2013 to 2025"]); Z, _ = ev.relative(X)
a, b = ev.observed(Z, p["ledger 0.5"]), ev.observed(Z, p["calendar"])
rng = np.random.default_rng(1); r = []
ids = [np.flatnonzero(S == s) for s in np.unique(S)]; ids = [i for i in ids if len(i) >= 3]
for _ in range(20000):
    i = rng.choice(ids[rng.integers(len(ids))], 3, replace=False); r.append(np.sqrt(a[i].mean() / b[i].mean()))
r = np.array(r); out["us_three_year_price"] = dict(places=len(ids), p5=float(np.percentile(r, 5)), median=float(np.median(r)), p95=float(np.percentile(r, 95)), share_at_or_above_beijing=float((r >= own["rows"]["ledger 0.5"]["ratio"]).mean()))
# Tipping points, half floor, for the reaction Zou (2021) reports.
f = t["floor_curve"]["mse"]; tip = {}
for name, mse in f.items():
    d = mse[SHARES.index(0.5)] - mse[0]; row = {}
    for cut in (0.008, 0.016, 0.032):
        b0, b1 = u.leak_bias(cut, 1 / 6, 0), u.leak_bias(cut, 1 / 6, 1 / 12)
        row[cut] = dict(sealed=d / b0**2, leaked=d / (b0**2 - b1**2))
    tip[name] = row
out["tipping_site_years"] = tip
out["floor_price"] = {n: [float(np.sqrt(v / m[0])) for v in m] for n, m in f.items()}
json.dump(out, open(RES / "diagnosis.json", "w"), indent=1); print(json.dumps(out, indent=None))
