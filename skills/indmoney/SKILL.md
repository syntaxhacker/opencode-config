---
name: indmoney
description: Query INDmoney / INDstocks (US stocks, India F&O) from the command line without a browser, using the web session's Bearer JWT. Use when asked to read INDmoney/INDstocks holdings, US portfolio P&L, US orders, or India F&O data via API, to refresh that API token, or to build INDmoney automations. Ships a dependency-free Python client and curl wrappers.
---

# INDmoney / INDstocks API

Read US stocks and India F&O data straight from the API — **no browser needed for the calls**.
The only browser step is capturing the Bearer JWT that the web session issues.

Ship in this skill:

```
scripts/indmoney.py    # dependency-free Python client (stdlib only)
scripts/indmoney.sh    # curl wrappers
```

---

## 1. Get the token (once, ~9h validity)

Log in at <https://www.indmoney.com> (US stocks or INDstocks), open DevTools → Console:

```js
copy(document.cookie.match(/eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+/)[0])
```

Then:

```bash
echo '<paste-jwt>' > ~/.indmoney_token && chmod 600 ~/.indmoney_token
# or: export INDMONEY_TOKEN='<jwt>'
python3 scripts/indmoney.py token-info     # shows email + expiry
```

Alternative capture: DevTools → Network → any `apixt-*.indmoney.com` request →
Request Headers → copy the value after `authorization: Bearer `.

**Token facts:** JWT, `platform: web`, claims include `user_id`, `email`, `exp`
(≈9h). It is a live credential — treat it like a password.

---

## 2. Use it (fast paths)

```bash
# Python (formatted)
python3 scripts/indmoney.py us-portfolio
python3 scripts/indmoney.py us-orders --limit 50
python3 scripts/indmoney.py us-portfolio --json        # raw for jq/pipelines

# curl wrappers (prints a one-line summary)
./scripts/indmoney.sh token
./scripts/indmoney.sh us-portfolio
./scripts/indmoney.sh us-orders 50 1
./scripts/indmoney.sh us-portfolio-raw | jq '.demat_summary.summary'
```

Raw curl, if you want it inline:

```bash
TOK=$(cat ~/.indmoney_token)
curl -s "https://apixt-us.indmoney.com/us-stock-broker/us/portfolio/equity/summary?response_format=json" \
  -H "authorization: Bearer $TOK" \
  -H "origin: https://www.indmoney.com" -H "referer: https://www.indmoney.com/" \
  -H "platform: web" -H "content-type: application/json" -H "accept: */*" | jq .
```

---

## 3. Endpoints (verified)

| Key | Method | URL |
|---|---|---|
| `us-portfolio` | GET | `apixt-us.indmoney.com/us-stock-broker/us/portfolio/equity/summary?response_format=json` |
| `us-orders` | GET | `apixt-us.indmoney.com/us-stock-broker/us/portfolio/orders/summary?page=1&limit=50&tabId=4&filterId=1&response_format=json` |
| `us-account` | GET | `apixt-us.indmoney.com/us-stocks-ext/api/v3/stocks/dw/user/account/basic` |
| `us-indices` | GET | `apixt-us.indmoney.com/us-stock-broker/us/catalog/indices?segment=cash&mkt-status-required=true&require_live_feed=true` |
| `in-user` | GET | `apixt-iw.indmoney.com/ind-investment/api/v4/user/basic/` |
| `in-profile` | GET | `apixt-iw.indmoney.com/profilex-public/api/v3/userprofile/profile/` |
| `in-option-chain` | GET | `apixt-in.indmoney.com/indian-stock-broker/fno/catalog/option-chain?slug=nifty-50&greeks_required=true&response_format=json` |
| `ws-jwt` | GET | `apixt-in.indmoney.com/indian-stock-broker/auth/ws/jwt` |

**Host family** (all `*.indmoney.com`, Kong + Cloudflare):
`apixt-in` / `apixt-in-d2` (India), `apixt-us` (US), `apixt-iw` / `apixt-iw-d2` (user/profile),
`apixt-fz`, `apixt-cf` (sparklines).
Streaming feeds: `flash-feed-prices.indmoney.com:444`, `flash-feed-trades.indmoney.com:7443` (AWS Mumbai).

**Shapes**
- `us-portfolio` → `.demat_summary.summary.{current_value,invested_value,pnl,percentage_return,day_change,day_change_percentage,holding_count}` and `.demat_summary.asset_summary.scrip_details[]` (`metadata.symbol`, `holdings.{quantity,avg_price,current_value,overall_pnl,day_pnl,...}`).
- `us-orders` → `.data.orders[]` (`order_id,name,ind_key,status,product_type,date,date_epoch,qty,order_value,order_type,avg_price,transaction_type`) + `.data.filters[]`.
- `filterId`: `1 = All Orders` (also returned in `filters`).

---

## 4. Gotchas

1. **`512 Error From Shield`** = bad/expired token (their auth gateway). Byte-exact JWT required — hand-copying breaks it. Re-capture from the browser.
2. **Required headers:** `authorization`, `origin: https://www.indmoney.com`, `referer`, `platform: web`. Missing/incorrect `origin` → CORS or Shield rejection.
3. **Don't call from the page's own JS** — CORS blocks cross-subdomain `fetch` (`TypeError: Failed to fetch`). Use the token from a script instead.
4. **Token lifetime ≈9h** (`exp` claim). `token-info` shows minutes left.
5. **Values are live** — current_value changes between calls; don't cache for long.
6. **India F&O vs US** use different hosts (`apixt-in` vs `apixt-us`) but the same token and header set.
7. **Mobile app is not scriptable** without root: release build trusts user CAs only under `debug-overrides`, so mitmproxy can't decrypt it. Use the web session (this skill) instead.

---

## 5. Safety

- The JWT grants **read access to your account**; keep `~/.indmoney_token` at mode 600 and never commit it.
- These endpoints are **read-only** here. Do not add order-placement calls without explicit, deliberate intent — a wrong call trades real money.
- This is a private/undocumented API: shapes can change without notice. Fail loudly, don't guess.
