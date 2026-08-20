#!/usr/bin/env python3
r"""
Gmail cleanup script.

Connects to Gmail via IMAP (SSL), scans the Inbox for marketing / promotional /
mess emails (newsletters, promotions, social notifications, spam-like senders),
and moves them to Trash using a batch RFC822.HEADER fetch approach.

Because the Inbox can be huge, candidate messages are first narrowed down with
server-side IMAP/X-GM-RAW searches (by Gmail category labels and the
List-Unsubscribe header).  Only those candidates have their headers batch-fetched
(RFC822.HEADER + X-GM-LABELS) for final classification, keeping round-trips low.

Credentials are read from a KEY=VALUE file.
Report: count of emails moved to Trash.
"""

import os
import sys
import re
import imaplib
import email
import ssl
from email.header import decode_header, make_header

# ---------------------------------------------------------------------------
# Configuration — credentials from ~/.config/opencode/.env or env vars
# ---------------------------------------------------------------------------
CRED_PATH = os.path.expanduser("~/.config/opencode/.env")  # primary; legacy .gmail_app_password checked as fallback
LEGACY_CRED_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gmail_app_password")
IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993

FETCH_BATCH = 500      # messages per RFC822.HEADER fetch round-trip
TRASH_BATCH = 1000     # messages per MOVE round-trip
TRASH_MAILBOX = "[Gmail]/Trash"

# Gmail category labels that mark a message as "mess".
MESS_CATEGORY_LABELS = {
    "promotions",
    "social",
    "updates",
    "forums",
}

# Strong keyword signals (case-insensitive).
SUBJECT_KEYWORDS = re.compile(
    r"newsletter|digest|promo|promotion|sale|discount|offer|deal|"
    r"unsubscribe|marketing|spam|advertisement|limited time|"
    r"exclusive offer|just in|new arrival|flash sale|clearance",
    re.IGNORECASE,
)
SENDER_KEYWORDS = re.compile(
    r"noreply|no-?reply|mailing|newsletter|digest|notify|"
    r"notification|marketing|alerts?\b|news@|promo|sponsored",
    re.IGNORECASE,
)
MESSY_SENDER_DOMAINS = {
    "mailchimp.com", "sendgrid.net", "sendinblue.com", "mailerlite.com",
    "constantcontact.com", "campaignmonitor.com", "aweber.com", "getresponse.com",
    "mailgun.info", "postmark.net", "ses", "amazonaws.com", "klaviyo.com",
    "hubspot.com", "activetracking.com", "doubleoptin.com",
}


