#!/usr/bin/env python3
"""
check_hr_replies.py — Scan Gmail Sent Mail for HR emails without replies.

Usage:
  python3 check_hr_replies.py                    # scan last 60 days
  python3 check_hr_replies.py --days 30          # custom lookback window
  python3 check_hr_replies.py --output results.csv  # also save to CSV
  python3 check_hr_replies.py --update-log       # update sent_email_log.csv reply_status
"""
import os, sys, csv, email, re, imaplib, argparse
from email.header import decode_header, make_header
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def load_credentials():
    # env first, then ~/.config/opencode/.env, then legacy .gmail_app_password
    email_addr = os.environ.get("GMAIL_EMAIL")
    app_pass = os.environ.get("GMAIL_APP_PASSWORD")
    if email_addr and app_pass:
        return email_addr, app_pass
    for cand in [os.path.expanduser("~/.config/opencode/.env"), os.path.join(BASE_DIR, ".gmail_app_password")]:
        if os.path.exists(cand):
            creds = {}
            with open(cand) as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        k, v = line.split("=", 1)
                        creds[k.strip()] = v.strip()
            email_addr = creds.get("GMAIL_EMAIL") or email_addr
            app_pass = creds.get("GMAIL_APP_PASSWORD") or app_pass
            if email_addr and app_pass:
                return email_addr, app_pass
    if not email_addr:
        email_addr = input("Gmail address: ").strip()
    if not app_pass:
        import getpass
        app_pass = getpass.getpass("App password: ").strip()
    return email_addr, app_pass


def fetch_sent_recipients(mail, days):
    """Return list of {to_email, to_name, subject} from Sent Mail."""
    mail.select('"[Gmail]/Sent Mail"')
    date_str = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
    status, msg_ids = mail.search(None, f'SINCE "{date_str}"')
    ids = [n for n in msg_ids[0].split() if n]

    emails = []
    batch = 50
    for i in range(0, len(ids), batch):
        chunk = ids[i:i+batch]
        status, data = mail.fetch(b",".join(chunk), "(RFC822.HEADER)")
        for part in data:
            if isinstance(part, tuple):
                try:
                    msg = email.message_from_bytes(part[1])
                    to_hdr = msg.get("To", "")
                    subj = msg.get("Subject", "")
                    try:
                        to_str = str(make_header(decode_header(to_hdr)))
                    except:
                        to_str = to_hdr
                    try:
                        subj_str = str(make_header(decode_header(subj)))
                    except:
                        subj_str = subj
                    addrs = re.findall(
                        r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", to_str
                    )
                    for a in addrs:
                        a_low = a.lower()
                        # skip self and test addresses
                        if any(s in a_low for s in ["rohit072", "rohitjogi", "example.com", "test.123"]):
                            continue
                        name = to_str.replace(f"<{a}>", "").strip().strip(",")
                        if not name:
                            name = a
                        emails.append({
                            "to_email": a_low,
                            "to_name": name,
                            "subject": subj_str,
                        })
                except:
                    pass
    return emails


def check_inbox_replies(mail, hr_email_set, days):
    """Return set of HR emails that have replied, plus details."""
    mail.select("INBOX")
    date_str = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
    status, msg_ids = mail.search(None, f'SINCE "{date_str}"')
    ids = [n for n in msg_ids[0].split() if n]

    replied = set()
    reply_details = {}
    batch = 50
    for i in range(0, len(ids), batch):
        chunk = ids[i:i+batch]
        status, data = mail.fetch(b",".join(chunk), "(RFC822.HEADER)")
        for part in data:
            if isinstance(part, tuple):
                try:
                    msg = email.message_from_bytes(part[1])
                    frm = str(make_header(decode_header(msg.get("From", ""))))
                    subj = str(make_header(decode_header(msg.get("Subject", ""))))
                    addr_match = re.search(
                        r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", frm
                    )
                    if addr_match:
                        sender = addr_match.group(1).lower()
                        if sender in hr_email_set:
                            replied.add(sender)
                            if "<" in frm:
                                name = frm.split("<")[0].strip()
                            else:
                                name = frm
                            reply_details[sender] = {
                                "from_name": name,
                                "subject": subj[:120],
                            }
                except:
                    pass
    return replied, reply_details


