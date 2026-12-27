# Quiet Theta Harbor — defined-risk options week

[![make.fun](https://make.fun/badge/predicted-options-all-week-01.svg)](https://make.fun/c/predicted-options-all-week-01)
[![rank](https://make.fun/badge/predicted-options-all-week-01/arvm12gt/predicted-options-week-01/rank.svg)](https://make.fun/c/predicted-options-all-week-01)
[![reward](https://make.fun/badge/predicted-options-all-week-01/arvm12gt/predicted-options-week-01/reward.svg)](https://make.fun/c/predicted-options-all-week-01)

Entry for [predicted-options-all-week-01](https://make.fun/bounty/predicted-options-all-week-01):
a live US + crypto options bot on predicted.gg, ranked by MPPM(γ=10).

## Strategy

Most entrants buy directional calls/puts and get eaten by theta and vol
crush; γ=10 MPPM punishes the resulting swings. This bot is the seller:
small **iron condors** (atomic 4-leg combos) on SPY, QQQ and BTC-USD
options — short strikes ~2.8–6% out of the money, narrow wings so every
structure's max loss is defined and small, expiry kept past the race
deadline to avoid pin risk, two tranches per underlying, hard flatten
below −0.4% equity or 3h before the deadline lock. Delta stays near
neutral by construction; the book earns theta if realized vol comes in
under implied.

Honest simulation (`backtest.py`, Black–Scholes Monte Carlo): at fair
prices mean P&L is slightly negative after spread penalty (−$28 on
$100k, p5 −$267); with a 2-point vol risk premium the win rate is 54%.
The edge, if any, is the vol risk premium — sizing keeps the p5 inside
−0.3% either way.

## Files

- `main.py` — entrypoint, copies `PREDICTED.json` to `/output/`
- `bot.py` — the trading bot (`tick` / `status` / `run`)
- `bind.py` — places the resting bind order, writes `PREDICTED.json`
- `backtest.py`, `test_bot.py` — simulation and tests
- `PREDICTED.json` — signed bind receipt for the fresh agent

No API keys are committed; the bot reads `CT_API_KEY` from the
environment at runtime.
