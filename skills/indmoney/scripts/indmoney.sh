#!/usr/bin/env bash
# indmoney.sh - curl wrappers for the INDmoney / INDstocks API (no browser).
#
#   export INDMONEY_TOKEN='<jwt>'        # or put it in ~/.indmoney_token
#   ./indmoney.sh token                  # show token + expiry
#   ./indmoney.sh us-portfolio | jq .    # US holdings summary
#   ./indmoney.sh us-orders | jq .       # US orders (last 50)
#   ./indmoney.sh us-portfolio-raw       # raw JSON
set -euo pipefail

US="https://apixt-us.indmoney.com"
IN="https://apixt-in.indmoney.com"
TOKEN_FILE="${INDMONEY_TOKEN_FILE:-$HOME/.indmoney_token}"
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36"

get_token() {
  if [[ -n "${INDMONEY_TOKEN:-}" ]]; then printf '%s' "$INDMONEY_TOKEN"
  elif [[ -f "$TOKEN_FILE" ]]; then tr -d '\n' < "$TOKEN_FILE"
  else echo "No token. Set INDMONEY_TOKEN or write a JWT to $TOKEN_FILE" >&2; exit 1; fi
}

api() { # api <url>
  local tok; tok="$(get_token)"
  curl -sS -m 30 "$1" \
    -H "authorization: Bearer $tok" \
    -H "origin: https://www.indmoney.com" \
    -H "referer: https://www.indmoney.com/" \
    -H "platform: web" \
    -H "content-type: application/json" \
    -H "accept: */*" \
    -A "$UA"
}

case "${1:-}" in
  token)
    tok="$(get_token)"
    py="import base64,json,sys,time;t=sys.argv[1].split('.')[1];t+='='*(-len(t)%4);p=json.loads(base64.urlsafe_b64decode(t));print('email:',p.get('email'));e=p.get('exp');print('expires:',time.strftime('%Y-%m-%d %H:%M',time.localtime(e)),'(%d min left)'%((e-time.time())//60) if e else '')"
    python3 -c "$py" "$tok"
    ;;
  us-portfolio)
    api "$US/us-stock-broker/us/portfolio/equity/summary?response_format=json" \
      | python3 -c "import json,sys;d=json.load(sys.stdin);s=d['demat_summary']['summary'];print(f\"holdings={s['holding_count']} invested=\${s['invested_value']:,.2f} value=\${s['current_value']:,.2f} pnl=\${s['pnl']:,.2f} ({s['percentage_return']:.2f}%) day=\${s['day_change']:,.2f} ({s['day_change_percentage']:.2f}%)\")"
    ;;
  us-portfolio-raw)
    api "$US/us-stock-broker/us/portfolio/equity/summary?response_format=json"
    ;;
  us-orders)
    api "$US/us-stock-broker/us/portfolio/orders/summary?page=1&limit=${2:-50}&tabId=4&filterId=${3:-1}&response_format=json" \
      | python3 -c "
import json,sys
o=json.load(sys.stdin)['data']['orders']
print(f'{len(o)} orders')
for x in o[:25]:
    print(f\"{x.get('date','')} {x.get('ind_key',''):<7} {(x.get('transaction_type') or ''):<5} {x.get('status',''):<9} qty={x.get('qty',0):<12} {x.get('order_value','')}  {(x.get('name') or '')[:30]}\")"
    ;;
  in-user)
    api "https://apixt-iw.indmoney.com/ind-investment/api/v4/user/basic/"
    ;;
  *)
    grep '^#' "$0" | sed 's/^# \{0,1\}//' | head -12
    ;;
esac
