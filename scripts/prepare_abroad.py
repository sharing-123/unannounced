"""Daily site-years for the United Kingdom and Beijing."""
import io, zipfile
from pathlib import Path
import pandas as pd, pyreadr
from prepare import RAW, pack


def uk():
    parts = []
    for f in sorted((RAW / "uk_daqi").glob("*.rds")):
        d = pyreadr.read_r(str(f))[None]
        d = d[d.pollutant.astype(str).str.lower().isin(["pm2.5", "pm25"])]
        parts.append(pd.DataFrame({"site": d.code.astype(str), "date": pd.to_datetime(d.Date.astype(str)), "x": d.concentration}))
    return pack(pd.concat(parts).dropna(), "uk")


def beijing():
    parts = []
    with zipfile.ZipFile(RAW / "beijing" / "uci501.zip") as outer:
        inner = zipfile.ZipFile(io.BytesIO(outer.read(next(n for n in outer.namelist() if n.endswith(".zip")))))
        for n in inner.namelist():
            if n.endswith(".csv"):
                parts.append(pd.read_csv(inner.open(n), usecols=["year", "month", "day", "PM2.5", "station"]))
    d = pd.concat(parts).dropna()
    d["date"] = pd.to_datetime(d[["year", "month", "day"]])
    g = d.groupby(["station", "date"])["PM2.5"].agg(["mean", "size"]).reset_index()
    g = g[g["size"] >= 18].rename(columns={"station": "site", "mean": "x"})
    return pack(g[["site", "date", "x"]], "beijing")


if __name__ == "__main__":
    print(beijing()); print(uk())
