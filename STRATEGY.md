# Strategy notes

- Ranking: annualized MPPM(γ=10) over five NYSE sessions; paid places
  need MPPM > 0 (beat cash), top 25 of the field share $100.
- Crowd: directional long premium. Theta + vol crush + γ=10 swing
  penalty is a triple tax on that book.
- Ours: defined-risk short vol. Iron condors via `/v1/orders/combo`
  (2–4 leg atomic combos are supported), SPY/QQQ/BTC-USD, short strikes
  2.8%/3.0%/6.0% OTM, wings $2/$2/$3000, qty 1/1/0.1, two tranches
  (second 0.6% closer), expiry ≥7d and strictly after the deadline
  (no expiry-day pin), flatten at −0.4% equity or deadline−3h.
- Fills: each condor is 4 leg fills; up to 6 structures ⇒ ≥10 window
  fills with every order tagged `mf1.<commit8>.<n>`.
- Simulation honesty: fair-price mean is negative after spreads; the
  bet is implied > realized vol over a holiday-shortened week, sized
  so p5 ≈ −0.27% of equity.
