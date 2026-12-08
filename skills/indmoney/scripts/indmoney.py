#!/usr/bin/env python3
"""indmoney.py - fast, dependency-free INDmoney / INDstocks API client.

No browser needed for the calls. Auth is a Bearer JWT the web session issues
(~9h validity). Capture it once from the browser, then this script does the rest.

Get the token (DevTools console on https://www.indmoney.com/... while logged in):
    copy(document.cookie.match(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/)[0])
then:
    echo '<paste>' > ~/.indmoney_token      # or export INDMONEY_TOKEN='<jwt>'

Usage:
    python indmoney.py us-portfolio [--json]
    python indmoney.py us-orders [--filter 1] [--limit 50] [--json]
    python indmoney.py us-account
    python indmoney.py token-info

Stdlib only - runs anywhere with python3.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

TOKEN_FILE = Path(os.environ.get("INDMONEY_TOKEN_FILE", str(Path.home() / ".indmoney_token")))
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36")

US = "https://apixt-us.indmoney.com"
IN = "https://apixt-in.indmoney.com"
IW = "https://apixt-iw.indmoney.com"

ENDPOINTS = {
    "us-portfolio": f"{US}/us-stock-broker/us/portfolio/equity/summary?response_format=json",
    "us-orders": f"{US}/us-stock-broker/us/portfolio/orders/summary?page={{page}}&limit={{limit}}&tabId=4&filterId={{filter}}&response_format=json",
    "us-account": f"{US}/us-stocks-ext/api/v3/stocks/dw/user/account/basic",
    "in-user": f"{IW}/ind-investment/api/v4/user/basic/",
    "in-option-chain": f"{IN}/indian-stock-broker/fno/catalog/option-chain?slug=nifty-50&greeks_required=true&response_format=json",
}


# --- auth ------------------------------------------------------------------

def token() -> str:
    t = os.environ.get("INDMONEY_TOKEN", "").strip()
    if not t and TOKEN_FILE.exists():
        t = TOKEN_FILE.read_text().strip()
    if not t:
        sys.exit(f"No token. Save a JWT to {TOKEN_FILE} or export INDMONEY_TOKEN.\n"
                 "  DevTools console: copy(document.cookie.match(/eyJ[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+/)[0])")
    return t


def jwt_payload(t: str) -> dict:
    try:
        p = t.split(".")[1]
        p += "=" * (-len(p) % 4)
        return json.loads(base64.urlsafe_b64decode(p))
    except Exception:
        return {}


# --- http ------------------------------------------------------------------

def call(url: str, tok: str | None = None, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, headers={
        "authorization": f"Bearer {tok or token()}",
        "origin": "https://www.indmoney.com",
        "referer": "https://www.indmoney.com/",
        "platform": "web",
        "content-type": "application/json",
        "accept": "*/*",
        "user-agent": UA,
    })
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:200]
            if e.code in (429, 500, 502, 503, 512) and attempt < 2:
                time.sleep(1.5 * (attempt + 1))
                continue
            # 512 == their "Shield": almost always a bad/expired token
            sys.exit(f"HTTP {e.code}: {body}\n"
                     + ("  -> token rejected by Shield. Refresh it from the browser." if e.code == 512 else ""))
    raise SystemExit("request failed")


# --- commands --------------------------------------------------------------

def cmd_us_portfolio(args):
    d = call(ENDPOINTS["us-portfolio"])
    if args.json:
        print(json.dumps(d, indent=2))
        return
    s = d["demat_summary"]["summary"]
    print("=== US PORTFOLIO ===")
    print(f"  holdings      : {s['holding_count']}")
    print(f"  invested      : ${s['invested_value']:,.2f}")
    print(f"  current value : ${s['current_value']:,.2f}")
    print(f"  overall P&L   : ${s['pnl']:,.2f} ({s['percentage_return']:.2f}%)")
    print(f"  day change    : ${s['day_change']:,.2f} ({s['day_change_percentage']:.2f}%)")

    rows = []
    for x in d["demat_summary"]["asset_summary"]["scrip_details"]:
        m, h = x["metadata"], x["holdings"]
        if h["quantity"] <= 0:
            continue
        rows.append((m["symbol"], h["quantity"], h["avg_price"], m["live_price"],
                     h["current_value"], h["overall_pnl"], h["overall_pnl_percentage"],
                     h["day_pnl"], h["day_pnl_percentage"]))
    rows.sort(key=lambda r: -r[4])
    print(f"\n{'SYM':<7}{'qty':>9}{'avg$':>9}{'now$':>9}{'value$':>10}{'P&L$':>10}{'P&L%':>8}{'day%':>7}")
    for r in rows[:args.limit or 15]:
        print(f"{r[0]:<7}{r[1]:>9.4f}{r[2]:>9.2f}{r[3]:>9.2f}{r[4]:>10.2f}{r[5]:>10.2f}{r[6]:>8.1f}{r[8]:>7.1f}")
    if len(rows) > (args.limit or 15):
        print(f"... {len(rows)} holdings total")


def cmd_us_orders(args):
    url = ENDPOINTS["us-orders"].format(page=1, limit=args.limit, filter=args.filter)
    d = call(url)
    if args.json:
        print(json.dumps(d, indent=2))
        return
    orders = d["data"]["orders"]
    print(f"=== US ORDERS (filter {args.filter}, {len(orders)} shown) ===")
    print(f"{'date':<10}{'SYM':<7}{'side':>5}{'status':<9}{'qty':>12}{'value':>11}  {'name'}")
    for o in orders:
        side = (o.get("transaction_type") or "").upper()[:4]
        print(f"{o.get('date',''):<10}{o.get('ind_key',''):<7}{side:>5}{o.get('status',''):<9}"
              f"{o.get('qty',0):>12.4f}{str(o.get('order_value','')):>11}  {(o.get('name') or '')[:32]}")
    fl = ", ".join(f"{f['value']}={f['ui_value']}" for f in d["data"].get("filters", []))
    if fl:
        print(f"\nfilters: {fl}")


def cmd_us_account(args):
    d = call(ENDPOINTS["us-account"])
    print(json.dumps(d, indent=2) if args.json else json.dumps(d, indent=2)[:1200])


def cmd_token_info(args):
    t = token()
    p = jwt_payload(t)
    exp = p.get("exp")
    print(f"token file : {TOKEN_FILE}")
    print(f"length     : {len(t)}")
    print(f"email      : {p.get('email')}")
    print(f"user_id    : {p.get('user_id')}")
    if exp:
        left = exp - time.time()
        print(f"expires    : {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(exp))} "
              f"({'valid ' + str(int(left//60)) + ' min' if left > 0 else 'EXPIRED'})")


def main():
    ap = argparse.ArgumentParser(description="INDmoney / INDstocks API client")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("us-portfolio"); p.add_argument("--json", action="store_true")
    p.add_argument("--limit", type=int, default=15); p.set_defaults(fn=cmd_us_portfolio)

    p = sub.add_parser("us-orders"); p.add_argument("--json", action="store_true")
    p.add_argument("--limit", type=int, default=50); p.add_argument("--filter", default="1")
    p.set_defaults(fn=cmd_us_orders)

    p = sub.add_parser("us-account"); p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_us_account)

    p = sub.add_parser("token-info"); p.set_defaults(fn=cmd_token_info)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
