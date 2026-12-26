"""Bound the distance from the ledger to the best possible schedule on real air."""
import itertools, json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import evaluate as ev
from evaluate import u, RES
from unannounced import bound as b

SHARES = (0.25, 0.5, 0.75)


def pair(job):
    share, phi = job
    return b.ledger_rate(6, share / 6, phi), b.least_rate(6, share / 6, phi)


if __name__ == "__main__":
    curves = {"us pm25": np.load(RES / "gamma_dev.npy")}
    curves |= {f"{r['network']} {r['pollutant']}": np.array(r["curve"]) for r in json.load(open(RES / "second_lock.json"))}
    jobs = list(itertools.product(SHARES, b.PERSISTENCE))
    with ProcessPoolExecutor(6) as ex: got = dict(zip(jobs, ex.map(pair, jobs)))
    P, out = ev.plans(6, seed=77), {}
    for s in SHARES:
        cycles = [b.ledger_rate(6, s / 6, np.exp(2j * np.pi / p)) for p in b.PERIODS]
        pairs = [got[s, p] for p in b.PERSISTENCE]
        print("floor share", s, "single terms, percent above the bound", [round(100 * (np.sqrt(a / z) - 1), 2) for a, z in pairs])
        for name, g in curves.items():
            c = b.certificate(g, 6, s / 6, pairs, cycles)
            c["year_over_coin"] = float(np.sqrt(u.autocovariance_cost(P[f"ledger {s}"], g) / u.autocovariance_cost(P["coin"], g)))
            out.setdefault(name, {})[s] = c
    for name, v in out.items(): print(f"{name:9s}", "misfit", round(v[0.5]["misfit"], 3), {s: f"{100 * c['gap']:.2f}% over/coin {c['over_coin']:.3f} year {c['year_over_coin']:.3f}" for s, c in v.items()})
    json.dump(dict(single={f"{s} {p}": v for (s, p), v in got.items()}, curves=out), open(RES / "certificate.json", "w"), indent=1)
