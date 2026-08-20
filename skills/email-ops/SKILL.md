---
name: email-ops
description: Evidence-first mailbox triage, drafting, send verification, and sent-mail-safe follow-up workflow for ECC. Use when the user wants to organize email, draft or send through the real mail surface, or prove what landed in Sent.
origin: ECC
---

# Email Ops

Use this when the real task is mailbox work: triage, drafting, replying, sending, or proving a message landed in Sent.

This is not a generic writing skill. It is an operator workflow around the actual mail surface.

## Workspace & Connection

Load `details.txt` in this same directory for the user's personal/env-like details: contact signature, correct vs legacy values, resume path, and credentials file location. The skill body below stays generic.

Default sender account, SMTP/IMAP servers, the send helper, and how to obtain a Gmail app password are covered in this workflow. If multiple accounts exist, resolve which one to use per message.

- **Send (SMTP):** smtp.gmail.com:587, STARTTLS. Attach the resume from the path in `details.txt`.
- **Read / verify (IMAP):** imap.gmail.com (SSL). Gmail sent folder is `"[Gmail]/Sent Mail"`.
- **Credentials:** `GMAIL_EMAIL` / `GMAIL_APP_PASSWORD` from `~/.config/opencode/.env` (gitignored, chmod 600) or exported env vars. See `details.txt` for path. Never commit credentials or `.gmail_app_password` legacy files (gitignored).
- **Generating an App Password** (needed for SMTP/IMAP when 2-Step Verification is on):
  1. 2-Step Verification must be ON for the Google account.
  2. Open in the logged-in browser: https://myaccount.google.com/apppasswords
  3. If re-prompted for the Google account password, enter it (often manual).
  4. Click "Create" (name it, e.g. smtp-email-ops).
  5. Copy the generated 16-char code (e.g. `abcd efgh ijkl mnop`).
  6. Save to `~/.config/opencode/.env` as `GMAIL_APP_PASSWORD=<code>` (chmod 600) and reuse.
- **Rules:** Use Python IMAP/SMTP for all Gmail ops. Do NOT use Chrome DevTools browser automation for Gmail unless explicitly asked.

## Cleanup Scripts (`references/`)

Reusable Gmail maintenance scripts live in this skill's `references/` dir. All
read `GMAIL_EMAIL` / `GMAIL_APP_PASSWORD` from `~/.config/opencode/.env` (or env vars;
legacy `references/.gmail_app_password` still checked as fallback, gitignored). Examples:

- `gmail_cleanup.py` — bulk archive/trash sweep by query (use `--dry-run` for preview)
- `daily_promo_cleaner.py` — archive low-signal promotions daily (logs to
  `daily_cleaner_log.csv` next to the script, gitignored)
- `fast_gmail.py` — minimal IMAP helper used by the others
- LinkedIn triage: `check_li_messages.py`, `check_trash_linkedin.py`,
  `restore_li_messages.py`
- `GOOD_BAD.md` / `promotions_segregation.md` — run notes and domain lists

Run with `python3 <script>` from `references/`; scripts that write reports/logs
create them next to the script (CSV logs are gitignored).

## Skill Stack

Pull these ECC-native skills into the workflow when relevant:

- `brand-voice` before drafting anything user-facing
- `investor-outreach` for investor, partner, or sponsor-facing mail
- `customer-billing-ops` when the thread is a billing/support incident rather than generic correspondence
- `knowledge-ops` when the message or thread should be captured into durable context afterward
- `research-ops` when a reply depends on fresh external facts

## When to Use

- user asks to triage inbox or archive low-signal mail
- user wants a draft, reply, or new outbound email
- user wants to know whether a mail was already sent
- the user wants proof of which account, thread, or Sent entry was used

## Guardrails

- draft first unless the user clearly asked for a live send
- never claim a message was sent without a real Sent-folder or client-side confirmation
- do not switch sender accounts casually; choose the account that matches the project and recipient
- do not delete uncertain business mail during cleanup
- if the task is really DM or iMessage work, hand off to `messages-ops`

## Workflow

### 1. Resolve the exact surface

Before acting, settle:

- which mailbox account
- which thread or recipient
- whether the task is triage, draft, reply, or send
- whether the user wants draft-only or live send

### 2. Read the thread before composing

If replying:

- read the existing thread
- identify the last outbound touch
- identify any commitments, deadlines, or unanswered questions

If creating a new outbound:

- identify warmth level
- select the correct channel and sender account
- pull `brand-voice` before drafting

### 3. Draft, then verify

For draft-only work:

- produce the final copy
- state sender, recipient, subject, and purpose

For live-send work:

- verify the exact final body first
- send through the chosen mail surface
- confirm the message landed in Sent or the equivalent sent-copy store

### 4. Report exact state

Use exact status words:

- drafted
- approval-pending
- sent
- blocked
- awaiting verification

If the send surface is blocked, preserve the draft and report the exact blocker instead of improvising a second transport without saying so.

## Output Format

```text
MAIL SURFACE
- account
- thread / recipient
- requested action

DRAFT
- subject
- body

STATUS
- drafted / sent / blocked
- proof of Sent when applicable

NEXT STEP
- send
- follow up
- archive / move
```

## Pitfalls

- do not claim send success without a sent-copy check
- do not ignore the thread history and write a contextless reply
- do not mix mailbox work with DM or text-message workflows
- do not expose secrets, auth details, or unnecessary message metadata

## Verification

- the response names the account and thread or recipient
- any send claim includes Sent proof or an explicit client-side confirmation
- the final state is one of drafted / sent / blocked / awaiting verification
