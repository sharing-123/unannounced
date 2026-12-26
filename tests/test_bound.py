import numpy as np
import pytest
import unannounced as u
from unannounced import bound as b


def rate_of(x, phi, r, lags=200):
    """Error rate per day measured from simulated schedules."""
    z = x - r
    f = np.fft.irfft((np.abs(np.fft.rfft(z, 2 * z.shape[1])) ** 2).mean(0))[:lags]
    c = f / (z.shape[1] - np.arange(lags))
    return c[0] + 2 * (c[1:] * phi ** np.arange(1, lags)).sum()


@pytest.mark.parametrize("phi", (0.4, 0.8, 0.92))
def test_exact_rate_of_the_ledger_matches_simulation(phi):
    x = u.ledger(2000, 1 / 6, 1 / 12, 3000, 8)
    assert rate_of(x, phi, 1 / 6) == pytest.approx(b.ledger_rate(6, 1 / 12, phi), rel=0.02)


@pytest.mark.parametrize("phi", (0.4, 0.8, 0.92, 0.98))
@pytest.mark.parametrize("share", (0.25, 0.5, 0.75))
def test_no_schedule_goes_below_the_bound(phi, share):
    m = share / 6
    low = b.least_rate(6, m, phi, 3000)

    assert low <= b.ledger_rate(6, m, phi) * (1 + 1e-6)
    x = u.coin_with_cap(1500, 1 / 6, m, 2000, 3)
    assert low <= rate_of(x, phi, 1 / 6) * 1.01


def test_leaky_rival_beats_the_ledger_but_not_the_bound():
    phi, m = 0.92, 1 / 12
    low, mine = b.least_rate(6, m, phi), b.ledger_rate(6, m, phi)
    tau = u.leaky_threshold(1 / 6, m, phi)
    rival = rate_of(u.ledger(2000, 1 / 6, m, 4000, 5, phi, tau), phi, 1 / 6)
    assert low * 0.99 <= rival < mine


def test_bound_settles_as_the_grid_is_refined():
    a, c = (b.least_rate(6, 1 / 12, 0.85, n) for n in (3000, 9000))
    assert a == pytest.approx(c, rel=2e-3)


def test_mixture_recovers_a_known_curve():
    k = np.arange(365)
    g = 0.3 * (k == 0) + 0.5 * 0.6**k + 0.15 * 0.96**k + 0.05 * np.cos(2 * np.pi * k / 7)
    assert b.mixture(g)[2] < 1e-3
