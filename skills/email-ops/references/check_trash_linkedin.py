#!/usr/bin/env python3
r"""Inspect Gmail Trash for LinkedIn-related emails (count + sample)."""
import re, imaplib, ssl, email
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

imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ssl.create_default_context())
imap.login(user, pw)
imap.select("[Gmail]/Trash", readonly=True)

def dm(v):
    try: return str(make_header(decode_header(v or "")))
    except Exception: return str(v or "")

# Count ALL trash first
_, data = imap.uid("search", None, "ALL")
all_trash = data[0].split() if data and data[0] else []
print(f"Total messages in Trash: {len(all_trash)}")

# LinkedIn from sender
queries = {
    "FROM linkedin": 'HEADER From "linkedin"',
    "SUBJECT LinkedIn": 'HEADER Subject "LinkedIn"',
    "FROM linkedin.com exact": 'HEADER From "@linkedin.com"',
}
uids = {}
for name, q in queries.items():
    try:
        st, d = imap.uid("search", None, q)
        uids[name] = set(d[0].split()) if st == "OK" and d and d[0] else set()
        print(f"  {name}: {len(uids[name])} message(s)")
    except Exception as e:
        print(f"  {name}: error {e}")

li = sorted(set.union(*uids.values()) if uids else set(), key=lambda x: int(x))
print(f"\nTotal unique LinkedIn-related in Trash: {len(li)}")

# fetch headers of up to 20 samples
if li:
    _, fd = imap.uid("fetch", ",".join(li[:20].__str__() if False else [u.decode() for u in li[:20]]),
                     "(RFC822.HEADER X-GM-LABELS)")
    # simpler: loop
    for uid in li[:15]:
        uid = uid.decode()
        st, d = imap.uid("fetch", uid, "(RFC822.HEADER)")
        if st == "OK" and d and isinstance(d[0], tuple):
            raw = d[0][1]
            msg = email.message_from_bytes(raw)
            print(f"  UID {uid}: From={dm(msg.get('From'))[:45]!r} Subject={dm(msg.get('Subject'))[:60]!r}")

imap.close(); imap.logout()
