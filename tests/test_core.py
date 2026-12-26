import itertools

import numpy as np
import pytest

import unannounced as u


@pytest.mark.parametrize("every,share", list(itertools.product((2, 3, 6, 12), (0.1, 0.25, 0.5, 0.7))))
def test_ledger_reaches_the_exact_optimum(every, share):
    floor = share / every
    a, p = u.ledger_balance_law(every, floor)
    assert p.min() > -1e-12 and abs(p.sum() - 1) < 1e-9
    var = p @ a**2 - (p @ a) ** 2
    # The balance is counted from the owed line, one step after the decision.
    centre = p @ a + np.linspace(-1.5, 1.5, 25)
    best, _, _ = u.optimal_ledger_dp(every, floor, centres=centre)
    assert best >= var - 1e-6
    assert best <= var + 2e-3


@pytest.mark.parametrize("every", (3, 6))
@pytest.mark.parametrize("share", (0.0, 0.25, 0.5, 0.75))
def test_every_schedule_spends_the_same_budget_on_every_day(every, share):
    n = 40000
    for x in (u.ledger(20, 1 / every, share / every, n, 1), u.coin_with_cap(20, 1 / every, share / every, n, 2),
              u.calendar(20, every, n, 3), u.stratified(20, every, n, 4), u.coin(20, 1 / every, n, 5)):
        se = np.sqrt(1 / every * (1 - 1 / every) / n)
        assert np.abs(x.mean(0) - 1 / every).max() < 5 * se


def test_zero_floor_is_the_calendar():
    x = u.ledger(300, 1 / 6, 0.0, 50, 0)
    assert all(set(np.diff(np.flatnonzero(row))) == {6} for row in x)


def test_floor_equal_to_rate_is_the_coin():
    x = u.coin_with_cap(4000, 1 / 6, 1 / 6 - 1e-9, 200, 0)
    gaps = np.concatenate([np.diff(np.flatnonzero(r)) for r in x])
    assert abs(gaps.std() - np.sqrt(30)) < 0.1


@pytest.mark.parametrize("share", (0.25, 0.5, 0.75))
def test_no_history_pushes_the_chance_below_the_floor(share):
    floor = share / 6
    x = u.ledger(60, 1 / 6, floor, 200000, 9)
    key = x[:, 40:52] @ (1 << np.arange(12))
    hit = x[:, 52]
    n, s = np.bincount(key, minlength=4096), np.bincount(key, hit, minlength=4096)
    seen = n > 300
    z = (s[seen] / n[seen] - floor) / np.sqrt(floor * (1 - floor) / n[seen])
    assert z.min() > -4.5
    assert abs(np.median(s[seen] / n[seen]) - floor) < 0.02


@pytest.mark.parametrize("phi,share", list(itertools.product((0.3, 0.6, 0.9), (0.25, 0.5, 0.75))))
def test_closed_form_matches_simulation(phi, share):
    days, floor = 1200, share / 6
    x = u.coin_with_cap(days, 1 / 6, floor, 1500, 4)
    got = u.autocovariance_cost(x, phi ** np.arange(days)) * days
    want = 6 * u.renewal_factor(phi, 1 / 6, floor) - (1 + phi) / (1 - phi)
    assert got == pytest.approx(want, rel=0.04)


def test_cap_beats_random_renewal_rivals_for_convex_correlation():
    rng = np.random.default_rng(3)
    rate, floor, top = 1 / 6, 1 / 24, 160
    for _ in range(300):
        haz = floor + (1 - floor) * rng.random(top) ** rng.uniform(1, 40)
        lo, hi = 0.0, 1.0
        for _ in range(60):  # scale the free part of the hazard to hit the budget
            mid = (lo + hi) / 2
            h = floor + mid * (haz - floor); h[-1] = 1
            mean = np.cumprod(np.insert(1 - h, 0, 1))[:-1].sum()
            lo, hi = (mid, hi) if mean > 1 / rate else (lo, mid)
        if abs(mean - 6) > 1e-6:
            continue
        s = np.cumprod(np.insert(1 - h, 0, 1))[:-1]
        for phi in (0.3, 0.7, 0.95):
            g = 1 - (1 - phi) * np.sum(phi ** np.arange(top) * s)
            assert (1 + g) / (1 - g) >= u.renewal_factor(phi, rate, floor) - 1e-7


def test_abel_identity():
    """Sampling error of a random walk is the running balance times its steps."""
    rng = np.random.default_rng(0)
    x = u.ledger(500, 1 / 6, 1 / 12, 1, 0)[0].astype(float)
    step = rng.normal(size=500); walk = np.cumsum(step)
    bal = np.cumsum(x - 1 / 6)
    left = np.sum((x - 1 / 6) * walk)
    assert left == pytest.approx(bal[-1] * walk[-1] - np.sum(bal[:-1] * step[1:]))


def test_surplus_tail_decays_at_the_stated_rate():
    a, p = u.ledger_balance_law(6, 1 / 12)
    tail = np.array([p[a >= k].sum() for k in (3, 6)])
    assert np.log(tail[0] / tail[1]) / 3 == pytest.approx(u.count_surplus_decay(1 / 6, 1 / 12), rel=1e-3)


def test_seal_opens_only_with_the_same_plan():
    seal = u.commit(["2027-01-04"], "k")
    assert u.verify(["2027-01-04"], "k", seal) and not u.verify(["2027-01-05"], "k", seal)


@pytest.mark.parametrize("rate,floor", [(0, 0), (1, 0), (0.2, 0.3), (0.2, -0.1)])
def test_bad_input_is_refused(rate, floor):
    with pytest.raises(ValueError):
        u.ledger(10, rate, floor)


@pytest.mark.parametrize("leak", (0.5, 0.8, 0.95))
def test_error_equals_second_moment_of_the_leaky_balance(leak):
    """For correlation leak**k the long run error is (leak**-2 - 1) E[a**2]."""
    x = u.ledger(6000, 1 / 6, 1 / 12, 300, 2)[:, :].astype(float) - 1 / 6
    a, second, direct = np.zeros(300), 0.0, 0.0
    for t in range(6000):
        if t >= 200:
            second += (a**2).mean()
            direct += (x[:, t] ** 2 + 2 * x[:, t] * a).mean()
        a = leak * (a + x[:, t])
    assert direct == pytest.approx((leak**-2 - 1) * second, rel=0.01)


@pytest.mark.parametrize("share", (0.0, 0.25, 0.5, 0.75))
def test_leak_bias_matches_a_simulated_insider(share):
    rate, floor, cut, n = 1 / 6, share / 6, 1.0, 4000
    rng = np.random.default_rng(1)
    bal, dirty, seen, hits = rng.random(n), 0.0, 0.0, 0
    for t in range(3000):
        sure = bal <= 1e-9
        level = -cut * sure
        hit = sure | (rng.random(n) < floor)
        bal += hit - rate
        dirty += level.sum(); seen += level[hit].sum(); hits += hit.sum()
    assert dirty / (3000 * n) - seen / hits == pytest.approx(u.leak_bias(cut, rate, floor), abs=0.01)
