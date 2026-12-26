"""Schedules, their error, and what an informed adversary can do against them.

Units used throughout. Time is in days. ``rate`` is samples per day, so the
one in six calendar has rate 1/6. ``floor`` is the smallest chance, on any day
and given everything that happened before, that the day is sampled.
"""
from __future__ import annotations

import hashlib
import json
import math

import numpy as np


def _check(rate, floor=0.0):
    if not 0 < rate < 1:
        raise ValueError(f"rate must lie strictly between 0 and 1, got {rate}")
    if not 0 <= floor <= rate:
        raise ValueError(f"floor must lie between 0 and the rate {rate:.4g}, got {floor}")


# Schedules. Each returns a boolean array of shape (n, days).

def calendar(days, every, n=1, rng=None):
    """The published calendar with a uniformly random starting day."""
    rng = np.random.default_rng(rng)
    start = rng.integers(0, every, n)
    return (np.arange(days)[None] + start[:, None]) % every == 0


def coin(days, rate, n=1, rng=None):
    """An independent coin every day."""
    _check(rate)
    return np.random.default_rng(rng).random((n, days)) < rate


def stratified(days, every, n=1, rng=None):
    """One uniformly chosen day in each consecutive block."""
    rng = np.random.default_rng(rng)
    blocks = days // every + 2
    pick = np.arange(blocks) * every + rng.integers(0, every, (n, blocks))
    out = np.zeros((n, blocks * every), bool)
    np.put_along_axis(out, pick, True, axis=1)
    shift = rng.integers(0, every, n)
    return out[np.arange(n)[:, None], shift[:, None] + np.arange(days)]


def ledger(days, rate, floor, n=1, rng=None, leak=1.0, threshold=0.0, burn=400):
    """Flip a coin each morning, and sample for certain only when behind.

    The balance is the number of samples taken minus the number owed. A day is
    sampled if the coin with chance ``floor`` lands or if the balance is at or
    below ``threshold``. With ``leak`` equal to one the threshold only shifts
    the calendar, so there is nothing to tune.
    """
    _check(rate, floor)
    rng = np.random.default_rng(rng)
    # A full unit of phase, otherwise every plan shares the same deadline days.
    balance = rng.random(n)
    out = np.empty((n, days), bool)
    for t in range(-burn, days):
        hit = (rng.random(n) < floor) | (balance <= threshold + 1e-9)
        balance = leak * (balance + hit - rate)
        if t >= 0:
            out[:, t] = hit
    return out


def _cap(rate, floor):
    """Whole days K and remainder p with sum of survival equal to 1/rate."""
    total, k = 0.0, 0
    while total + (1 - floor) ** k <= 1 / rate + 1e-12:
        total += (1 - floor) ** k
        k += 1
        if k > 100000:
            return k, 0.0
    return k, (1 / rate - total) / (1 - floor) ** k


def coin_with_cap(days, rate, floor, n=1, rng=None, burn=400):
    """The best policy that remembers only the time since the last sample."""
    _check(rate, floor)
    rng = np.random.default_rng(rng)
    k, p = _cap(rate, floor)
    age, extra = rng.integers(0, max(k, 1), n), rng.random(n) < p
    out = np.empty((n, days), bool)
    for t in range(-burn, days):
        age += 1
        hit = (rng.random(n) < floor) | (age >= k + extra)
        extra = np.where(hit, rng.random(n) < p, extra)
        age[hit] = 0
        if t >= 0:
            out[:, t] = hit
    return out


# Error of the sampled mean.

def renewal_factor(phi, rate, floor):
    """Variance inflation (1+G)/(1-G) of the coin with cap, G = E[phi**gap]."""
    k, p = _cap(rate, floor)
    survive = (1 - floor) ** np.arange(k + 1)
    survive[k] *= p
    # E[phi^T] = 1 - (1-phi) * sum_j phi^j P(T > j)
    g = 1 - (1 - phi) * float(np.sum(phi ** np.arange(k + 1) * survive))
    return (1 + g) / (1 - g)


def mixture_factor(phis, weights, rate, floor):
    return float(sum(w * renewal_factor(p, rate, floor) for p, w in zip(phis, weights)))


def autocovariance_cost(schedules, gamma):
    """Mean squared error of the sampled mean against the full mean.

    ``gamma`` holds autocovariances at lags 0, 1, ... in squared data units.
    """
    x = np.asarray(schedules, float)
    x = x[x.sum(1) > 0]
    days = x.shape[1]
    w = x / x.sum(1, keepdims=True) - 1 / days
    lag = np.abs(np.subtract.outer(np.arange(days), np.arange(days)))
    return float((w @ np.asarray(gamma)[lag] * w).sum(1).mean())


def leaky_threshold(rate, floor, leak, rng=0, n=4000, days=1500):
    """Threshold that makes a leaky ledger spend exactly ``rate``."""
    if leak == 1.0:
        return 0.0
    lo, hi = -1 / (1 - leak), 1 / (1 - leak)
    for _ in range(26):
        mid = (lo + hi) / 2
        got = ledger(days, rate, floor, n, rng, leak, mid).mean()
        lo, hi = (mid, hi) if got < rate else (lo, mid)
    return (lo + hi) / 2


