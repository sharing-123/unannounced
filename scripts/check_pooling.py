"""The pooling result again in plain loops, and a check that sites on the one in
six calendar really do sample on the same days."""
import json, random, zipfile
import numpy as np, pandas as pd
import evaluate as ev
from evaluate import RES, ROOT


def ledger_days(days, floor, rnd):
    owed, out = rnd.randrange(6), set()          # whole sixths of a sample
    for t in range(-300, days):
        if rnd.random() < floor or owed <= 0:
            owed += 6
            if t >= 0: out.add(t)
        owed -= 1
    return out


def mean_on(row, days):
    v = [row[d] for d in days if row[d] == row[d]]
    return sum(v) / len(v)


rnd = random.Random(99)
sq = {"shared": [], "ledger": []}
for year in (2015, 2019, 2023, 2025):
    d = np.load(ROOT / "data" / "daily" / f"us_{year}.npz"); st = np.array([s[:2] for s in d["site"]])
    for s in np.unique(st):
        rows = [r for r in d["x"][st == s].astype(float) if np.nanmean(r) >= 2]
        if not 10 <= len(rows) <= 19: continue
        rows = [r / np.nanmean(r) - 1 for r in rows]
        sq["shared"].append(np.mean([np.mean([mean_on(r, range(k, 365, 6)) for r in rows]) ** 2 for k in range(6)]))
        sq["ledger"].append(np.mean([np.mean([mean_on(r, ledger_days(365, 1 / 12, rnd)) for r in rows]) ** 2 for _ in range(60)]))
res = {k: 100 * float(np.sqrt(np.mean(v))) for k, v in sq.items()}
print("state-years", len(sq["shared"]), res, "ratio", res["ledger"] / res["shared"])

share = {}
for year in (2005, 2013, 2019, 2024):
    with zipfile.ZipFile(ROOT / "data" / "raw" / "aqs" / f"daily_88101_{year}.zip") as z:
        d = pd.read_csv(z.open(z.namelist()[0]), usecols=["State Code", "County Code", "Site Num", "POC", "Sample Duration", "Date Local"], dtype=str)
    d = d[d["Sample Duration"] == "24 HOUR"].drop_duplicates(["State Code", "County Code", "Site Num", "POC", "Date Local"])
    n = d.groupby(["State Code", "County Code", "Site Num", "POC"])["Date Local"].transform("size")
    d = d[(n >= 45) & (n <= 66)]
    phase = (pd.to_datetime(d["Date Local"]) - pd.Timestamp("2000-01-01")).dt.days % 6
    share[year] = dict(monitors=int(d.groupby(["State Code", "County Code", "Site Num", "POC"]).ngroups), on_common_day=float(phase.value_counts(normalize=True).iloc[0]))
print(share)
json.dump(dict(recheck=res, state_years=len(sq["shared"]), common_day=share), open(RES / "pooling_check.json", "w"), indent=1)
