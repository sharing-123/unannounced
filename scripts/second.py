"""Second locked test. Each network calibrates on its own early years.

Usage: second.py fetch | prepare early | calibrate | prepare late | test
"""
import json, sys, zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np, pandas as pd
import evaluate as ev
from evaluate import u, RES, DAILY
from fetch import RAW, get
from prepare import pack

US = {"pm10": (81102, ["24 HOUR", "24-HR BLK AVG"], 1), "no2": (42602, ["1 HOUR"], 1), "ozone": (44201, ["8-HR RUN AVG BEGIN HOUR"], 1000)}
UK = {"pm10": "pm10", "no2": "no2", "ozone": "o3"}
YEARS = {("us", "early"): range(2010, 2015), ("us", "late"): range(2015, 2025), ("uk", "early"): range(2012, 2017), ("uk", "late"): range(2017, 2026)}
SETS = [(c, p) for c in ("us", "uk") for p in US]
SHARES, BUDGET, LIMIT = np.round(np.arange(0.05, 1, 0.05), 2), 1.20, 1.25


def us_year(job):
    name, year = job
    code, durations, scale = US[name]
    cols = ["State Code", "County Code", "Site Num", "POC", "Sample Duration", "Date Local", "Event Type", "Observation Percent", "Arithmetic Mean"]
    with zipfile.ZipFile(RAW / "aqs" / f"daily_{code}_{year}.zip") as z:
        d = pd.read_csv(z.open(z.namelist()[0]), usecols=cols, dtype=dict.fromkeys(cols[:3], str), low_memory=False)
    d = d[d["Sample Duration"].isin(durations) & (d["Event Type"] != "Excluded") & (d["Observation Percent"] >= 75)]
    d = d.assign(site=d["State Code"] + "-" + d["County Code"] + "-" + d["Site Num"], date=pd.to_datetime(d["Date Local"]), x=d["Arithmetic Mean"] * scale)
    n = d.groupby(["site", "POC"]).date.nunique().reset_index(name="n").sort_values(["site", "n", "POC"], ascending=[True, False, True]).drop_duplicates("site")
    return pack(d.merge(n[["site", "POC"]], on=["site", "POC"])[["site", "date", "x"]], f"us_{name}_{year}")


def uk_part(job):
    import pyreadr
    name, part = job
    out = []
    for y in YEARS["uk", part]:
        d = pyreadr.read_r(str(RAW / "uk_daqi" / f"{y}.rds"))[None]
        d = d[d.pollutant.astype(str).str.lower() == UK[name]]
        out.append(pd.DataFrame({"site": d.code.astype(str), "date": pd.to_datetime(d.Date.astype(str)), "x": d.concentration}))
    return pack(pd.concat(out).dropna(), f"uk_{name}_{part}")


def names(c, p, part):
    return [f"uk_{p}_{part}"] if c == "uk" else [f"us_{p}_{y}" for y in YEARS["us", part]]


def ledgers(seed):
    return {s: u.ledger(365, 1 / 6, s / 6, ev.DRAWS, seed + k) for k, s in enumerate(SHARES)}


def calibrate(key):
    c, p = key
    x, site, _ = ev.load(names(c, p, "early")); z, _ = ev.relative(x)
    g = ev.autocov(z); g = g / np.nanvar(z, 1).mean()
    plans = ev.plans(6, seed=77); base = u.autocovariance_cost(plans["calendar"], g)
    price = {k: float(np.sqrt(u.autocovariance_cost(s, g) / base)) for k, s in plans.items()}
    line = {float(s): float(np.sqrt(u.autocovariance_cost(a, g) / base)) for s, a in ledgers(900).items()}
    floor = max((s for s, v in line.items() if v <= BUDGET), default=None)
    return dict(network=c, pollutant=p, site_years=len(x), sites=len(set(site)), acf=[float(v) for v in g[[1, 2, 7, 30]]], predicted=price, floor=floor, floor_price=line.get(floor), curve=g.tolist())


def test(lock):
    c, p = lock["network"], lock["pollutant"]
    x, site, _ = ev.load(names(c, p, "late")); z, _ = ev.relative(x)
    obs = {k: ev.observed(z, s) for k, s in ev.plans(6).items()}
    base = obs["calendar"]
    ratio = lambda o: float(np.sqrt(o.mean() / base.mean()))
    rows = {k: dict(ratio=ratio(o), predicted=lock["predicted"][k], ci=ev.boot(o, base, site).tolist()) for k, o in obs.items()}
    gaps = {k: 100 * (v["predicted"] / v["ratio"] - 1) for k, v in rows.items() if k != "calendar"}
    worst = max(gaps, key=lambda k: abs(gaps[k]))
    coin = ev.boot(obs["ledger 0.5"], obs["coin"], site)
    s = lock["floor"]; chosen = None if s is None else ratio(ev.observed(z, u.ledger(365, 1 / 6, s / 6, ev.DRAWS, 4100)))
    return dict(network=c, pollutant=p, site_years=len(x), sites=len(set(site)), days=int(np.isfinite(x).sum()), rows=rows, worst=[worst, gaps[worst]], floor=s, floor_price=chosen, ledger_over_coin=coin.tolist(),
                verdict=dict(Q1=abs(gaps[worst]) <= 10, Q2=bool(coin[1] < 1), Q3=chosen is not None and chosen <= LIMIT))


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "fetch":
        jobs = [(f"https://aqs.epa.gov/aqsweb/airdata/daily_{v[0]}_{y}.zip", RAW / "aqs" / f"daily_{v[0]}_{y}.zip") for v in US.values() for y in range(2010, 2025)]
        with ThreadPoolExecutor(6) as ex: print("\n".join(l for l in ex.map(lambda j: get(*j), jobs) if "have" not in l))
    elif step == "prepare":
        part = sys.argv[2]
        with ProcessPoolExecutor(5) as ex:
            a = ex.map(us_year, [(p, y) for p in US for y in YEARS["us", part]]); b = ex.map(uk_part, [(p, part) for p in UK])
            print("\n".join([*a, *b]))
    elif step == "calibrate":
        with ProcessPoolExecutor(5) as ex: out = list(ex.map(calibrate, SETS))
        json.dump(out, open(RES / "second_lock.json", "w"), indent=1)
        for r in out: print(r["network"], r["pollutant"], r["site_years"], "acf", np.round(r["acf"], 2), "floor", r["floor"], round(r["floor_price"] or 0, 3), {k: round(v, 3) for k, v in r["predicted"].items()})
    elif step == "test":
        with ProcessPoolExecutor(5) as ex: out = list(ex.map(test, json.load(open(RES / "second_lock.json"))))
        json.dump(out, open(RES / "second.json", "w"), indent=1)
        for r in out: print(r["network"], r["pollutant"], r["site_years"], r["sites"], r["days"], "worst", r["worst"], "coin", np.round(r["ledger_over_coin"], 3), "floor", r["floor"], round(r["floor_price"] or 0, 3), r["verdict"])
        v = [b for r in out for b in r["verdict"].values()]; print(sum(v), "of", len(v))
