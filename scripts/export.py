"""Collect every number the page and the paper use into docs/data.json."""
import json
import numpy as np
import evaluate as ev
from evaluate import u, RES, ROOT

L = lambda n: json.load(open(RES / f"{n}.json"))
dev, test, diag, pool, abroad = L("dev"), L("test"), L("diagnosis"), L("pooling"), L("pooling_abroad")
adv = {k: L(f"adversary_{k}") for k in ("calendar", "stratified", "coin", "ledger")}
six = [r for r in test["transported"] if r["every"] == 6]
short = {"United States 2013 to 2025": "United States, 2013 to 2025", "United Kingdom": "United Kingdom", "Beijing": "Beijing"}

# The year on the page is a complete one from the median site by variability.
d = np.load(ROOT / "data" / "daily" / "us_2024.npz"); x = d["x"].astype(float)
full = np.flatnonzero(np.isfinite(x).all(1) & (x.min(1) >= 0) & (np.nanmean(x, 1) >= 5))
cv = x[full].std(1) / x[full].mean(1); i = full[np.argsort(cv)[len(cv) // 2]]
# Law of the balance, shared out over 365 blocks by largest remainder.
a, p = u.ledger_balance_law(6, 1 / 12); a = a - a.min()
b = np.minimum((a * 3).astype(int), 17); w = np.bincount(b, p) * 365; c = np.floor(w).astype(int)
for k in np.argsort(c - w)[: 365 - c.sum()]: c[k] += 1

raw = {}
for line in open(ROOT / "data" / "prep.log"):
    q = line.split(); raw[int(q[0][3:])] = (int(q[q.index("sites") + 1]), int(q[-1]))
us, uk = test["verdict"]["United States 2013 to 2025"], test["verdict"]["United Kingdom"]
out = dict(
    year=dict(name=f"site {d['site'][i]} in 2024", year=2024, x=[round(float(v), 2) for v in x[i]]),
    law=dict(counts=c.tolist()), floor=dict(shares=test["floor_curve"]["shares"], mse=test["floor_curve"]["mse"]["United States 2013 to 2025"]),
    tests=[dict(label=r["label"], short=short[r["label"]], rows={k: {n: round(v[n], 4) for n in ("ratio", "lo", "hi", "pred_ratio")} for k, v in r["rows"].items()}) for r in six],
    pool=pool, abroad=abroad, adversary=adv,
    n=dict(flock_cal=f"{pool['10-19']['shared calendar']['rmse_pct']:.1f} percent", flock_led=f"{pool['10-19']['ledger 0.5']['rmse_pct']:.1f} percent", short_year="2013", short_sites=raw[2013][1], all_sites=raw[2013][0], dev_sy=dev[0]["site_years"], test_sy=sum(r["site_years"] for r in six), days_m=f"{sum(r['days'] for r in six) / 1e6:.2f} million",
           net_cal=f"{100 * adv['calendar']['seen_on_safest_fifth']:.1f} percent", net_led=f"{100 * adv['ledger']['seen_on_safest_fifth']:.1f} percent",
           price_note=f"The miss was at most {abs(us['P1_worst_gap_pct']):.1f} percent in the United States and {abs(uk['P1_worst_gap_pct']):.1f} percent in the United Kingdom. It was {abs(test['verdict']['Beijing']['P1_worst_gap_pct']):.0f} percent in Beijing, where pollution forgets faster and only three years were available. With Beijing's own curve the half floor ledger is predicted at {diag['own_curve_half']['pred_ratio']:.2f} and observed at {diag['own_curve_half']['ratio']:.2f}. A second locked test, on six sets of PM10, NO2 and ozone, held 13 of 18 verdicts. The ledger beat the coin in all six and prices were off by up to 15 percent."),
)
json.dump(out, open(ROOT / "docs" / "data.json", "w"), separators=(",", ":"))
print(out["n"], out["year"]["name"], max(out["year"]["x"]), c.tolist())
