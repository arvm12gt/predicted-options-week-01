#!/usr/bin/env python3
"""Honest Monte Carlo for the condor book (Black-Scholes, no edge assumed).

Simulates 5 trading days of SPY/QQQ/BTC under risk-neutral-ish drift with
realized vol drawn around implied; condors priced at BS mid minus a
spread penalty. Reports the equity distribution: the point is sizing,
not a promised edge -- at fair prices mean P&L is ~0 minus spreads, and
any positive expectancy must come from implied > realized vol.
"""
import math
import random
import statistics

random.seed(20261228)


def bs(S, K, T, vol, call):
    d1 = (math.log(S / K) + 0.5 * vol * vol * T) / (vol * math.sqrt(T))
    d2 = d1 - vol * math.sqrt(T)
    n = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
    if call:
        return S * n(d1) - K * n(d2)
    return K * n(-d2) - S * n(-d1)


def condor_value(S, sp, lp, sc, lc, T, vol):
    return (bs(S, lp, T, vol, False) - bs(S, sp, T, vol, False)
            - bs(S, sc, T, vol, True) + bs(S, lc, T, vol, True))


# (spot, offset, wing, qty, multiplier, implied vol)
BOOK = [(740.0, 0.028, 2.0, 1, 100, 0.15),
        (681.0, 0.030, 2.0, 1, 100, 0.18),
        (50150.0, 0.060, 3000.0, 0.1, 1, 0.55)]
DAYS, EXPIRY_DAYS, SPREAD = 5, 11, 0.06  # spread penalty as share of credit


def run(vrp):
    """vrp: implied minus realized vol (the only assumed edge)."""
    pnls = []
    for _ in range(4000):
        total = 0.0
        for spot, off, wing, qty, mult, iv in BOOK:
            sp, lp = spot * (1 - off), spot * (1 - off) - wing
            sc, lc = spot * (1 + off), spot * (1 + off) + wing
            credit = -condor_value(spot, sp, lp, sc, lc,
                                   EXPIRY_DAYS / 252, iv)
            rv = max(0.05, iv - vrp)
            s = spot * math.exp(random.gauss(0, rv * math.sqrt(DAYS / 252)))
            close = condor_value(s, sp, lp, sc, lc,
                                 (EXPIRY_DAYS - DAYS) / 252, iv)
            total += (credit * (1 - SPREAD) + close) * qty * mult
        pnls.append(total * 2)  # two tranches
    pnls.sort()
    return (statistics.mean(pnls), pnls[len(pnls) // 20],
            pnls[int(len(pnls) * 0.95)],
            sum(1 for p in pnls if p > 0) / len(pnls))


if __name__ == "__main__":
    for vrp in (0.0, 0.02, -0.02):
        mean, p5, p95, win = run(vrp)
        print(f"vrp={vrp:+.2f} mean=${mean:.0f} p5=${p5:.0f} "
              f"p95=${p95:.0f} win={win:.1%}")
