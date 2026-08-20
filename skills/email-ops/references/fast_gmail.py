#!/usr/bin/env python3
r"""fast_gmail.py — fast server-side search helper (per Gmail IMAP docs).
Techniques: X-GM-RAW (server-side Gmail-syntax filter), SEARCH X-GM-LABELS,
and dense sequence-range FETCH (one round trip per 1000)."""
import imaplib, ssl, re, time, os

def load_creds():
    # 1. env vars
    email_addr = os.environ.get("GMAIL_EMAIL")
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if email_addr and pw:
        return email_addr, pw.replace(" ", "")
    # 2. ~/.config/opencode/.env then legacy fallback
    for p in [os.path.expanduser("~/.config/opencode/.env"),
              os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gmail_app_password")]:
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

class Gmail:
    def __init__(self):
        self.user, self.pw = load_creds()
        self.imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ssl.create_default_context())
        self.imap.login(self.user, self.pw)

    def select(self, mailbox, readonly=True):
        name = '"%s"' % mailbox if " " in mailbox else mailbox
        return self.imap.select(name, readonly=readonly)

    def raw_search(self, query):
        """X-GM-RAW server-side search -> list of UID byte-strings.
        X-GM-RAW args with spaces MUST be quoted (imaplib won't auto-quote)."""
        q = '\"%s\"' % query if " " in query else query
        st, d = self.imap.uid("search", None, "X-GM-RAW", q)
        return d[0].split() if st == "OK" and d and d[0] else []

    def seq_search(self, query):
        """Plain SEARCH X-GM-RAW -> sequence numbers (dense, range-fetchable)."""
        q = '\"%s\"' % query if " " in query else query
        st, d = self.imap.search(None, "X-GM-RAW", q)
        return [int(x) for x in d[0].split()] if st == "OK" and d and d[0] else []

    def label_search(self, label):
        """SEARCH X-GM-LABELS <label> -> sequence numbers (bytes)."""
        st, d = self.imap.search(None, "X-GM-LABELS", label)
        return d[0].split() if st == "OK" and d and d[0] else []

    def fetch_ranges(self, seq_bytes, fields="(RFC822.HEADER X-GM-LABELS)", step=1000):
        """Fetch headers for (dense-ish) sequence numbers using start:end ranges."""
        seqs = sorted(int(s) for s in seq_bytes)
        out = {}
        i = 0
        while i < len(seqs):
            s = seqs[i]
            e = seqs[min(i + step - 1, len(seqs) - 1)]
            st, fd = self.imap.fetch(f"{s}:{e}", fields)
            if st == "OK":
                for item in fd:
                    if isinstance(item, tuple) and len(item) >= 2:
                        m = re.search(rb"\b(\d+)\s*FETCH", item[0])
                        if m:
                            out[int(m.group(1))] = item[1]
            i += step
        return out

    def close(self):
        try: self.imap.close()
        except Exception: pass
        try: self.imap.logout()
        except Exception: pass

if __name__ == "__main__":
    g = Gmail()
    print("Login OK:", g.user[:3] + "***" + g.user[-9:])
    g.select("inbox")
    t0 = time.time()
    n = g.raw_search("in:inbox newer_than:180d")
    print(f"[X-GM-RAW] in:inbox newer_than:180d -> {len(n)} msgs  ({time.time()-t0:.2f}s)")
    t0 = time.time()
    hdrs = g.fetch_ranges(n)
    print(f"[RANGE-FETCH] headers for {len(hdrs)} msgs in 1 round trip  ({time.time()-t0:.2f}s)")
    g.close()