def ledger_balance_law(every, floor, size=4000):
    """Exact stationary law of the balance for a rate of 1/every.

    Returns balances in samples and their probabilities. The chain steps down
    by one unit of 1/every on a day without a sample and up by every-1 units
    otherwise. The top state is reflected, which only matters near floor = rate.
    """
    q = every
    zero = q - 1                # index of balance zero, the highest forced state
    up = np.where(np.arange(size) <= zero, 1.0, floor)
    down = 1 - up
    from scipy.sparse import coo_matrix, identity
    from scipy.sparse.linalg import spsolve

    n = min(size, 60 * q if floor < 0.9 / q else size)
    i = np.arange(n)
    rows = np.concatenate([np.minimum(i + q - 1, n - 1), np.maximum(i - 1, 0)])
    T = coo_matrix((np.concatenate([up[:n], down[:n]]), (rows, np.concatenate([i, i]))), (n, n)).tolil()
    A = (T - identity(n)).tolil()
    A[-1, :] = 1.0
    b = np.zeros(n); b[-1] = 1.0
    law = spsolve(A.tocsc(), b)
    return (i - q + 1) / q, law


def optimal_ledger_dp(every, floor, span=60, horizon=4000, centres=None):
    """Exact long run optimum over every policy that respects the floor.

    State is the pair (day within the cycle, samples taken minus cycles
    elapsed). The cost is the squared balance around its own mean. Returns the
    minimal variance of the balance and the forced region for each day.
    """
    counts = np.arange(-6, span)
    best = None
    for centre in np.linspace(-1.0, span / 6, 121) if centres is None else centres:
        cost, forced = _solve(every, floor, counts, centre, horizon)
        if best is None or cost < best[0]:
            best = (cost, forced, centre)
    return best


def _solve(every, floor, counts, centre, horizon):
    value = np.zeros(len(counts))
    history, forced = [], {}
    for step in range(horizon):
        day = (-step - 1) % every
        balance = counts - (day + 1) / every
        after = (balance - centre) ** 2 + value
        up = np.append(after[1:], after[-1] + 2 * abs(balance[-1] - centre) + 1)
        force = up <= after
        forced[day] = counts[force].max() if force.any() else counts[0] - 1
        value = floor * up + (1 - floor) * np.minimum(up, after)
        if day == 0:
            # One cycle earlier the same balance is written with a count one higher.
            value = np.insert(value[:-1], 0, 2 * value[0] - value[1])
            shift = value[6]
            value = value - shift
            history.append(shift / every)
            if len(history) > 30 and abs(history[-1] - history[-2]) < 1e-11:
                break
    return history[-1], forced


# The adversary.

def floor_of(schedule_name, rate, floor=None):
    """Smallest conditional chance of being sampled that an insider can find."""
    return {"calendar": 0.0, "stratified": 0.0, "coin": rate}.get(schedule_name, floor)


def escape_probability(floor, violations):
    """Most that any strategy can get for an unseen run of dirty days."""
    return (1 - floor) ** violations


def deterrence_floor(gain, penalty):
    """Smallest floor at which a dirty day is a losing bet."""
    if penalty <= 0:
        raise ValueError("penalty must be positive")
    return gain / penalty


def tipping_bias(mse_calendar, mse_ledger):
    """Strategic bias, in data units, beyond which the ledger is more accurate."""
    return math.sqrt(max(mse_ledger - mse_calendar, 0.0))


def count_surplus_decay(rate, floor):
    """Positive root of (1-m+m e^t) e^(-rt) = 1, the decay of the surplus."""
    from scipy.optimize import brentq

    f = lambda t: math.log1p(floor * math.expm1(t)) - rate * t
    hi = 1.0
    while f(hi) < 0:
        hi *= 2
    return brentq(f, 1e-9, hi)


# Sealed schedules.

def commit(plan, secret):
    """SHA-256 seal over a plan. Publish it first, open it at year end."""
    body = json.dumps(plan, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{secret}\n{body}".encode()).hexdigest()


def verify(plan, secret, seal):
    return commit(plan, secret) == seal


# What a leak costs. A polluter who knows the log cuts emissions by ``cut`` on
# days that are certain to be sampled and carries on as usual otherwise.

def certain_days(rate, floor):
    """Share of days on which the ledger or the capped coin samples for sure."""
    _check(rate, floor)
    return (rate - floor) / (1 - floor)


def leak_bias(cut, rate, floor):
    """Understatement of the mean, in the units of ``cut``, when the log leaks.

    The calendar is the case floor = 0 and gives cut * (1 - rate).
    """
    c = certain_days(rate, floor)
    return cut * (c / rate - c)


def best_floor(cut, pooled, shares, mse, rate, leaked=True):
    """Floor share that minimises noise / pooled + bias**2 on a grid of shares.

    ``mse`` is the squared error of one site-year for each share. Pooling
    averages the noise away and leaves the bias alone.
    """
    shares, mse = np.asarray(shares, float), np.asarray(mse, float)
    bias = np.array([leak_bias(cut, rate, s * rate) if leaked or s == 0 else 0.0 for s in shares])
    total = mse / pooled + bias**2
    k = int(np.argmin(total))
    return shares[k], total
