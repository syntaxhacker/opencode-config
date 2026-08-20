---
name: reddit-integration
description: Build, extend, or debug Reddit API integrations in Python using PRAW — scripted posting, commenting, reading subreddit listings/search/feeds, credential management (per-user or env), and rate-limit-safe patterns. Use when asked to post/comment on Reddit programmatically, fetch Reddit data, build a Reddit scraper/bot, or wire Reddit into an existing Python project (e.g. redisum-style agents).
origin: redisum project (syntaxhacker)
tools: Read, Write, Edit, Bash, Grep, Glob
---

# Reddit Integration (PRAW)

Battle-tested patterns extracted from the `redisum` project (`fetcher/reddit_client.py`,
`utils.py`). Covers both **read** (listings, search, comments, home feed) and **write**
(posts, comments, hide) operations with a single shared client.

## When to Activate

- Programmatically posting or commenting on Reddit
- Fetching subreddit top/hot/new/rising/controversial posts, search results, or the home feed
- Adding per-user Reddit credentials (OAuth app) to a project
- Debugging 429 rate limits, "read_only is True", or auth failures
- Building a Reddit bot/scraper/agent tool

## Core Setup

A single shared, cached client (`functools`-style module global). Auth is OAuth2:
- **Client credentials** (required): `client_id` + `client_secret` + `user_agent`
- **Username/password** (optional): enables authenticated calls (home feed, hide, posting)
- Read-only works with just client credentials.

```python
import os
import praw
from dotenv import load_dotenv

load_dotenv()

_reddit = None

def get_reddit(client_id=None, client_secret=None, username="", password=""):
    global _reddit
    if _reddit is not None:
        return _reddit
    kwargs = {
        "client_id": client_id or os.getenv("REDDIT_CLIENT_ID"),
        "client_secret": client_secret or os.getenv("REDDIT_CLIENT_SECRET"),
        "user_agent": os.getenv("REDDIT_USER_AGENT", "redisum/1.0"),
    }
    if username and password:
        kwargs["username"] = username
        kwargs["password"] = password
    _reddit = praw.Reddit(**kwargs)
    return _reddit
```

`.env.example`:
```
REDDIT_CLIENT_ID=your_reddit_client_id
REDDIT_CLIENT_SECRET=your_reddit_client_secret
REDDIT_USERNAME=optional
REDDIT_PASSWORD=optional
REDDIT_USER_AGENT=myapp/1.0
```

> **Per-user creds pattern** (redisum): store JSON per user in a creds dir
> (`REDDIT_CREDS_DIR`), atomic write via `tempfile.mkstemp` + `os.replace`. Fall back to
> env vars when a user has no stored creds. `get_reddit()` resolves stored creds first,
> then env. Useful when one service serves many users, but **not required** for simple scripts.

## Reading Data

### Listing (top/hot/new/rising/controversial)
```python
def fetch_top_posts(subreddit_name, time_filter, limit=10, listing="top"):
    reddit = get_reddit()
    subreddit = reddit.subreddit(subreddit_name)
    praw_filter = {"1d": "day", "7d": "week", "30d": "month", "1y": "year", "all": "all"}.get(time_filter, "week")
    if listing in ("top", "controversial"):
        gen = getattr(subreddit, listing)(time_filter=praw_filter, limit=limit)
    else:
        gen = getattr(subreddit, listing)(limit=limit)
    return [{
        "id": s.id, "title": s.title,
        "selftext": s.selftext[:5000] if s.selftext else "",
        "score": s.score, "num_comments": s.num_comments,
        "created_utc": s.created_utc, "url": s.url,
        "permalink": f"https://reddit.com{s.permalink}",
        "author": str(s.author) if s.author else "[deleted]",
        "subreddit_name": s.subreddit.display_name,
    } for s in gen]
```

### Search
```python
for submission in reddit.subreddit(sub).search(query, time_filter=praw_filter, limit=limit): ...
# or all of Reddit:
for submission in reddit.subreddit("all").search(query, time_filter=praw_filter, limit=limit): ...
```

