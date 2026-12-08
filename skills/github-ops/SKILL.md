---
name: github-ops
description: GitHub repository operations, automation, and management. Issue triage, PR management, CI/CD operations, release management, security monitoring, and Codespaces quota/usage checks using the gh CLI. Use when the user wants to manage GitHub issues, PRs, CI status, releases, contributors, stale items, check Codespaces free-tier consumption, or any GitHub operational task beyond simple git commands.
origin: ECC
---

# GitHub Operations

Manage GitHub repositories with a focus on community health, CI reliability, and contributor experience.

## When to Activate

- Triaging issues (classifying, labeling, responding, deduplicating)
- Managing PRs (review status, CI checks, stale PRs, merge readiness)
- Debugging CI/CD failures
- Preparing releases and changelogs
- Monitoring Dependabot and security alerts
- Managing contributor experience on open-source projects
- User says "check GitHub", "triage issues", "review PRs", "merge", "release", "CI is broken"

## Tool Requirements

- **gh CLI** for all GitHub API operations
- Repository access configured via `gh auth login`

## Issue Triage

Classify each issue by type and priority:

**Types:** bug, feature-request, question, documentation, enhancement, duplicate, invalid, good-first-issue

**Priority:** critical (breaking/security), high (significant impact), medium (nice to have), low (cosmetic)

### Triage Workflow

1. Read the issue title, body, and comments
2. Check if it duplicates an existing issue (search by keywords)
3. Apply appropriate labels via `gh issue edit --add-label`
4. For questions: draft and post a helpful response
5. For bugs needing more info: ask for reproduction steps
6. For good first issues: add `good-first-issue` label
7. For duplicates: comment with link to original, add `duplicate` label

```bash
# Search for potential duplicates
gh issue list --search "keyword" --state all --limit 20

# Add labels
gh issue edit <number> --add-label "bug,high-priority"

# Comment on issue
gh issue comment <number> --body "Thanks for reporting. Could you share reproduction steps?"
```

## PR Management

### Review Checklist

1. Check CI status: `gh pr checks <number>`
2. Check if mergeable: `gh pr view <number> --json mergeable`
3. Check age and last activity
4. Flag PRs >5 days with no review
5. For community PRs: ensure they have tests and follow conventions

### Stale Policy

- Issues with no activity in 14+ days: add `stale` label, comment asking for update
- PRs with no activity in 7+ days: comment asking if still active
- Auto-close stale issues after 30 days with no response (add `closed-stale` label)

```bash
# Find stale issues (no activity in 14+ days)
gh issue list --label "stale" --state open

# Find PRs with no recent activity
gh pr list --json number,title,updatedAt --jq '.[] | select(.updatedAt < "2026-03-01")'
```

## CI/CD Operations

When CI fails:

1. Check the workflow run: `gh run view <run-id> --log-failed`
2. Identify the failing step
3. Check if it is a flaky test vs real failure
4. For real failures: identify the root cause and suggest a fix
5. For flaky tests: note the pattern for future investigation

```bash
# List recent failed runs
gh run list --status failure --limit 10

# View failed run logs
gh run view <run-id> --log-failed

# Re-run a failed workflow
gh run rerun <run-id> --failed
```

## Release Management

When preparing a release:

1. Check all CI is green on main
2. Review unreleased changes: `gh pr list --state merged --base main`
3. Generate changelog from PR titles
4. Create release: `gh release create`

```bash
# List merged PRs since last release
gh pr list --state merged --base main --search "merged:>2026-03-01"

# Create a release
gh release create v1.2.0 --title "v1.2.0" --generate-notes

# Create a pre-release
gh release create v1.3.0-rc1 --prerelease --title "v1.3.0 Release Candidate 1"
```

## Security Monitoring

```bash
# Check Dependabot alerts
gh api repos/{owner}/{repo}/dependabot/alerts --jq '.[].security_advisory.summary'

# Check secret scanning alerts
gh api repos/{owner}/{repo}/secret-scanning/alerts --jq '.[].state'

# Review and auto-merge safe dependency bumps
gh pr list --label "dependencies" --json number,title
```

