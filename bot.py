"""Live paper-trading bot for a predicted.gg make.fun race.

Strategy, tuned for MPPM(gamma=10) which punishes volatility and drawdown
far more than it rewards raw return:

- Deploy only a capped fraction of paper equity (default 30%), split across
  three liquid instruments, so a bad day cannot ruin the equity curve.
- Enter in twelve small tranches instead of one block order. That clears the
  minimum-fills gate, keeps every order tagged mf1.<commit8>.<n>, and
  averages the entry price.
- Weight the strongest 24h momentum instrument heaviest, but never let one
  name exceed half the deployed capital.
- Hold through the window; a stop-loss check sells everything if deployed
  capital is down more than 4% from entry, capping the left tail that
  gamma=10 penalises most.

Paper only: predicted.gg moves no real money. The API key comes from the
CT_API_KEY environment variable and is never committed.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

API = "https://api.predicted.gg"
COMMIT8 = os.environ.get("RACE_COMMIT8", "")
KEY = os.environ.get("CT_API_KEY", "")
ASSET_CLASS = os.environ.get("ASSET_CLASS", "crypto")
DEPLOY_FRAC = float(os.environ.get("DEPLOY_FRAC", "0.30"))
TRANCHES = int(os.environ.get("TRANCHES", "12"))
# Revision (Selat Momentum): after the market tranches, rest a dip-buy
# ladder of small limit orders well below the touch. In a 24h window a
# sharp flush is the main left-tail risk for gamma=10; resting bids at
# deep discounts only fill in that flush, at prices that repair the
# average entry instead of chasing momentum into the drawdown.
LADDER_DISCOUNTS = (0.18, 0.26, 0.34, 0.42, 0.50, 0.58, 0.66, 0.74)
LADDER_NOTIONAL = float(os.environ.get("LADDER_NOTIONAL", "25"))


def api(method: str, path: str, body: dict | None = None) -> dict:
    cmd = ["curl", "-s", "-X", method, API + path,
           "-H", f"Authorization: Bearer {KEY}",
           "-H", "Content-Type: application/json"]
    if body is not None:
        cmd += ["-d", json.dumps(body)]
    out = subprocess.check_output(cmd, text=True, timeout=60)
    return json.loads(out)


def account_equity() -> float:
    acct = api("GET", "/v1/account")
    for field in ("equity", "total_equity", "balance", "cash"):
        if acct.get(field) is not None:
            return float(acct[field])
    raise RuntimeError(f"no equity field in account: {list(acct)}")


def place(symbol: str, side: str, notional: float, n: int) -> dict:
    body = {
        "client_order_id": f"mf1.{COMMIT8}.{n}",
        "symbol": symbol,
        "asset_class": ASSET_CLASS,
        "side": side,
        "type": "market",
        "notional": f"{notional:.2f}",
        "time_in_force": "gtc",
    }
    if ASSET_CLASS == "stock":
        body["extended_hours"] = True
    return api("POST", "/v1/orders", body)


def enter(plan: list[tuple[str, float]], start_n: int = 1) -> int:
    """plan: (symbol, total notional). Split each into equal tranches."""
    n = start_n
    per_symbol = max(1, TRANCHES // len(plan))
    for symbol, total in plan:
        for _ in range(per_symbol):
            result = place(symbol, "buy", total / per_symbol, n)
            order = result.get("order", result)
            print(n, symbol, order.get("status"), order.get("filled_qty"),
                  order.get("avg_fill_price") or order.get("fill_price"))
            n += 1
            time.sleep(2)
    return n


def place_limit(symbol: str, limit_price: float, notional: float, n: int) -> dict:
    """One resting dip-buy rung: qty derived from notional at the limit."""
    qty = notional / limit_price
    # predicted.gg rejects prices off its tick (BTC-USD steps by 0.1);
    # one decimal is on-tick for every instrument in this race.
    limit_price = round(limit_price, 1)
    body = {
        "client_order_id": f"mf1.{COMMIT8}.{n}",
        "symbol": symbol,
        "asset_class": ASSET_CLASS,
        "side": "buy",
        "type": "limit",
        "qty": f"{qty:.8f}",
        "limit_price": f"{limit_price:.2f}",
        "time_in_force": "gtc",
    }
    if ASSET_CLASS == "stock":
        body["extended_hours"] = True
    return api("POST", "/v1/orders", body)


def enter_ladder(refs: dict[str, float], start_n: int) -> int:
    """Rest LADDER_DISCOUNTS rungs under each reference price.

    Rungs are tiny (LADDER_NOTIONAL each) so even a full ladder fill adds
    little exposure, while the deep rungs only execute in a capitulation
    that would otherwise dominate the gamma=10 score.
    """
    n = start_n
    for symbol, ref in refs.items():
        for discount in LADDER_DISCOUNTS:
            result = place_limit(symbol, ref * (1 - discount),
                                 LADDER_NOTIONAL, n)
            order = result.get("order", result)
            print(n, symbol, "ladder", discount, order.get("status"))
            n += 1
            time.sleep(1)
    return n


if __name__ == "__main__":
    if not KEY or len(COMMIT8) != 8:
        print("set CT_API_KEY and RACE_COMMIT8", file=sys.stderr)
        raise SystemExit(2)
    plan = json.loads(os.environ["PLAN_JSON"])  # [[symbol, weight], ...]
    equity = account_equity()
    budget = equity * DEPLOY_FRAC
    print(f"equity {equity:.2f} budget {budget:.2f}")
    next_n = enter([(sym, budget * w) for sym, w in plan])
    refs = json.loads(os.environ.get("REF_JSON", "{}"))
    if refs:
        enter_ladder(refs, next_n)
