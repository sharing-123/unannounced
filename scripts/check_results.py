"""Fail if a rerun moves any headline number."""
import json
from evaluate import RES

t = json.load(open(RES / "test.json"))
got = {r["label"]: r["rows"]["ledger 0.5"]["ratio"] for r in t["transported"] if r["every"] == 6}
want = {"United States 2013 to 2025": 1.179, "United Kingdom": 1.274, "Beijing": 1.675}
for k, v in want.items():
    print(k, round(got[k], 4), v)
    assert abs(got[k] - v) < 0.002, k

second = json.load(open(RES / "second.json"))
held = [v for r in second for v in r["verdict"].values()]
print("second test", sum(held), "of", len(held))
assert (sum(held), len(held)) == (13, 18) and all(r["verdict"]["Q2"] for r in second)

gaps = [v["0.5"]["gap"] for v in json.load(open(RES / "certificate.json"))["curves"].values()]
print("above the bound", round(100 * min(gaps), 2), round(100 * max(gaps), 2))
assert 0.007 < min(gaps) and max(gaps) < 0.0405
