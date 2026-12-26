"""Hourly PM2.5 from the UK automatic network (Open Government Licence v3)."""
import concurrent.futures as cf, io, tempfile, time, urllib.request, os
from pathlib import Path
import pandas as pd, pyreadr

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "uk"
BASE = "https://uk-air.defra.gov.uk/openair/R_data/"


def frame(name):
    for k in range(4):
        try:
            blob = urllib.request.urlopen(urllib.request.Request(BASE + name, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (k + 1))
        except Exception:
            time.sleep(3 * (k + 1))
    else:
        raise RuntimeError(name)
    fd, tmp = tempfile.mkstemp(suffix=".RData"); os.write(fd, blob); os.close(fd)
    try: return next(iter(pyreadr.read_r(tmp).values()))
    finally: os.unlink(tmp)


def one(job):
    code, year = job
    out = RAW / f"{code}_{year}.csv"
    if out.exists(): return "have"
    try: d = frame(f"{code}_{year}.RData")
    except Exception as e: return f"FAILED {code} {year} {e}"
    if d is None or "PM2.5" not in d: return "none"
    t = pd.to_datetime(d["date"]); d = pd.DataFrame({"date": t.dt.floor("D"), "x": d["PM2.5"]}).dropna()
    g = d.groupby("date").x.agg(["mean", "size"]); g = g[g["size"] >= 18]
    g["mean"].round(4).to_csv(out); return "got"


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    m = frame("AURN_metadata.RData"); m = m[m.parameter == "PM2.5"]
    now = pd.Timestamp("2025-12-31")
    jobs = []
    for _, r in m.drop_duplicates("site_id").iterrows():
        a = max(pd.Timestamp(r.start_date).year, 2009); e = pd.to_datetime(r.end_date, errors="coerce"); b = min((now if pd.isna(e) else e).year, 2025)
        jobs += [(r.site_id, y) for y in range(a, b + 1)]
    with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(one, jobs))
    print(len(jobs), pd.Series([r.split()[0] for r in res]).value_counts().to_dict(), [r for r in res if r.startswith("FAILED")][:5])
