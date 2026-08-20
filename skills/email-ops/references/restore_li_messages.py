#!/usr/bin/env python3
r"""Restore LinkedIn personal message-notification emails from Trash back to Inbox."""
import imaplib, ssl, email
from email.header import decode_header, make_header

import os

def _load_creds():
    # 1. env vars
    email_addr = os.environ.get("GMAIL_EMAIL")
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if email_addr and pw:
        return email_addr, pw.replace(" ", "")
    # 2. ~/.config/opencode/.env
    for p in [os.path.expanduser("~/.config/opencode/.env"), os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gmail_app_password")]:
        if os.path.exists(p):
            creds = {}
            with open(p) as fh:
                for line in fh:
                    line=line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k,v=line.split("=",1)
                        creds[k.strip()]=v.strip()
            email_addr = creds.get("GMAIL_EMAIL")
            pw = creds.get("GMAIL_APP_PASSWORD")
            if email_addr and pw:
                return email_addr, pw.replace(" ", "")
    raise SystemExit("ERROR: GMAIL_EMAIL/GMAIL_APP_PASSWORD not found in env or ~/.config/opencode/.env")

user, pw = _load_creds()

def dm(v):
    try: return str(make_header(decode_header(v or "")))
    except Exception: return str(v or "")

imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ssl.create_default_context())
imap.login(user, pw)
imap.select("[Gmail]/Trash", readonly=False)

st, d = imap.uid("search", None, 'HEADER From "@linkedin.com"')
base = set(d[0].split()) if st=="OK" and d and d[0] else set()
st, d = imap.uid("search", None, 'HEADER From "jobalerts-noreply"')
job = set(d[0].split()) if st=="OK" and d and d[0] else set()
nonjob = base - job

kw = ["message", "invitation", "connection", "endorsement", "viewed your profile",
      "recommended", "new follower", "mentio", "inmail", "sent you", "request"]
to_restore = []
for uid in sorted(nonjob, key=lambda x:int(x)):
    uid = uid.decode()
    st, d = imap.uid("fetch", uid, "(RFC822.HEADER)")
    if st=="OK" and d and isinstance(d[0], tuple):
        msg = email.message_from_bytes(d[0][1])
        subj = (dm(msg.get("Subject")) or "").lower()
        if any(k in subj for k in kw):
            to_restore.append(uid)

print(f"Found {len(to_restore)} LinkedIn personal-message emails in Trash.")
restored = 0
for i in range(0, len(to_restore), 100):
    batch = ",".join(to_restore[i:i+100])
    st, _ = imap.uid("MOVE", batch, "inbox")
    if st == "OK":
        restored += len(to_restore[i:i+100])

imap.close(); imap.logout()
print(f"\nRESULT: LinkedIn message emails restored to Inbox = {restored}")
