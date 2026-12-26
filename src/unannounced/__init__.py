"""Inspection calendars that nobody can predict and that still keep count."""
from .core import (
    autocovariance_cost, calendar, coin, coin_with_cap, commit, count_surplus_decay,
    deterrence_floor, escape_probability, floor_of, ledger, leaky_threshold, mixture_factor,
    optimal_ledger_dp, renewal_factor, stratified, tipping_bias, verify,
)

__version__ = "0.1.0"
__all__ = [n for n in dir() if not n.startswith("_") and n != "core"]
