"""How far any schedule is from the best one, for pollution that is not persistent.

For a correlation that mixes geometric terms the error rate of a schedule is a
weighted sum of single term rates. The minimum of a sum is at least the sum of
the minima, so solving each term alone bounds every schedule from below.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar, nnls
from scipy.sparse import coo_matrix, identity
from scipy.sparse.linalg import spsolve

from .core import ledger_balance_law

PERSISTENCE = (0.0, 0.2, 0.4, 0.6, 0.75, 0.85, 0.92, 0.96, 0.98, 0.99)
PERIODS = (7, 3.5, 7 / 3, 365, 182.5, 365 / 3, 91.25)


def ledger_rate(every, floor, phi):
    """Exact error rate of the ledger per day, for unit variance pollution.

    A complex ``phi`` on the unit circle gives the rate for a pure cycle.
    """
    r = 1 / every
    balance, law = ledger_balance_law(every, floor)
    n, i = len(law), np.arange(len(law))
    up = np.where(i <= every - 1, 1.0, floor)
    hi, lo = np.minimum(i + every - 1, n - 1), np.maximum(i - 1, 0)
    T = coo_matrix((np.concatenate([up, 1 - up]), (np.concatenate([i, i]), np.concatenate([hi, lo]))), (n, n))
    ahead = spsolve((identity(n) - phi * T).tocsc(), up - r)
    return float(np.real(r * (1 - r) + 2 * phi * (law @ (up * (1 - r) * ahead[hi] - (1 - up) * r * ahead[lo]))))


def dual_value(every, floor, phi, price, points=6000, tol=1e-9):
    """Least long run cost when each sample beyond the budget costs ``price``.

    Any price gives a lower bound on the error rate of every schedule that has
    the right budget and floor, whatever it remembers.
    """
    r, lazy = 1 / every, 0.7
    a = np.linspace(max(-6.0, -r * phi / (1 - phi)), min(12.0, (1 - r) * phi / (1 - phi)), points)
    cost = (phi**-2 - 1) * a**2
    yes, no = np.clip(phi * (a + 1 - r), a[0], a[-1]), np.clip(phi * (a - r), a[0], a[-1])
    v = np.zeros(len(a))
    for _ in range(60000):
        hit, skip = np.interp(yes, a, v) + price * (1 - r), np.interp(no, a, v) - price * r
        change = cost + floor * hit + (1 - floor) * np.minimum(hit, skip) - v
        low, high = change.min(), change.max()
        if high - low < tol:
            break
        v += lazy * change
        v -= v[len(v) // 2]
    return low


def least_rate(every, floor, phi, points=None):
    """Best dual bound over the price of a sample. Every price is valid.

    Interpolation lifts the bound a little when the balance hardly leaks, so
    the grid is finer there.
    """
    points = points or (6000 if phi < 0.98 else 20000)
    r = 1 / every
    if phi == 0:
        return r * (1 - r)
    best = minimize_scalar(lambda c: -dual_value(every, floor, phi, c, 1500, 1e-7), bounds=(-3, 3), method="bounded", options=dict(xatol=1e-4))
    return dual_value(every, floor, phi, best.x, points)


def mixture(gamma, lags=180, persistence=PERSISTENCE, periods=PERIODS):
    """Nonnegative weights on decaying terms and on cycles, with a free level.

    The level never decays. It moves the sampled mean and the true mean
    together, so it carries no sampling error. Returns the two sets of weights
    and the root mean square misfit.
    """
    k = np.arange(lags)
    decay = [np.where(k == 0, 1.0, 0.0) if p == 0 else p**k for p in persistence]
    cycle = [np.cos(2 * np.pi * k / p) for p in periods]
    A = np.column_stack([*decay, *cycle, np.ones(lags), -np.ones(lags)])
    w, _ = nnls(A, np.asarray(gamma)[:lags])
    d = len(persistence)
    return w[:d], w[d : d + len(periods)], float(np.sqrt(np.mean((A @ w - gamma[:lags]) ** 2)))


def certificate(gamma, every, floor, decay_rates, cycle_rates):
    """Error of the ledger over the least error any schedule could have.

    ``decay_rates`` holds (ledger, bound) for each persistence. A cycle could
    in principle be avoided altogether, so its bound is zero.
    """
    w, c, misfit = mixture(gamma)
    d = np.asarray(decay_rates)
    mine = w @ d[:, 0] + c @ np.asarray(cycle_rates)
    r = 1 / every
    coin = (w.sum() + c.sum()) * r * (1 - r)
    return dict(gap=float(np.sqrt(mine / (w @ d[:, 1])) - 1), over_coin=float(np.sqrt(mine / coin)), misfit=misfit)
