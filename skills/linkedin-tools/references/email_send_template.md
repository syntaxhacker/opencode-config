# Job Application Email Template — Rohit Jogi

Quick reference for the agent when asked to send job application emails.
Use `send_email.py` (SMTP) — never Chrome DevTools for Gmail.

## Sending a mail

```
python3 send_email.py "<to>" "<subject>" "<body>"
```

- Credentials: `~/.config/opencode/.env` (`GMAIL_EMAIL`, `GMAIL_APP_PASSWORD`) or exported env vars (legacy `.gmail_app_password` fallback, gitignored)
- Resume attached automatically: `public/rohit_jogi_resume.pdf`
- To send to MANY recipients with different bodies, import `send_email` in a
  small python heredoc (see "Batch" below) instead of shell-quoting long text.

## Subject format

`<Role> Application - Rohit Jogi (<YOE> YOE)` + optional markers:
- `(5+ YOE)`, `(5+ Yrs)`, `(Immediate Joiner)`, `(Remote)`, `(Hyderabad)` ...

Examples:
- `Senior React JS Developer Application - Rohit Jogi (5+ YOE)`
- `AI Engineer / Prompt Engineer Application - Rohit Jogi (5+ YOE)`
- `Full Stack Developer (React + Node) Application - Rohit Jogi (5+ YOE)`

## Body template

```
Hi <First Name or team>,

I'm Rohit Jogi, a Senior Software Engineer with 5+ years of experience building
scalable web applications with React, Node.js, and Python. I'm writing to apply
for the <ROLE> at <COMPANY>.

<1-3 tailored lines tying resume to the posting's must-have skills.>

My resume is attached. I'm <immediate joiner / available within 30 days> and
<open to relocation to X / happy to work hybrid from Y>. I'd welcome the chance
to discuss how my experience can add value to your team.

Best regards,
Rohit Jogi
+91-8179948668
jrohit072@gmail.com
github.com/syntaxhacker
linkedin.com/in/rohitjogi
```

## Tailoring rules

1. **Location gate (CRITICAL): only apply to India-based roles by default.**
   - SKIP any posting whose location is outside India (Dubai, US, UK, Europe,
     Singapore, etc.) UNLESS the posting explicitly says the role is
     **remote / global / anywhere** (e.g. "Remote", "Remote-first", "Global",
     "Work from anywhere", "100% remote").
   - If the location is ambiguous or the post mentions a visa/relocation
     requirement, do NOT send — ask the user first.
   - A US W2 contract or "relocate to Dallas/Charlotte/Chandler" is a hard skip.
2. Read the posting and echo its stack (React, Python/FastAPI, LLM/RAG, Node,
   Java, React Native...) in the tailored lines. Never claim skills not in the
   resume.
3. Match experience years to the posting's range when honest (resume says 5+).
4. Location/joining line: pick from the posting (Hyderabad, Pune, Chennai,
   Bangalore, remote...). If unknown, omit.
5. Subject and greeting use the recruiter's first name when given.
6. Always attach resume (send_email.py does this automatically).

## Batch send (many recipients, custom bodies)

```python
import os, send_email
# credentials from env / ~/.config/opencode/.env
sender = os.environ["GMAIL_EMAIL"]
password = os.environ["GMAIL_APP_PASSWORD"]
for r in recipients:                       # list of {to, subject, body}
    send_email.send_email(sender, password, r["to"], r["subject"], r["body"],
                          send_email.RESUME_PATH)
```

## Checklist before sending

- [ ] **Location gate:** posting is India-based, OR explicitly remote/global
      (skip Dubai/US/EU/UK/relocation posts unless stated remote)
- [ ] Recipient email extracted correctly from posting
- [ ] Subject follows format
- [ ] Body tailored (skills + location + joining line)
- [ ] No duplicate send (check Sent Mail first if unsure)
- [ ] Resume exists at `public/rohit_jogi_resume.pdf`
