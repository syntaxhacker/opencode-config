# Gmail Cleanup — GOOD vs BAD (what to trash, what to keep)

Reference guide for the Gmail IMAP cleanup task, written from lessons learned in
production runs against the real inbox (46k+ messages, 4,354 already in Trash).

**Golden rule learned the hard way:** *Gmail's "Social" category is NOT
automatically trash.* It contains genuine personal notifications (e.g. LinkedIn
"X just messaged you") alongside junk. Classify by **sender + subject pattern**,
not by category label alone.

---

## BAD — safe to move to Trash (marketing / promotional / mess)

### 1. Job-alert blasts (bulk, auto-generated)
- Sender: `jobalerts-noreply@linkedin.com`
- Subjects: "Backend Engineer at X", "Full Stack Developer at Y", "Senior Role at Z"
- Character: many near-identical rotational job blasts, no personalization.
- ✔ These are promos — trash them.

### 2. Newsletters
- `List-Unsubscribe` header present (strongest single signal).
- Substack / newsletter senders (e.g. `lenny@substack.com` — "Lenny's Newsletter").
- Subject mentions "newsletter", "digest", "issue #", "subscribe", "unsubscribe".
- ✔ Trash.

### 3. Gmail Promotions category
- `X-GM-LABELS` contains `Promotions`.
- Subject keywords: `promo`, `sale`, `discount`, `offer`, `deal`, `clearance`,
  `limited time`, `exclusive offer`, `flash sale`, `just in`, `new arrival`,
  `advertisement`, `marketing`, `spam`.
- ✔ Trash (Promotions is safe to bulk-trash; it rarely contains personal mail).

### 4. Bulk marketing sender domains
- mailchimp.com, sendgrid.net, sendinblue.com, mailerlite.com,
  constantcontact.com, campaignmonitor.com, aweber.com, getresponse.com,
  mailgun.info, postmark.net, klaviyo.com, hubspot.com, activetracking.com,
  doubleoptin.com, ses/amazonaws.com.
- Sender keywords: `noreply`, `no-reply`, `mailing`, `newsletter`, `digest`,
  `marketing`, `alerts`, `promo`, `sponsored`, `notify`.

### 5. Pure social-platform noise (non-personal)
- Generic platform notifications **from noreply addresses** with no real human
  name: "Your post got 5 likes", "New follower", "Weekly roundup", "You have
  unread notifications on X".
- ⚠️ ONLY if sender is a bulk/noreply address — see GOOD #2 for the exception.

---

## GOOD — important, do NOT trash (protect these)

### 1. Personal LinkedIn message notifications ← the 31 we restored
- Sender: `messaging-digest-noreply@linkedin.com` (also `messages-noreply@linkedin.com`).
- Subjects: "**SAI PRIYA just messaged you**", "**Kushal just messaged you**",
  "X just messaged you", "You have a new message from X".
- These are real people contacting you → **keep / restore to Inbox**.
- Also keep: InMail notifications, "accepted your invitation",
  "X sent you a connection request", profile views, endorsements **from real people**.

### 2. Direct messages / human mail
- Any email whose sender is a real person (name + personal domain) even if it
  lands in Social/Updates.
- Personal 1:1 replies, follow-ups, interview invites.

### 3. Account / security / transactional
- 2FA codes, password resets, login alerts, security warnings.
- Receipts, order confirmations, shipping notices (user may want them in Inbox).
- LinkedIn account/security emails from `security-noreply@linkedin.com` etc.

### 4. Job-application status (if job hunting)
- "Your application was viewed", "Interview invitation", recruiter InMails
  from real recruiters — distinct from bulk job alerts.

### 5. Gmail Primary category
- `X-GM-LABELS` contains `Primary` → almost never trash.
- Emails from your own domain / work / school / doctor / bank.

---

## Classification rules that worked

| Signal | Weight | Action |
|---|---|---|
| `X-GM-LABELS` has `Promotions` | strong | trash |
| `List-Unsubscribe` header | strong | trash (newsletter) |
| Sender is bulk-marketing domain | strong | trash |
| Sender `jobalerts-noreply@linkedin.com` | strong | trash (job blasts) |
| Sender `messaging-digest-noreply@linkedin.com` + "just messaged you" | **critical** | **keep** |
| `X-GM-LABELS` has `Social` alone | weak/ambiguous | inspect sender first |
| Subject keyword + noreply sender | medium | trash |

**Order matters:** whitelist GOOD senders (esp. LinkedIn messaging-digest) BEFORE
applying trash rules — never let a generic rule override a personal-message
sender.

## Operationally (from the real runs)

- Inbox had ~42–46k messages; the last 100 contained **0** mess mail (all
  primary/legit). Mess mail is older, deeper in the Inbox.
- Trash already held 4,354 messages (137 LinkedIn-related, of which **31 were
  real personal messages wrongly trashed** — restored to Inbox on 2025 run).
- Fast approach: server-side search (`X-GM-RAW in:inbox category:...`, `HEADER
  List-Unsubscribe ""`) to find candidates, then batch `RFC822.HEADER` fetch
  (500/round-trip) only for candidates, then `UID MOVE [Gmail]/Trash` in batches
  of 1000. Full 46k scan ≈ 1–2 min; last-100 scan ≈ 5 s.

---

## Verified domain blocklist (bulk-trash safe — confirmed 2025 run)

These domains are 100% promotional/newsletter senders. Trashed from Inbox on
2025 run (5,970 msgs total). Safe to add to any bulk-trash rule:

- `substack.com` (newsletters, all subdomains)
- `tradingview.com`
- `partners.barchart.com`
- `email.zebpay.com`
- `offers.bewakoof.com`
- `kotak-amc.com`
- `updates.wintwealth.com`
- `custcomm.icicibank.com`
- `gripinvest.in`
- `abslmf.adityabirlacapital.org`
