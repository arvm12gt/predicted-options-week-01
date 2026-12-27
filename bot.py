#!/usr/bin/env python3
"""Quiet Theta Harbor: defined-risk short-volatility options bot.

Sells small iron condors (atomic 4-leg combos) on SPY, QQQ and BTC-USD
options on predicted.gg. Gamma-10 MPPM punishes swings, so the book is
sized for steady theta, not direction: short strikes ~2.8% (equity) /
6% (BTC) out of the money, narrow wings cap the loss per structure,
expiry is kept past the race deadline to avoid pin risk, and everything
is closed before the deadline lock. Hard stops flatten the book.
"""
import json
import math
import os
import subprocess
import sys
import time
import urllib.request
from datetime import date, datetime, timezone

BASE = os.environ.get("PREDICTED_BASE", "https://predicted.gg")
DEADLINE = datetime(2027, 1, 4, 21, 30, tzinfo=timezone.utc)
EQUITY_FLOOR = 99_600.0          # flatten everything below -0.4%
MAX_STRUCTURES = 6
STATE_PATH = os.environ.get("BOT_STATE", "bot-state.json")

# underlying -> (spot symbol for Yahoo, short-strike offset, wing width, qty)
BOOK = {
    "SPY": ("SPY", 0.028, 2.0, "1"),
    "QQQ": ("QQQ", 0.030, 2.0, "1"),
    "BTC-USD": ("BTC-USD", 0.060, 3000.0, "0.1"),
}


def api(method, path, body=None):
    key = os.environ["CT_API_KEY"]
    cmd = ["curl", "-s", "-X", method, BASE + path,
           "-H", f"Authorization: Bearer {key}",
           "-H", "Content-Type: application/json"]
    if body is not None:
        cmd += ["-d", json.dumps(body)]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    return json.loads(out.stdout)


def spot(symbol):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
           "?range=1d&interval=5m")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return float(data["chart"]["result"][0]["meta"]["regularMarketPrice"])


def pick_expiry(today):
    """First Friday at least 7 days out and past the deadline (no pin)."""
    d = today
    while True:
        d = date.fromordinal(d.toordinal() + 1)
        if d.weekday() == 4 and (d - today).days >= 7 \
                and d > DEADLINE.date():
            return d


def symbol_for(underlying, expiry, opt_type, strike):
    if underlying == "BTC-USD":
        tag = expiry.strftime("%-d%b%y").upper()
        return f"BTC_USDC-{tag}-{int(strike)}-{'C' if opt_type=='call' else 'P'}"
    tag = expiry.strftime("%y%m%d")
    return (f"{underlying}{tag}{'C' if opt_type=='call' else 'P'}"
            f"{int(round(strike * 1000)):08d}")


def verified(underlying, expiry, opt_type, strike, step):
    """Nudge the strike by `step` until the venue lists the contract."""
    for delta in (0, step, -step, 2 * step, -2 * step, 3 * step, -3 * step):
        sym = symbol_for(underlying, expiry, opt_type, strike + delta)
        got = api("GET", f"/v1/instruments/{sym}")
        if got.get("symbol") == sym:
            return sym
    return None


def condor_legs(underlying, expiry, px, offset, wing):
    step = 500.0 if underlying == "BTC-USD" else 1.0
    rnd = lambda x: round(x / step) * step
    specs = [("put", rnd(px * (1 - offset) - wing), "buy"),
             ("put", rnd(px * (1 - offset)), "sell"),
             ("call", rnd(px * (1 + offset)), "sell"),
             ("call", rnd(px * (1 + offset) + wing), "buy")]
    legs = []
    for opt_type, strike, side in specs:
        sym = verified(underlying, expiry, opt_type, strike, step)
        if not sym:
            return None
        legs.append({"symbol": sym, "side": side, "ratio": "1"})
    if len({l["symbol"] for l in legs}) < 4:
        return None
    return legs