def update_sent_log(replied_set):
    """Update sent_email_log.csv reply_status column."""
    log_path = os.path.join(BASE_DIR, "sent_email_log.csv")
    if not os.path.exists(log_path):
        return
    rows = []
    with open(log_path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row["to_email"] in replied_set:
            row["reply_status"] = "replied"
    fieldnames = ["timestamp", "to_email", "to_name", "subject", "sent_status", "reply_status"]
    with open(log_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Find HR emails sent but not replied to.")
    parser.add_argument("--days", type=int, default=60, help="Lookback window in days (default: 60)")
    parser.add_argument("--output", type=str, help="Also save results to this CSV path")
    parser.add_argument("--update-log", action="store_true", help="Update sent_email_log.csv reply_status column")
    args = parser.parse_args()

    email_addr, app_pass = load_credentials()

    mail = imaplib.IMAP4_SSL("imap.gmail.com", 993)
    mail.login(email_addr, app_pass)
    print(f"✅ Logged in as {email_addr[:3]}***{email_addr[-8:]}")

    print(f"📬 Fetching sent emails (last {args.days} days)...")
    sent = fetch_sent_recipients(mail, args.days)
    print(f"   Found {len(sent)} individual sends to {len(set(e['to_email'] for e in sent))} unique addresses")

    # Build unique HR email map
    hr_emails = {}
    for e in sent:
        if e["to_email"] not in hr_emails:
            hr_emails[e["to_email"]] = {
                "to_name": e["to_name"],
                "subject": e["subject"],
            }

    print(f"📥 Checking Inbox ({args.days} days) for replies...")
    replied, reply_details = check_inbox_replies(mail, set(hr_emails.keys()), args.days)
    print(f"   {len(replied)} have replied, {len(hr_emails) - len(replied)} have NOT replied")

    mail.close()
    mail.logout()

    unreplied = {k: v for k, v in hr_emails.items() if k not in replied}

    print(f"\n{'='*70}")
    print(f"  HR EMAIL OUTREACH — REPLY STATUS (last {args.days} days)")
    print(f"{'='*70}")

    print(f"\n✅ HRs who REPLIED ({len(replied)}):")
    for hr in sorted(replied):
        d = reply_details.get(hr, {})
        name = d.get("from_name", hr)
        subj = d.get("subject", "")
        print(f"   👤 {name}")
        print(f"      📧 {hr}")
        print(f"      📝 {subj}")
        print()

    print(f"\n❌ HRs who have NOT REPLIED ({len(unreplied)}):")
    for hr in sorted(unreplied):
        info = hr_emails[hr]
        print(f"   👤 {info['to_name']}")
        print(f"      📧 {hr}")
        print(f"      📝 Last sent: {info['subject'][:70]}")
        print()

    # Optionally save to CSV
    if args.output:
        with open(args.output, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["reply_status", "to_email", "to_name", "subject", "reply_subject"])
            for hr in sorted(replied):
                d = reply_details.get(hr, {})
                w.writerow(["replied", hr, d.get("from_name", ""), hr_emails[hr]["subject"][:100], d.get("subject", "")[:100]])
            for hr in sorted(unreplied):
                w.writerow(["pending", hr, hr_emails[hr]["to_name"], hr_emails[hr]["subject"][:100], ""])
        print(f"📄 Results saved to {args.output}")

    # Optionally update the send log
    if args.update_log:
        update_sent_log(replied)
        print("📝 Updated sent_email_log.csv reply_status column")

    return 0

if __name__ == "__main__":
    sys.exit(main())