# ---------------------------------------------------------------------------
# Credential loading — env first, then ~/.config/opencode/.env, then legacy file
# ---------------------------------------------------------------------------
def load_credentials(path=None):
    # 1. env vars
    email_addr = os.environ.get("GMAIL_EMAIL")
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if email_addr and pw:
        return {"GMAIL_EMAIL": email_addr, "GMAIL_APP_PASSWORD": pw}
    # 2. file candidates
    candidates = [path or CRED_PATH, LEGACY_CRED_PATH]
    for p in candidates:
        if p and os.path.exists(p):
            creds = {}
            with open(p, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if "=" in line:
                        key, val = line.split("=", 1)
                        creds[key.strip()] = val.strip()
            if creds.get("GMAIL_EMAIL") and creds.get("GMAIL_APP_PASSWORD"):
                return creds
    return {}


# ---------------------------------------------------------------------------
# Header decoding helpers
# ---------------------------------------------------------------------------
def decode_mime(value):
    if value is None:
        return ""
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return str(value)


def extract_addresses(header_value):
    if not header_value:
        return []
    names = email.utils.getaddresses([header_value])
    return [addr.lower() for _, addr in names if addr]


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------
def is_mess_email(msg):
    """Decide whether a parsed email is a marketing/promotional/mess email."""
    gm_labels_raw = msg.get("X-GM-LABELS", "")
    gm_labels = set()
    if gm_labels_raw:
        for tok in gm_labels_raw.split():
            gm_labels.add(tok.strip('"').lower())

    has_list_unsubscribe = bool(msg.get("List-Unsubscribe", ""))

    subject = decode_mime(msg.get("Subject", "")) or ""
    from_header = decode_mime(msg.get("From", "")) or ""
    from_addrs = extract_addresses(msg.get("From", ""))

    subject_match = bool(SUBJECT_KEYWORDS.search(subject))
    sender_match = bool(SENDER_KEYWORDS.search(from_header))

    messy_domain = any(
        (a.split("@")[-1] if "@" in a else "") in MESSY_SENDER_DOMAINS
        for a in from_addrs
    )

    cat_labels = MESS_CATEGORY_LABELS & gm_labels

    # 1) Gmail says it is a mess category.
    if cat_labels:
        return True
    # 2) Newsletter list-unsubscribe header.
    if has_list_unsubscribe:
        return True
    # 3) Known bulk marketing domain.
    if messy_domain:
        return True
    # 4) Subject + sender keyword combo.
    if subject_match and (sender_match or messy_domain):
        return True
    return False


# ---------------------------------------------------------------------------
# IMAP helpers
# ---------------------------------------------------------------------------
def chunk(seq, size):
    for start in range(0, len(seq), size):
        yield seq[start:start + size]


def uids_from_response(resp):
    """Pull the first whitespace-separated byte string from a SEARCH response."""
    if not resp or not resp[0]:
        return []
    return resp[0].split()


def search_uids(imap, query):
    """Run a SEARCH (or X-GM-RAW) and return a set of uid strings."""
    if isinstance(query, str) and query.startswith("X-GM-RAW"):
        # X-GM-RAW search
        raw = query[len("X-GM-RAW"):]
        status, data = imap.uid("search", None, "X-GM-RAW", raw)
    else:
        # standard SEARCH criteria
        status, data = imap.uid("search", None, query)
    if status != "OK" or not data or not data[0]:
        return set()
    return set(uids_from_response(data))


def fetch_headers_batch(imap, uid_list):
    """Batch-fetch RFC822.HEADER + X-GM-LABELS for UIDs. Return uid->bytes map."""
    result = {}
    uid_strs = [u.decode() if isinstance(u, bytes) else u for u in uid_list]
    for batch in chunk(uid_strs, FETCH_BATCH):
        uid_set = ",".join(batch)
        status, data = imap.uid("fetch", uid_set, "(RFC822.HEADER X-GM-LABELS)")
        if status != "OK":
            continue
        for item in data:
            if isinstance(item, tuple) and len(item) >= 2:
                meta, header_bytes = item[0], item[1]
                m = re.search(rb"\b(\d+)\s*(?:\s|\()", meta)
                if m:
                    uid = m.group(1).decode()
                    result.setdefault(uid, header_bytes)
    return result


def parse_header(raw_header):
    if raw_header is None:
        return None
    text = raw_header.decode("utf-8", errors="replace")
    return email.message_from_string(text)


def trash_uids(imap, uid_strs):
    """Move messages to Gmail Trash via UID MOVE."""
    moved = 0
    for batch in chunk(list(uid_strs), TRASH_BATCH):
        uid_set = ",".join(b for b in batch)
        status, _ = imap.uid("MOVE", uid_set, TRASH_MAILBOX)
        if status == "OK":
            moved += len(batch)
        else:
            # Fallback: flag + expunge
            s2, _ = imap.uid("STORE", uid_set, "+FLAGS", r"(\Deleted)")
            if s2 == "OK":
                imap.expunge()
                moved += len(batch)
    return moved


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    dry_run = "--dry-run" in sys.argv

    creds = load_credentials(CRED_PATH)
    username = creds.get("GMAIL_EMAIL", "")
    password = creds.get("GMAIL_APP_PASSWORD", "").replace(" ", "")
    if not username or not password:
        print("ERROR: credentials missing", file=sys.stderr)
        sys.exit(1)

    print(f"Connecting to {IMAP_HOST}:{IMAP_PORT} as {username} ...")
    ctx = ssl.create_default_context()
    imap = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT, ssl_context=ctx)

    try:
        imap.login(username, password)
        print("Login OK.")
        imap.select("inbox", readonly=dry_run)
        print("Inbox selected.")

        # 1) Narrow candidates with server-side searches.
        print("Narrowing candidates with server-side searches ...")
        candidate_sets = []

        # Gmail category searches (X-GM-RAW).
        for cat in ("promotions", "social", "updates", "forums"):
            try:
                uids = search_uids(imap, f"X-GM-RAW in:inbox category:{cat}")
                print(f"  category:{cat:<10} -> {len(uids)} message(s)")
                candidate_sets.append(uids)
            except Exception as e:
                print(f"  [warn] category:{cat} search failed: {e}")

        # List-Unsubscribe header (newsletters that may be uncategorized).
        try:
            uids = search_uids(imap, 'HEADER List-Unsubscribe ""')
            print(f"  List-Unsubscribe header -> {len(uids)} message(s)")
            candidate_sets.append(uids)
        except Exception as e:
            print(f"  [warn] List-Unsubscribe search failed: {e}")

        # Subject keyword search (catch bulk senders not auto-categorized).
        try:
            uids = search_uids(
                imap, 'HEADER Subject "unsubscribe newsletter promo sale discount offer deal digest"'
            )
            print(f"  subject-keyword search  -> {len(uids)} message(s)")
            candidate_sets.append(uids)
        except Exception as e:
            print(f"  [warn] subject search failed: {e}")

        candidates = set()
        for s in candidate_sets:
            candidates |= s
        candidates = sorted(candidates, key=lambda x: int(x))
        print(f"\nTotal unique candidates: {len(candidates)}")

        if not candidates:
            print("No candidate messages. Done.")
            imap.close()
            imap.logout()
            print("\nRESULT: emails moved to Trash = 0")
            return

        # 2) Batch-fetch headers for final classification.
        print(f"Batch-fetching headers (RFC822.HEADER + X-GM-LABELS) "
              f"in groups of {FETCH_BATCH} ...")
        header_map = fetch_headers_batch(imap, candidates)
        print(f"Headers received for {len(header_map)} message(s).")

        # 3) Classify.
        trash = []
        keep = []
        samples = []
        for uid in candidates:
            raw = header_map.get(uid)
            msg = parse_header(raw)
            if msg is None:
                keep.append(uid)
                continue
            if is_mess_email(msg):
                trash.append(uid)
                if len(samples) < 20:
                    samples.append((
                        uid,
                        decode_mime(msg.get("From", ""))[:70],
                        decode_mime(msg.get("Subject", ""))[:70],
                        ",".join(sorted(
                            MESS_CATEGORY_LABELS & set(
                                t.strip('"').lower()
                                for t in msg.get("X-GM-LABELS", "").split()
                            )
                        ))[:40],
                    ))
            else:
                keep.append(uid)

        print(f"\nClassification: {len(trash)} mess, {len(keep)} keep.")

        print("\nSample messages flagged for Trash:")
        for uid, frm, subj, cat in samples:
            print(f"  UID {uid}: [cat={cat or '-'}] {frm!r} | {subj!r}")

        # 4) Act.
        if dry_run:
            print("\n[DRY-RUN] No messages were moved. Re-run without --dry-run to trash.")
            imap.close()
            imap.logout()
            print(f"\nWould-move-to-Trash count: {len(trash)}")
            return

        if trash:
            print(f"\nMoving {len(trash)} message(s) to Trash ...")
            moved = trash_uids(imap, trash)
            print(f"Moved {moved} message(s) to Trash.")

        imap.close()
        imap.logout()
        print("\nDone.")
        print(f"RESULT: emails moved to Trash = {len(trash)}")

    except imaplib.IMAP4.error as e:
        print(f"IMAP error: {e}", file=sys.stderr)
        try:
            imap.close()
        except Exception:
            pass
        try:
            imap.logout()
        except Exception:
            pass
        sys.exit(2)
    except Exception as e:
        import traceback
        traceback.print_exc()
        try:
            imap.close()
        except Exception:
            pass
        try:
            imap.logout()
        except Exception:
            pass
        sys.exit(3)


if __name__ == "__main__":
    main()
