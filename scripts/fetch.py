"""Download the public inputs. Safe to rerun, finished files are skipped."""
import concurrent.futures as cf, sys, time, urllib.request, zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
AQS = "https://aqs.epa.gov/aqsweb/airdata/daily_88101_{}.zip"
UCI = "https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip"


def good(path):
    try:
        with zipfile.ZipFile(path) as z:
            return z.testzip() is None
    except Exception:
        return False


def get(url, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if good(path):
        return f"have {path.name}"
    part = path.with_suffix(".part")
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as f:
                while chunk := r.read(1 << 16):
                    f.write(chunk)
            if good(part):
                part.replace(path)
                return f"got {path.name}"
        except Exception as e:
            err = e
        time.sleep(3 * (attempt + 1))
    return f"FAILED {path.name}"


if __name__ == "__main__":
    jobs = [(AQS.format(y), RAW / "aqs" / f"daily_88101_{y}.zip") for y in range(2000, 2026)]
    jobs.append((UCI, RAW / "beijing" / "uci501.zip"))
    with cf.ThreadPoolExecutor(6) as ex:
        for line in ex.map(lambda j: get(*j), jobs):
            print(line, flush=True)