### Comments on a post
```python
submission = reddit.submission(id=post_id)
submission.comments.replace_more(limit=16)  # expand "load more" threads
for comment in submission.comments[:limit]:
    if hasattr(comment, "body") and comment.score >= min_score:
        ...  # comment.body[:2000], comment.score, str(comment.author), comment.replies[:reply_limit]
```

### Home feed (needs auth)
```python
front = reddit.front  # None in read-only mode
submissions = front.hot(limit=limit)  # .new/.rising/.controversial/.top
# filter to subscribed subs: reddit.user.subreddits(limit=None)
```

## Writing (posts + comments)

> **SANITY CHECK FIRST.** Reddit aggressively rate-limits new/low-karma accounts and
> spam-filters identical posts. Prefer the UI for marketing. Use the API for
> scripted automation where you accept the risk, and always stagger requests.

```python
def submit_post(subreddit_name, title, body=None, url=None, flair=None, client_id=None, client_secret=None, username="", password=""):
    reddit = get_reddit(client_id, client_secret, username, password)
    sub = reddit.subreddit(subreddit_name)
    if url:
        return sub.submit(title=title, url=url)
    return sub.submit(title=title, selftext=body or "")

def reply_comment(comment_id, body, client_id=None, client_secret=None, username="", password=""):
    reddit = get_reddit(client_id, client_secret, username, password)
    return reddit.comment(id=comment_id).reply(body)

def edit_comment(comment_id, body, ...):
    reddit = get_reddit(...)
    c = reddit.comment(id=comment_id)
    c.edit(body)
    return c

def hide_posts(post_ids, ...):
    for pid in post_ids:
        reddit.submission(id=pid).hide()
```

Key points:
- `sub.submit()` returns the Submission; `submission.id` / `submission.permalink` for tracking.
- Flair: `sub.flair.set(thing_id=submission.id, text=flair)` (must exist in the subreddit; some subs **require** flair).
- Editing is allowed on your own comments/posts; `c.edit(text)`.
- Do **not** wrap these in threads unless you add throttling — you can't parallelize posts to the same account safely.

## Rate Limits & Safety

- Reddit API: **60 requests/minute** per OAuth client (PRAW auto-throttles read calls).
- 429 → back off; retry after `Retry-After` or a few seconds. PRAW raises `prawcore.exceptions.TooManyRequests`.
- `replace_more(limit=16)` can trigger bursts of calls; keep it modest when fetching many posts.
- Comment-fetch fan-out: 5 threads is safe-ish; 10+ risks 429s.
- **New accounts / low karma**: expect posts to be removed by automod or shadow-filtered. Stagger submissions (e.g. minutes apart), vary copy, and use correct flairs.
- Subreddit rules vary — verify a sub allows self-promo before posting.
- Never hardcode secrets; load from env or a per-user creds file.

## User-Agent

Always set a descriptive `user_agent` (`app/version`). Reddit requires a unique UA per app and blocks generic ones.

## Verified Reference (redisum)

- Client + reads: `fetcher/reddit_client.py` (module-global cached `get_reddit()`, `TIME_FILTERS`, `_fetch_listing`, thread-pool comment enrichment).
- Creds storage: `utils.py` — `save_reddit_credentials`, `get_reddit_credentials`, `delete_reddit_credentials`, atomic temp-file writes under a creds dir.
- API surface: `/api/auth/reddit/status`, `/credentials`, `/disconnect` in `api_server.py`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `prawcore.exceptions.Forbidden` / 403 | Script-only app creds can't hit OAuth2-authenticated endpoints; or subreddit is private |
| `read_only is True` but you need auth | Provide username+password (or refresh token) |
| `TooManyRequests` | Throttle; stagger calls; reduce `replace_more` / threads |
| Post instantly removed | Automod/karma/spam filter — check sub rules, flairs, and account age/karma |
| `NotFound` on submission | Post was removed or ID wrong |
| Attribute errors on `comment.replies` | Guard with `hasattr(comment, "replies")` |
