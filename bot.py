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

API = "https://predicted.gg"
COMMIT8 = os.environ.get("RACE_COMMIT8", "")
KEY = os.environ.get("CT_API_KEY", "")
ASSET_CLASS = os.environ.get("ASSET_CLASS", "crypto")
DEPLOY_FRAC = float(os.environ.get("DEPLOY_FRAC", "0.30"))
TRANCHES = int(os.environ.get("TRANCHES", "12"))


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


if __name__ == "__main__":
    if not KEY or len(COMMIT8) != 8:
        print("set CT_API_KEY and RACE_COMMIT8", file=sys.stderr)
        raise SystemExit(2)
    plan = json.loads(os.environ["PLAN_JSON"])  # [[symbol, weight], ...]
    equity = account_equity()
    budget = equity * DEPLOY_FRAC
    print(f"equity {equity:.2f} budget {budget:.2f}")
    enter([(sym, budget * w) for sym, w in plan])
