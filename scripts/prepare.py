"""Turn raw downloads into complete site-years of daily PM2.5 in ug/m3."""
import sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "daily"
MIN_DAYS = 347  # 95 percent of a year


def pack(df, name):
    """df has site, date, x. Keeps the 365 day grid and writes float32."""
    df = df.assign(year=df.date.dt.year, doy=df.date.dt.dayofyear)
    df = df[df.doy <= 365]
    wide = df.pivot_table(index=["site", "year"], columns="doy", values="x", aggfunc="mean").reindex(columns=range(1, 366))
    wide = wide[wide.notna().sum(axis=1) >= MIN_DAYS]
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f"{name}.npz", x=wide.to_numpy("float32"), site=np.array(wide.index.get_level_values(0), str), year=wide.index.get_level_values(1).to_numpy())
    return f"{name} rows {len(df)} site-years {len(wide)}"


def us(year):
    cols = ["State Code", "County Code", "Site Num", "POC", "Sample Duration", "Date Local", "Event Type", "Observation Percent", "Arithmetic Mean"]
    with zipfile.ZipFile(RAW / "aqs" / f"daily_88101_{year}.zip") as z:
        df = pd.read_csv(z.open(z.namelist()[0]), usecols=cols, dtype={"State Code": str, "County Code": str, "Site Num": str}, low_memory=False)
    df = df[df["Sample Duration"].isin(["24 HOUR", "24-HR BLK AVG"]) & (df["Event Type"] != "Excluded")]
    df = df[df["Observation Percent"] >= 75]
    rows = len(df)
    df["site"] = df["State Code"] + "-" + df["County Code"] + "-" + df["Site Num"]
    df["date"] = pd.to_datetime(df["Date Local"])
    # One monitor per site: the one with most days that year.
    n = df.groupby(["site", "POC"]).date.nunique().reset_index(name="n").sort_values(["site", "n", "POC"], ascending=[True, False, True]).drop_duplicates("site")
    df = df.merge(n[["site", "POC"]], on=["site", "POC"])
    days = df.groupby("site").date.nunique()
    msg = pack(df.rename(columns={"Arithmetic Mean": "x"})[["site", "date", "x"]], f"us_{year}")
    return f"{msg} raw {rows} sites {len(days)} sites-under-130-days {(days < 130).sum()}"


if __name__ == "__main__":
    years = [int(a) for a in sys.argv[1:]]
    with ProcessPoolExecutor(6) as ex:
        for line in ex.map(us, years):
            print(line, flush=True)
