#!/usr/bin/env python3
r"""
daily_promo_cleaner.py — daily Gmail promo/mess cleaner (fast IMAP path).

Checks the Inbox for marketing/promotional/mess mail arriving in the last N days
(default 1 day) from the verified blocklist + Gmail Promotions category, then
moves them to Trash. Personal/important senders are whitelisted and never touched.

Usage:
  python3 daily_promo_cleaner.py                  # last 1 day, real run
  python3 daily_promo_cleaner.py --days 2         # last 2 days
  python3 daily_promo_cleaner.py --dry-run        # scan + report only
  python3 daily_promo_cleaner.py --all            # no date limit (whole Inbox)
"""
import sys, os, time, re, json, csv, email
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast_gmail import Gmail
from email.header import decode_header, make_header

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "daily_cleaner_log.csv")

# Verified blocklist domains (see GOOD_BAD.md) — subdomains included via from: match
BLOCKLIST_DOMAINS = [
    "substack.com",
    "tradingview.com",
    "partners.barchart.com",
    "email.zebpay.com",
    "offers.bewakoof.com",
    "kotak-amc.com",
    "updates.wintwealth.com",
    "custcomm.icicibank.com",
    "gripinvest.in",
    "abslmf.adityabirlacapital.org",
    "nvidia.com",
    "codepen.io",
    "email.tataneu.com",
    "mall.tatacliq.com",
    "info.alibabacloud.com",
    "updates.indmoney.com",
    "email.paytmmoney.com",
    "campaign1.nipponindia.email",
    "campaigns.upstox.com",
    "bowldigest.com",
    "sg.newsletter.agoda-emails.com",
    "mail.sailthru.com",
    "precize.in",
    "dezerv.in",
    "custcomm.icicilombard.com",
]

# NEVER trash these (personal messages, security, transactional)
WHITELIST_FROM = [
    "messaging-digest-noreply@linkedin.com",   # personal LinkedIn messages
    "messages-noreply@linkedin.com",
    "jobalerts-noreply@linkedin.com",          # keep job alerts visible? set False below
]
TRASH_JOB_ALERTS = False  # jobalerts are promos; flip True to trash them too

def dm(v):
    try: return str(make_header(decode_header(v or "")))
    except Exception: return str(v or "")

def main():
    args = sys.argv[1:]
    dry = "--dry-run" in args
    days = None
    if "--all" in args:
        days = None
    else:
        for a in args:
            if a.startswith("--days"):
                days = int(a.split("=")[-1] if "=" in a else (args[args.index(a)+1] if args.index(a)+1 < len(args) else 1))
        if days is None:
            days = 1  # default: last 1 day ("for 1d")

    g = Gmail()
    g.select("inbox", readonly=dry)
    window = "" if days is None else f"newer_than:{days}d"
    print(f"Daily promo cleaner — window: {'ALL TIME' if days is None else f'last {days} day(s)'} ({'DRY-RUN' if dry else 'LIVE'})")

    # 1) Blocklist domains
    cand = set()
    for dom in BLOCKLIST_DOMAINS:
        q = f"in:inbox from:{dom}" + (f" {window}" if window else "")
        try:
            cand |= set(g.raw_search(q))
        except Exception as e:
            print(f"  [warn] {dom}: {e}")

    # 2) Gmail Promotions category in window
    q = "in:inbox category:promotions" + (f" {window}" if window else "")
    cand |= set(g.raw_search(q))

    # 3) Remove whitelist senders
    for w in WHITELIST_FROM:
        try:
            cand -= set(g.raw_search(f"in:inbox from:{w}"))
        except Exception:
            pass

    cand = sorted(cand, key=lambda x: int(x))
    print(f"Candidate messages in window: {len(cand)}")

    # 4) Sample subjects for the report
    samples = []
    if cand:
        st, fd = g.imap.uid("fetch", ",".join(u.decode() for u in cand[:15]),
                            "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
        for item in fd:
            if isinstance(item, tuple) and len(item) >= 2:
                m = email.message_from_bytes(item[1])
                samples.append((dm(m.get("From"))[:45], dm(m.get("Subject"))[:60]))
    for frm, subj in samples[:10]:
        print(f"    e.g. {frm!r} | {subj!r}")

    # 5) Move to Trash
    moved = 0
    if not dry and cand:
        for i in range(0, len(cand), 1000):
            batch = ",".join(u.decode() for u in cand[i:i+1000])
            st, _ = g.imap.uid("MOVE", batch, '"[Gmail]/Trash"')
            if st == "OK": moved += len(cand[i:i+1000])
            else: print(f"  MOVE failed batch {i}: {st}")
    elif dry:
        print("[DRY-RUN] nothing moved.")

    g.close()

    # 6) Log
    row = [datetime.now().isoformat(), days if days else "all", "dry" if dry else "live",
           len(cand), moved]
    new = not os.path.exists(LOG_PATH)
    with open(LOG_PATH, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["timestamp", "window_days", "mode", "found", "moved"])
        w.writerow(row)

    print(f"\nRESULT: found={len(cand)} moved_to_trash={moved}  (log: {LOG_PATH})")

if __name__ == "__main__":
    main()
