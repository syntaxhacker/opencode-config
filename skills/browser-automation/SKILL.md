---
name: browser-automation
description: Use the chrome-devtools MCP to inspect a live web app's DOM and network, turn an idea into an automation or feature, and ship it as a Chrome extension (MV3). Covers connecting the MCP, reading a11y snapshots, driving the page, capturing network/API flows, and the content-script patterns (isolated vs MAIN world) needed to build reliable extensions. Use when asked to automate a website, scrape/interact with a page, build a Chrome extension, or reverse-engineer how a web feature works.
---

# Browser Automation & Chrome Extension Building

Turn "I want to automate this site / build this feature" into a working Chrome
extension by first inspecting the live app with the chrome-devtools MCP.

## Workflow overview

```
1. CONNECT  — make the chrome-devtools MCP reach a live Chrome
2. INSPECT  — map the DOM (a11y snapshot) + network (API) of the target page
3. IDEATE   — decide the automation path: UI-driving vs API-capture vs both
4. BUILD    — write the MV3 extension (manifest, content scripts, background, popup)
5. TEST     — load unpacked, run on the page, verify via console + downloaded files
```

---

## 1. Connect the MCP

The `chrome-devtools` MCP is already available in this environment — use its tools
directly (`navigate_page`, `take_snapshot`, `click`, `fill`, `evaluate_script`,
`list_network_requests`, `get_network_request`, `list_console_messages`).
Make sure a Chrome window is open on the target site before starting.

---

## 2. Inspect the live page

Use the MCP tools to build a map before writing any code.

### DOM mapping (the fast path)

1. `navigate_page` to the target URL.
2. `take_snapshot` — returns the **a11y tree** with `uid`s. This is the primary
   tool: it shows textboxes, buttons, tabs, dialogs, links, and their uids.
3. Click/select elements by `uid` (`click`, `fill`, `fill_form`).
4. For structure the snapshot misses (portals, shadow DOM, React internals), use
   `evaluate_script` to query the live DOM.

### Reading console

`list_console_messages` — invaluable for verifying script injection and capturing
custom `console.log` output from your own code. Add `console.log('[TAG] ...')` to
content scripts to trace whether they ran.

### Network / API mapping

1. `list_network_requests` — see all fetch/XHR/websocket traffic.
2. `get_network_request` — read request headers, body, and JSON response for the
   interesting calls. This reveals the real API contract (endpoints, auth
   headers, payload shapes) — usually the key to a clean automation.

### Deterministic element queries

The a11y snapshot can miss elements rendered in **React portals or shadow roots**.
When a snapshot shows a button you can't find in the DOM, prefer capturing the
underlying network/API over scraping the button.

---

## 3. Choose the automation path

| Path | When | Approach |
| --- | --- | --- |
| **UI-driving** | Auth lives in page cookies; no easy API | Content script fills inputs and clicks buttons, waiting on DOM state |
| **API-capture** | Page talks to a JSON API we can intercept | Hook `fetch` to capture responses (task results, download URLs) |
| **Hybrid** | UI to trigger + API to read result | Drive the UI to generate, intercept the API for the outcome |

Decision rule: if the page does a network round-trip to produce the thing you
want (a file, a result, an id), **intercept that network call** rather than
scraping the rendered UI. It's more reliable and simpler.

---

## 4. Build the MV3 extension

### File layout

```
extension/
├── manifest.json      # MV3, permissions, host_permissions, content_scripts
├── hook.js            # (optional) MAIN-world fetch/EventSource hook
├── content.js         # isolated-world driver + message listener
├── background.js      # service worker: downloads, cross-context relay
├── popup.html         # minimal UI
├── popup.js           # orchestrates: query tab -> sendMessage RUN -> progress
└── icon16/48/128.png  # simple generated icons
```

### manifest.json essentials

