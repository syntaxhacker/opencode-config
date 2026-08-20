# LinkedIn Automation Tools

LinkedIn connection automation patterns, element selectors, and workflows for connecting with people via company pages and profiles.

## Files

- `connect.md` — Step-by-step instructions for sending connection requests, including CSS stripping, element detection (More → Connect), dialog handling, and edge cases (rate limits, no-connect profiles, out-of-credits)
- `references/email_send_template.md` — Job application email template + send procedure (SMTP via `send_email.py`, subject format, batch-send snippet)
- `references/send_email.py` — SMTP helper to send a resume + cover letter to a recruiter (credentials from `~/.config/opencode/.env` / env vars). **Auto-logs** every send to `references/sent_email_log.csv` (timestamp, to_email, to_name, subject, sent_status, reply_status=pending) — gitignored (`*.csv`).
- `references/check_hr_replies.py` — IMAP scanner: reads `sent_email_log.csv` (if present), connects to Gmail via IMAP, searches the Inbox for replies from each HR, updates `reply_status` to `replied`, and prints a categorized table of **replied** vs **not replied**. Usage:
  ```
  python3 check_hr_replies.py --days 60            # scan + display
  python3 check_hr_replies.py --days 60 --output report.csv  # also save CSV
  python3 check_hr_replies.py --days 60 --update-log  # update sent_email_log.csv
  ```
- `references/sent_email_log.csv` — Auto-generated send log (gitignored, `*.csv`) tracking every email sent and its reply status
- `references/hr_reply_report.csv` — Auto-generated report (gitignored) of all HR outreach (replied vs pending)
