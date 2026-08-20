import os
import sys
import csv
import smtplib
import mimetypes
from datetime import datetime, timezone
from email.message import EmailMessage
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders

GMAIL_SMTP = "smtp.gmail.com"
GMAIL_PORT = 587
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESUME_PATH = os.path.join(BASE_DIR, "public", "rohit_jogi_resume.pdf")
DEFAULT_SUBJECT = "Application for Software Engineering Position"
DEFAULT_BODY = """Hi,

I'm Rohit Jogi, a Senior Full Stack Developer with 5+ years of experience building scalable web applications using React, Node.js, Python, and cloud infrastructure on AWS.

I'm reaching out regarding software engineering opportunities at your organization. My background includes leading frontend architecture, building RESTful APIs, and managing cloud deployments.

Please find my resume attached. I'd welcome the chance to discuss how my experience aligns with your team's needs.

Best regards,
Rohit Jogi
+91-8179948668
jrohit072@gmail.com
github.com/syntaxhacker
linkedin.com/in/rohitjogi"""

# ---------------------------------------------------------------------------
# Send-log CSV — tracks every email sent so we can detect HR replies later.
# Columns: timestamp,to_email,to_name,subject,sent_status,reply_status
# reply_status starts as "pending" and is updated to "replied" by
# check_hr_replies.py when a reply thread is detected via IMAP.
# ---------------------------------------------------------------------------
SEND_LOG_CSV = os.path.join(BASE_DIR, "sent_email_log.csv")
SEND_LOG_FIELDS = ["timestamp", "to_email", "to_name", "subject", "sent_status", "reply_status"]


def log_send(to_email, to_name, subject, status="sent"):
    """Append a row to the send-log CSV (creates header if new)."""
    exists = os.path.exists(SEND_LOG_CSV)
    with open(SEND_LOG_CSV, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SEND_LOG_FIELDS)
        if not exists:
            w.writeheader()
        w.writerow({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "to_email": to_email,
            "to_name": to_name,
            "subject": subject,
            "sent_status": status,
            "reply_status": "pending",
        })


def load_sent_log():
    """Return list of dict rows from the send-log CSV (empty if missing)."""
    if not os.path.exists(SEND_LOG_CSV):
        return []
    with open(SEND_LOG_CSV, newline="") as f:
        return list(csv.DictReader(f))


def get_credentials():
    email = os.environ.get("GMAIL_EMAIL") or os.environ.get("EMAIL")
    password = os.environ.get("GMAIL_APP_PASSWORD") or os.environ.get("APP_PASSWORD")
    if not email or not password:
        for cred_file in [os.path.expanduser("~/.config/opencode/.env"),
                          os.path.join(BASE_DIR, ".gmail_app_password")]:
            if os.path.exists(cred_file):
                with open(cred_file) as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if "=" in line:
                            k, v = line.split("=", 1)
                            if k.strip() == "GMAIL_EMAIL" and not email:
                                email = v.strip()
                            elif k.strip() == "GMAIL_APP_PASSWORD" and not password:
                                password = v.strip()
                if email and password:
                    break
    if not email:
        email = input("Enter your Gmail address: ").strip()
    if not password:
        import getpass
        password = getpass.getpass("Enter your Gmail App Password: ").strip()
    return email, password

def compose_message(to_email, subject, body, resume_path, sender=None):
    msg = MIMEMultipart("alternative")
    msg["From"] = sender
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    if resume_path and os.path.exists(resume_path):
        part = MIMEBase("application", "octet-stream")
        with open(resume_path, "rb") as f:
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(resume_path)}"')
        msg.attach(part)
    return msg

def send_email(sender, password, to_email, subject, body, resume_path=None):
    msg = compose_message(to_email, subject, body, resume_path, sender)
    msg["From"] = sender

    server = smtplib.SMTP(GMAIL_SMTP, GMAIL_PORT)
    server.starttls()
    server.login(sender, password)
    server.send_message(msg)
    server.quit()
    return True

if __name__ == "__main__":
    to = sys.argv[1] if len(sys.argv) > 1 else None
    subject = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_SUBJECT
    body = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_BODY

    if not to:
        to = input("Recipient email: ").strip()

    sender_email, password = get_credentials()

    # Extract name from To if it's in "Name <email>" format
    import re as _re
    name_match = _re.match(r'^(.*?)\s*<', to)
    to_name = name_match.group(1).strip() if name_match else to
    addr_match = _re.search(r'<([^>]+)>', to)
    to_addr = addr_match.group(1) if addr_match else to

    print(f"Sending to {to_addr}...")
    try:
        send_email(sender_email, password, to_addr, subject, body, RESUME_PATH)
        log_send(to_addr, to_name, subject, status="sent")
        print(f"✅ Done. Logged to {SEND_LOG_CSV}")
    except Exception as e:
        log_send(to_addr, to_name, subject, status=f"failed: {e}")
        print(f"❌ Failed: {e}")
