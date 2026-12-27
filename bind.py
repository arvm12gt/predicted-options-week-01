#!/usr/bin/env python3
"""Place the far-below-touch resting bind order and write PREDICTED.json."""
import base64
import hashlib
import json
import os
import subprocess
import sys

SLUG = "predicted-options-all-week-01"
ACCOUNT_ID = "01a1e6d9-c653-7097-a3d5-46ba3a8be3d7"
BASE = os.environ.get("PREDICTED_BASE", "https://predicted.gg")


def nonce(agent_id):
    raw = f"makefun predicted bind v1\n{SLUG}\n{ACCOUNT_ID}\n{agent_id}"
    digest = hashlib.sha256(raw.encode()).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def main():
    creds = json.load(open(sys.argv[1]))
    # far-below-touch: buy a deep out-of-the-money put at the minimum
    # price increment; it rests unfilled as the signed bind receipt.
    order = {
        "client_order_id": nonce(creds["agent_id"]),
        "symbol": sys.argv[2],
        "asset_class": "option",
        "side": "buy",
        "type": "limit",
        "time_in_force": "gtc",
        "qty": sys.argv[3],
        "limit_price": sys.argv[4],
    }
    cmd = ["curl", "-s", "-X", "POST", BASE + "/v1/orders",
           "-H", f"Authorization: Bearer {creds['api_key']}",
           "-H", "Content-Type: application/json", "-d", json.dumps(order)]
    resp = json.loads(subprocess.run(cmd, capture_output=True,
                                     text=True, timeout=60).stdout)
    print(json.dumps(resp)[:500])
    receipt = resp.get("receipt") or resp.get("order", {}).get("receipt")
    if not receipt:
        raise SystemExit("no receipt in response")
    out = {"handle": creds["handle"], "order": order, "receipt": receipt}
    json.dump(out, open("PREDICTED.json", "w"), indent=1)
    print("PREDICTED.json written for", creds["handle"])


if __name__ == "__main__":
    main()