- Review and auto-merge safe dependency bumps
- Flag any critical/high severity alerts immediately
- Check for new Dependabot alerts weekly at minimum

## Codespaces Quota

Codespaces usage is metered **per user account, not per repository**. A fork does not create a second allowance. GitHub's public API exposes *usage*, never *remaining quota* — it must be derived.

### Included allowances (personal accounts)

| Plan | Compute | Storage |
|---|---|---|
| GitHub Free | 120 core-hours / month | 15 GB-months |
| GitHub Pro | 180 core-hours / month | 20 GB-months |

Core-hours, not wall-clock hours: a 4-core machine burns **4 core-hours per hour it runs**. A 4-core box left on 24/7 empties a Free month in 30 hours.

### Check usage

```bash
# confirmed plan + login (quota differs by plan)
gh api /user --jq '{login, plan: .plan.name}'

# codespaces usage lines for the billing month
gh api "/users/$(gh api /user --jq .login)/settings/billing/usage?year=$(date +%Y)&month=$(date +%-m)" \
  --jq '[.usageItems[] | select(.product == "codespaces")]'
```

Aggregate into quota units:

```bash
gh api "/users/$(gh api /user --jq .login)/settings/billing/usage?year=$YEAR&month=$MONTH" > /tmp/usage.json
python3 - <<'PY'
import json
items = [i for i in json.load(open('/tmp/usage.json'))['usageItems'] if i['product'] == 'codespaces']
cores = 4  # set to the machine size in use
core_hours = sum(i['quantity'] for i in items if 'compute' in i['sku']) * cores
gb_months  = sum(i['quantity'] for i in items if 'storage' in i['sku'])
print(f"core-hours {core_hours:.2f} / 120  ({core_hours/120*100:.1f}%)")
print(f"storage    {gb_months:.4f} / 15 GB-months")
print(f"remaining  {120-core_hours:.2f} core-hours = {(120-core_hours)/cores:.1f} h at {cores} cores")
for i in items:
    print(i['date'], i['sku'], i['quantity'], i['unitType'])
PY
```

### Rules of interpretation

- `Codespaces compute N-core` quantity is **machine-hours** — multiply by N for core-hours.
- `netAmount` of `0` only proves the charge was covered (included allowance or discount). It is **not** evidence of remaining quota.
- Cache/usage lines are per billing day, keyed `00:00:00Z`; the current day is partial.
- Authoritative numbers with any account-specific bonus allowance: <https://github.com/settings/billing> (Codespaces section).

### Useful lifecycle commands

```bash
gh codespace list
gh codespace stop -c <name>      # stops the meter; storage still accrues
gh codespace delete -c <name>    # also frees storage
```

### Multiple accounts

Quota is per account, so a second personal account technically starts with its own 120 core-hours. **But GitHub's ToS §B.3 permits only one free Account per person** ("One person or legal entity may maintain no more than one free Account"), so spinning up a second free account to extend Codespaces quota is a ToS violation carrying suspension risk. Do not recommend it.

Legitimate ways to get more compute:

- Upgrade to Pro (+60 core-hours, +5 GB-months).
- Use **2-core** machines — same 120 core-hours buys 60 wall-clock hours instead of 30.
- Set the idle timeout to 30 min and stop codespaces explicitly (`gh codespace stop`); prebuilds and abandoned codespaces silently burn quota.
- Delete unused codespaces to reclaim storage.
- In an organization, each member's personal included quota can fund their own codespaces (org billing applies when the org has a payment method on file).
- Pay for metered usage beyond the included amount.

## Quality Gate

Before completing any GitHub operations task:
- all issues triaged have appropriate labels
- no PRs older than 7 days without a review or comment
- CI failures have been investigated (not just re-run)
- releases include accurate changelogs
- security alerts are acknowledged and tracked
