# LinkedIn Connect — Automation Patterns

## Speed Optimization (All LinkedIn Pages)

Before any interaction, strip CSS + images to make snapshots instant:

```javascript
document.querySelectorAll('style, link[rel="stylesheet"]').forEach(el => el.remove());
document.querySelectorAll('[style]').forEach(el => el.removeAttribute('style'));
document.querySelectorAll('img, picture, video, iframe').forEach(el => el.remove());
```

## Messaging

When sending messages (DM after connection accepted):

1. Navigate to profile → click **Message** button
2. Or navigate directly to compose URL:
   ```
   https://www.linkedin.com/messaging/compose/?recipient={profileUrn}
   ```
3. Use `chrome-devtools_type_text` instead of `chrome-devtools_fill` — simulates real typing, avoids bot detection
4. To attach a resume: find **"Choose File"** button in the compose panel → use `chrome-devtools_upload_file` with resume PDF path
5. Leave message composed for user to review and send (do not auto-send unless asked)

## Overview

Two approaches for connecting on LinkedIn depending on the context:

1. **Company People Page** — bulk scan with extension
2. **Profile Page** — one-by-one via `More → Connect`

---

## Approach A: Company People Page (with extension)

### Load the page
```
https://www.linkedin.com/company/{company}/people/?keywords={keyword}
```

### Strip CSS
Before any snapshot on any LinkedIn page:
```javascript
document.querySelectorAll('style, link[rel="stylesheet"]').forEach(el => el.remove());
document.querySelectorAll('[style]').forEach(el => el.removeAttribute('style'));
```

### Click the extension
The extension popup has:
- **Scan** button — finds "Connect" buttons by looking for `aria-label` containing `"Invite"`
- **Connect All Pending** button — clicks all found Conect buttons sequentially

### Handle the dialog
After clicking each Connect, a dialog appears:

**Dialog pattern (accessibility tree):**
```
dialog "Add a note to your invitation?"
  heading "Add a note to your invitation?"
  button "Add a note"
  button "Send without a note"
```

Always click **"Send without a note"** (unless disabled).

### Dialog blocked — "Send without a note" disabled
If the button is `disableable disabled`, LinkedIn requires a custom note. If also out of custom notes (Premium upsell), the connection cannot be sent. Dismiss and skip.

---

## Approach B: Profile Page (one-by-one)

### Open profile in new tab
```
https://www.linkedin.com/in/{username}/
```

### Strip CSS
```javascript
document.querySelectorAll('style, link[rel="stylesheet"]').forEach(el => el.remove());
document.querySelectorAll('[style]').forEach(el => el.removeAttribute('style'));
```

### Determine available action

Take accessibility snapshot. Look for:

| Element text | Meaning | Action |
|---|---|---|
| `button "Follow {name}"` | 2nd-degree reachable, Connect hidden behind More | Click **More** button → find menuitem "Connect" |
| `link "Message"` | Can message but not connect directly | Try More → Connect |
| `button "Connect"` with aria-label `"Invite {name} to connect"` | Direct connect available | Click directly |
| `button "Pending"` | Already sent invitation | Skip |

### Click More → Connect

The `More` button is the first `button "More"` in the profile header (the one with `aria-expanded`).

Find it via accessibility tree, or programmatically:
```javascript
var buttons = document.querySelectorAll('button');
for (var i = 0; i < buttons.length; i++) {
  if (buttons[i].innerText.trim().toLowerCase() === 'more') {
    buttons[i].click();
    break;
  }
}
```

Then find the Connect menuitem:
```javascript
var items = document.querySelectorAll('[role="menuitem"]');
for (var i = 0; i < items.length; i++) {
  var t = items[i].innerText.trim().toLowerCase();
  if (t.includes('connect') || t.includes('invite')) {
    items[i].click();
    break;
  }
}
```

If no menuitem contains "connect" or "invite", the profile does not support connection (only Follow).

---

## Edge Cases

### "Send without a note" disabled
LinkedIn shows a Premium upsell: "You're out of free custom notes." When both "Add a note" requires Premium and "Send without a note" is disabled, the connection cannot be completed. Dismiss dialog, skip person.

### No "Connect" option at all
Some profiles only have "Follow" and "Message" — even in the More menu, no Connect option exists. This typically means:
- Privacy settings restrict connection requests
- Account type limits inbound requests
- Geographic or network restrictions

### Already pending
If the button shows "Pending" or aria-label contains "withdraw invitation", the invitation was already sent.

### Rate limiting
LinkedIn limits to approximately 7-10 connection requests per session before showing a rate-limit error or silently blocking. Space out batches by a few hours.

---

## Quick Reference — Full Script for One Profile

```javascript
// Strip CSS
document.querySelectorAll('style, link[rel="stylesheet"]').forEach(el => el.remove());
document.querySelectorAll('[style]').forEach(el => el.removeAttribute('style'));

// Click More
var buttons = document.querySelectorAll('button');
for (var i = 0; i < buttons.length; i++) {
  if (buttons[i].innerText.trim() === 'More') {
    buttons[i].click();
    break;
  }
}

// Click Connect
setTimeout(function() {
  var items = document.querySelectorAll('[role="menuitem"]');
  for (var i = 0; i < items.length; i++) {
    var t = items[i].innerText.trim().toLowerCase();
    if (t.includes('connect') || t.includes('invite')) {
      items[i].click();
      break;
    }
  }
}, 300);

// Click Send without a note
setTimeout(function() {
  var btns = document.querySelectorAll('button');
  for (var i = 0; i < btns.length; i++) {
    if (btns[i].innerText.trim().toLowerCase().includes('send without')) {
      btns[i].click();
      break;
    }
  }
}, 600);
```

---

## Company Page Direct Connect Detection

On company people pages, buttons with exact text `"Connect"` and `aria-label` containing `"Invite"` are clickable directly (no More menu needed).

| Relationship | Button text | Action |
|---|---|---|
| 2nd degree | "Connect" (`aria-label="Invite {name} to connect"`) | Click directly |
| 3rd+ degree | "Follow" or "Message" | Must go to profile → More → Connect |

The extension uses:
```javascript
link.closest('[role="listitem"], li')  // finds the person card
```
