"""Daily mean PM2.5 from the UK automatic network (Open Government Licence v3)."""
import concurrent.futures as cf, time, urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "uk_daqi"
URL = "https://uk-air.defra.gov.uk/openair/R_data/annual_DAQI_AURN_{}.rds"


def one(year):
    import pyreadr
    out = RAW / f"{year}.rds"
    for k in range(6):
        try:
            if not out.exists():
                req = urllib.request.Request(URL.format(year), headers={"User-Agent": "Mozilla/5.0"})
                out.write_bytes(urllib.request.urlopen(req, timeout=90).read())
            return f"{year} rows {len(pyreadr.read_r(str(out))[None])}"
        except Exception as e:
            out.unlink(missing_ok=True); err = e; time.sleep(2 * (k + 1))
    return f"FAILED {year} {err}"


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        for line in ex.map(one, range(2012, 2026)):
            print(line, flush=True)
