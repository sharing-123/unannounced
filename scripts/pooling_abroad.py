"""The shared calendar against separate ledgers for national and city means abroad."""
import json
import numpy as np
import evaluate as ev
from evaluate import u, RES

rng = np.random.default_rng(12); out = {}
cal = np.stack([(np.arange(365) + k) % 6 == 0 for k in range(6)])
led = u.ledger(365, 1 / 6, 1 / 12, 8000, 5)
for name in ("uk", "beijing"):
    X, S, Y = ev.load([name]); Z, _ = ev.relative(X); rows = []
    for y in np.unique(Y):
        z = Z[Y == y]; ok = np.isfinite(z); a = np.where(ok, z, 0.0)
        e = lambda s: float(((a * s).sum(-1) / (ok * s).sum(-1)).mean() ** 2)
        rows.append([int(y), len(z), np.mean([e(np.repeat(c[None], len(z), 0)) for c in cal]), np.mean([e(led[rng.integers(0, 8000, len(z))]) for _ in range(300)])])
    r = np.array(rows, float)
    out[name] = dict(years=len(r), median_sites=float(np.median(r[:, 1])), shared_pct=100 * float(np.sqrt(r[:, 2].mean())), ledger_pct=100 * float(np.sqrt(r[:, 3].mean())), ratio=float(np.sqrt(r[:, 3].mean() / r[:, 2].mean())), years_better=int((r[:, 3] < r[:, 2]).sum()))
print(out); json.dump(out, open(RES / "pooling_abroad.json", "w"), indent=1)