```json
{
  "manifest_version": 3,
  "permissions": ["downloads", "storage", "activeTab", "scripting"],
  "host_permissions": ["https://target-site.com/*", "https://api.target-site.com/*"],
  "background": { "service_worker": "background.js" },
  "content_scripts": [
    { "matches": ["https://target-site.com/app/*"], "js": ["content.js"], "run_at": "document_idle" },
    { "matches": ["https://target-site.com/app/*"], "js": ["hook.js"], "run_at": "document_start", "world": "MAIN" }
  ],
  "action": { "default_popup": "popup.html" }
}
```

### The critical MV3 concept: two worlds

MV3 content scripts run in an **isolated world** by default — they share the DOM
but NOT the page's JavaScript globals. This means:

- An isolated script **cannot see or replace `window.fetch`** that the page uses.
- To hook the page's network, add a second content script with `"world": "MAIN"`.
- The MAIN-world hook communicates back to the isolated script via
  `window.postMessage({__flag:true, ...}, '*')` (isolated listens on `message`).

```js
// hook.js (MAIN world, document_start)
window.__hooked = true;
const orig = window.fetch.bind(window);
window.fetch = async (...args) => {
  const url = typeof args[0] === 'string' ? args[0] : (args[0] && args[0].url) || '';
  const res = await orig(...args);
  if (url.includes('/thing-i-want')) {
    const clone = res.clone();
    clone.json().then(b => { if (b && b.state === 'finished' && b.result)
      window.postMessage({ __app: true, type: 'RESULT', url: b.result }, '*');
    }).catch(() => {});
  }
  return res;
};
```

### Driving contenteditable editors (ProseMirror, TipTap, Slate)

Many web apps use ProseMirror/TipTap `contenteditable` divs, NOT `<textarea>`.
Setting `el.value` or `el.innerText` does NOT update the editor's internal model
(or the character counter). Use:

```js
function setEditorText(el, text) {
  el.focus();
  const sel = window.getSelection();
  const range = document.createRange();
  range.selectNodeContents(el);
  sel.removeAllRanges();
  sel.addRange(range);
  document.execCommand('insertText', false, text); // syncs the editor model + counter
}
```

### background.js download pattern

`chrome.downloads.download` `filename` is **relative to Chrome's default download
dir** (which may be a USB or custom folder). Use a subfolder to keep files grouped:

```js
chrome.downloads.download({ url, filename: 'myapp/nar-' + scene + '.mp3',
  saveAs: false, conflictAction: 'overwrite' }, (id) => { ... });
```

---

## 5. Test & verify

1. **Load unpacked** — `chrome://extensions` → Developer mode → Load unpacked →
   the `extension/` folder. This needs a human (the native folder picker can't be
   driven by CDP).
2. **Reload** the extension (extensions page Reload button) and the target page
   after every content-script change.
3. **Verify injection** via `list_console_messages` — look for your
   `console.log('[Tag] injected ...')` and captured-result logs.
4. Verify downloads land in the expected dir; copy into the project if needed.

---

## 6. Notes & gotchas

- The a11y snapshot (`take_snapshot`) is the ground truth for what's clickable;
  use it before inventing selectors.
- Don't open the extension popup as a normal tab — click the toolbar icon
  (popup action pages aren't reliably openable via `new_page`).
- Content scripts that changed require the extension to be **reloaded** and the
  page **reloaded** before they take effect.
- When a page generates "two samples" or extra results, your capture logic must
  dedupe by task id / text, not assume one result per trigger.
- Keep the popup minimal: list rows (scene, status), a Start button, a progress
  bar, and a hint with the output location.
- **Make the popup generic + stateful**: don't hardcode the input data in
  `popup.js`. Let the user upload a JSON file (an array or `{segments:[...]}`),
  and persist both the segments and per-item progress in `chrome.storage.local`.
  Have the background relay progress messages to the popup (a `BROADCAST_*`
  wrapper on a distinct channel so it doesn't re-trigger its own listener) and
  write to storage — that way closing/reopening the popup mid-run restores the
  view instead of losing state.
- Prefer `chrome.downloads.download({url})` for direct file URLs; only fall back
  to clicking the page's download button if there's no direct URL.