def load_state():
    if os.path.exists(STATE_PATH):
        return json.load(open(STATE_PATH))
    return {"seq": 0, "structures": []}


def save_state(st):
    json.dump(st, open(STATE_PATH, "w"), indent=1)


def place(st, underlying, qty, legs, commit8, opening):
    """US options: one atomic combo. Deribit: single legs
    (combos are US-listed only). True if accepted."""
    if underlying != "BTC-USD":
        st["seq"] += 1
        body = {"client_order_id": f"mf1.{commit8}.{st['seq']}",
                "asset_class": "option",
                "side": "sell" if opening else "buy", "qty": qty,
                "type": "market", "time_in_force": "day", "legs": legs}
        resp = api("POST", "/v1/orders/combo", body)
        print("combo", underlying, json.dumps(resp)[:300])
        if "order" in resp or "id" in resp:
            return True
        st["seq"] -= 1
        return False
    ok = True
    for leg in legs:
        st["seq"] += 1
        body = {"client_order_id": f"mf1.{commit8}.{st['seq']}",
                "symbol": leg["symbol"], "asset_class": "option",
                "side": leg["side"], "qty": qty, "type": "market",
                "time_in_force": "gtc"}
        resp = api("POST", "/v1/orders", body)
        print("leg", leg["symbol"], leg["side"], json.dumps(resp)[:200])
        if not ("order" in resp or "id" in resp):
            ok = False
    return ok


def close_structure(st, struct, commit8):
    legs = [dict(l, side=("sell" if l["side"] == "buy" else "buy"))
            for l in struct["legs"]]
    return place(st, struct["underlying"], struct["qty"], legs,
                 commit8, opening=False)

def tick():
    commit8 = os.environ["RACE_COMMIT8"]
    st = load_state()
    now = datetime.now(timezone.utc)
    acct = api("GET", "/v1/account")
    equity = float(acct["equity"])
    fills = api("GET", "/v1/fills?limit=200").get("items", [])
    print(f"equity={equity:.2f} fills={len(fills)} "
          f"structures={len(st['structures'])}")
    flatten = equity < EQUITY_FLOOR or (DEADLINE - now).total_seconds() < 3 * 3600
    if flatten:
        st["structures"] = [s for s in st["structures"]
                            if not close_structure(st, s, commit8)]
        save_state(st)
        return
    if len(st["structures"]) >= MAX_STRUCTURES:
        return
    held = {}
    for s in st["structures"]:
        held[s["underlying"]] = held.get(s["underlying"], 0) + 1
    for underlying, (sym, offset, wing, qty) in BOOK.items():
        if held.get(underlying, 0) >= 2:
            continue
        # second tranche sits a little closer once the first is on
        off = offset - 0.006 * held.get(underlying, 0)
        try:
            px = spot(sym)
        except Exception as e:  # data hiccup: skip, next tick retries
            print(underlying, "skip", e)
            continue
        expiry = pick_expiry(now.date())
        legs = condor_legs(underlying, expiry, px, off, wing)
        if not legs:
            print(underlying, "no legs", expiry, px)
            continue
        if place(st, underlying, qty, legs, commit8, opening=True):
            st["structures"].append({"underlying": underlying, "qty": qty,
                                     "legs": legs, "expiry": str(expiry)})
            save_state(st)
    save_state(st)


def status():
    acct = api("GET", "/v1/account")
    fills = api("GET", "/v1/fills?limit=200").get("items", [])
    pos = api("GET", "/v1/positions").get("items", [])
    tagged = sum(1 for f in fills
                 if str(f.get("client_order_id", "")).startswith("mf1."))
    print(f"equity={acct['equity']} fills={len(fills)} tagged={tagged} "
          f"positions={len(pos)}")
    for p in pos:
        print(p["symbol"], p["qty"], p.get("unrealized_pnl"))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "status":
        status()
    elif len(sys.argv) > 1 and sys.argv[1] == "run":
        while True:
            tick()
            time.sleep(6 * 3600)
    else:
        tick()
