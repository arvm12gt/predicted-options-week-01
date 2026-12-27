from datetime import date

import bind
import bot
from backtest import bs, condor_value


def test_nonce_shape():
    n = bind.nonce("agt_test")
    assert n.startswith("mf1:") and len(n) == 44
    assert n == bind.nonce("agt_test")


def test_symbol_formats():
    assert bot.symbol_for("SPY", date(2027, 1, 8), "put", 719) \
        == "SPY270108P00719000"
    assert bot.symbol_for("BTC-USD", date(2027, 1, 8), "call", 53000) \
        == "BTC_USDC-8JAN27-53000-C"


def test_pick_expiry_skips_pin():
    # deadline is 2027-01-04; expiry must land after it
    assert bot.pick_expiry(date(2026, 12, 28)) == date(2027, 1, 8)


def test_bs_condor_credit_positive():
    v = condor_value(740, 719, 717, 761, 763, 11 / 252, 0.15)
    assert v < 0  # short condor has negative value = credit received
    assert bs(740, 740, 11 / 252, 0.15, True) > 0
