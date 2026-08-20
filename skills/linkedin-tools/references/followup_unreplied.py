#!/usr/bin/env python3
"""
followup_unreplied.py — Send a polite follow-up to HRs who haven't replied.

Reads sent_email_log.csv, finds pending (unreplied) HRs, and sends a follow-up
email asking for an update on the application.

Usage:
  python3 followup_unreplied.py --dry-run     # preview who would be emailed
  python3 followup_unreplied.py               # send follow-ups
  python3 followup_unreplied.py --days 7      # only follow up on emails older than 7 days
"""
import os, sys, csv, re, argparse
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SEND_LOG = os.path.join(BASE_DIR, "sent_email_log.csv")
RESUME_PATH = os.path.join(BASE_DIR, "public", "rohit_jogi_resume.pdf")

HR_KEYWORDS = ["hr@", "careers@", "recruit", "talent", "hiring", "talent@"]
SKIP_EMAILS = {"candidate-care@hackerrank.com"}
SKIP_DOMAINS = ["example.com", "test.123456"]


def load_credentials():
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
    return email_addr, app_pass


def is_hr_email(email_addr, subject):
    addr = email_addr.lower()
    for skip in SKIP_EMAILS:
        if skip in addr:
            return False
    for skip in SKIP_DOMAINS:
        if skip in addr:
            return False
    lower_subj = subject.lower()
    for kw in HR_KEYWORDS:
        if kw in addr or kw in lower_subj:
            return True
    if addr.endswith(".com") and ("application" in lower_subj or "recruit" in lower_subj 
        or "opportunity" in lower_subj or "developer" in lower_subj 
        or "engineer" in lower_subj or "react" in lower_subj 
        or "python" in lower_subj or "full stack" in lower_subj or "frontend" in lower_subj):
        return True
    return False


def build_followup_subject(original_subject):
    if original_subject.startswith("Re:"):
        return "Following up - Checking on " + original_subject.replace("Re:", "").strip()
    elif original_subject.startswith("Application"):
        return "Following up: " + original_subject
    else:
        subj = "Following up - " + original_subject
        return subj[:150]


def build_followup_body(to_name, original_subject):
    role_short = original_subject[:80]
    body_lines = [
        "Hi " + to_name + ",",
        "",
        "I wanted to follow up on my email sent a couple of weeks ago regarding the",
        role_short + ".",
        "",
        "I am very interested in the opportunity and wanted to check if there has",
        "been any update on the application status. I'm still very enthusiastic",
        "about the role and would love to discuss further if there is interest.",
        "",
        "Please let me know - happy to provide any additional information.",
        "",
        "Best regards,",
        "Rohit Jogi",
        "+91-8179948668",
        "jrohit072@gmail.com",
        "github.com/syntaxhacker",
        "linkedin.com/in/rohitjogi",
    ]
    return chr(10).join(body_lines)


def send_followup(sender, password, to_addr, to_name, subject, body, dry_run=True):
    if dry_run:
        print("   [DRY RUN] Would send to " + to_addr + " - " + subject[:60])
        return False
    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = sender
        msg["To"] = str(to_addr)
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))
        if RESUME_PATH and os.path.exists(RESUME_PATH):
            part = MIMEBase("application", "octet-stream")
            with open(RESUME_PATH, "rb") as f:
                part.set_payload(f.read())
            encoders.encode_base64(part)
            fname = os.path.basename(RESUME_PATH)
            part.add_header("Content-Disposition", 'attachment; filename="%s"' % fname)
            msg.attach(part)
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender, password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print("   ERROR: Failed to send to " + to_addr + ": " + str(e))
        return False


def log_followup(to_email, to_name, subject):
    fieldnames = ["timestamp", "to_email", "to_name", "subject", "sent_status", "reply_status"]
    with open(SEND_LOG, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writerow({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "to_email": to_email,
            "to_name": to_name,
            "subject": subject,
            "sent_status": "followup_sent",
            "reply_status": "pending",
        })


def main():
    parser = argparse.ArgumentParser(description="Send follow-up emails to unreplied HRs")
    parser.add_argument("--dry-run", action="store_true", help="Preview without sending")
    parser.add_argument("--days", type=int, default=7, help="Only follow up on emails older than N days")
    args = parser.parse_args()

    if not os.path.exists(SEND_LOG):
        print("sent_email_log.csv not found. Run check_hr_replies.py first.")
        return 1

    rows = []
    with open(SEND_LOG, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    now = datetime.now(timezone.utc)
    targets = []
    for row in rows:
        if row.get("reply_status", "pending") != "pending":
            continue
        subj = row.get("subject", "")
        if not is_hr_email(row.get("to_email", ""), subj):
            continue
        # Skip if already followed up
        if row.get("sent_status") == "followup_sent":
            continue
        ts_str = row.get("timestamp", "")
        skip = False
        if ts_str:
            try:
                sent_date = datetime.fromisoformat(ts_str)
                days_diff = (now - sent_date).total_seconds() / 86400
                if days_diff < args.days:
                    skip = True
            except:
                pass
        if skip:
            continue
        targets.append(row)

    print("Total logged emails: " + str(len(rows)))
    print("HR contacts to follow up with: " + str(len(targets)) + " (sent >= " + str(args.days) + " days ago, no reply)")
    print()

    if args.dry_run:
        print("=== DRY RUN - who would be emailed ===")
    else:
        sender_email, password = load_credentials()
        if not sender_email or not password:
            print("Gmail credentials not found in .gmail_app_password")
            return 1
        print("Authenticated as " + sender_email[:3] + "***" + sender_email[-8:])
    print()

    sent_count = 0
    for row in targets:
        to_email = row["to_email"]
        to_name = row.get("to_name", "") or to_email
        to_name = to_name.strip().strip(chr(34)).strip()
        if not to_name or "@" in to_name:
            to_name = to_email.split("@")[0].replace(".", " ").title()

        original_subject = row.get("subject", "")
        followup_subject = build_followup_subject(original_subject)
        followup_body = build_followup_body(to_name, original_subject)

        print("  " + to_name + " <" + to_email + ">")
        print("     Subject: " + followup_subject[:80])

        if not args.dry_run:
            success = send_followup(sender_email, password, to_email, to_name, followup_subject, followup_body, dry_run=args.dry_run)
            if success:
                log_followup(to_email, to_name, followup_subject)
                sent_count += 1
                print("     Sent & logged")
            else:
                print("     FAILED")
        else:
            print("     [DRY RUN] Would send")
        print()

    if not args.dry_run:
        print("Sent " + str(sent_count) + " follow-up emails. All logged.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
