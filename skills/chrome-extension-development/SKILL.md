---
name: chrome-extension-development
description: Full development procedure for Chrome MV3 extensions — test-first harness (Jest + jsdom), guarded content-script testability, single-source-of-truth state, and a catalog of generic edge cases (scrolling, concurrency, storage, MutationObserver churn, iframes, XSS, localization). Use when building, extending, or reviewing a Chrome extension content script or popup.
---

# Chrome Extension Development (MV3)

Build a Chrome extension the reliable way: design the state model, stand up a
test harness before writing features, and avoid the recurring edge cases that
make content scripts brittle on live SPAs.

## When to use

- Building or extending a Chrome MV3 extension (content scripts, popup, background).
- Writing or reviewing tests for a content script.
- Debugging content-script behavior against a live site (scroll, dialogs, dynamic DOM).

## Development procedure (test-first)

### 1. Design the state model first

Decide the **single source of truth** for every piece of state before writing code:

- **Settings/config** → one config object loaded from `chrome.storage.sync`, mutated
  only through the storage / onChanged / UI paths. No scattered copies.
- **Transient DOM state** (e.g. filtered/hidden items, active highlights) → a CSS
  class on the element itself, **not** a parallel JS `Set`. Count and restore derive
  from `querySelectorAll('.my-cls')`. This never drifts and self-heals when the host
  app re-renders and wipes the class (the MutationObserver re-applies it).

### 2. Stand up the Jest + jsdom harness before features

```jsonc
// package.json
{
  "scripts": { "test": "jest", "test:coverage": "jest --coverage" },
  "jest": { "testEnvironment": "jsdom", "setupFiles": ["<rootDir>/jest.setup.js"] }
}
```

`jest.setup.js` must, **before** requiring the content script:

- Define a `chrome.*` mock: `storage.sync.get(defaults, cb)` → deliver the defaults;
  `storage.sync.set` → jest.fn; `storage.onChanged.addListener` and
  `runtime.onMessage.addListener` → **capture the listener** so tests can drive them.
- Define any globals the script needs (e.g. a palette object loaded via manifest).
- Patch jsdom gaps that break content-script logic:
  - `HTMLElement.prototype.offsetParent` returns `null` in jsdom → return a truthy
    object (let tests set `el._offsetParent = null` to simulate hidden elements).
  - `Element.prototype.scrollIntoView` is not implemented → `jest.fn()`.
  - `scrollHeight` / `clientHeight` are **read-only getters** in jsdom → set them
    with `Object.defineProperty(el, 'scrollHeight', { value, configurable: true })`.
- Require the content script once, expose the test surface, then tear down init-time
  side effects (observer, scan timers, intervals).

### 3. Make the content script testable with a guarded export

Content scripts are IIFEs with no exports. Expose internals **only** for tests:

```js
const testSurface = { /* functions under test */ };
if (typeof globalThis !== 'undefined') {
  globalThis.__MY_EXT_TEST__ = testSurface; // safe: content scripts run in an isolated world
}
```

The isolated world means this never leaks into the page and production behavior is
byte-for-byte unchanged.

### 4. Build DOM fixtures with whitespace separators

`textContent` concatenates block-level nodes with no space. A heading marker
glued to body text (`"Feed postReact…"`) breaks word-boundary keyword matching and
lets an email regex absorb the marker into the local part (`postx@y.com`). Insert a
whitespace text node between block elements in fixtures:

```js
el.appendChild(h2);
el.appendChild(document.createTextNode(' '));
el.appendChild(bodyParagraph);
```

### 5. TDD each feature, gate on coverage

Write the failing test, implement, refactor. 95%+ line coverage on the content
script is achievable. Add regression tests for every edge case you fix (see below) —
tests that assert immediately after an action miss debounced async work; advance
timers / flush stale timers before asserting.

## Generic lessons & edge cases

### Testability
- IIFE → guarded `globalThis` export of internals (`kwMatch`, filters, scanners,
  restore helpers). Keep production code identical.
- Expose `cleanup()` that stops intervals and disconnects the observer; call it in
  tests so one test's timers don't leak into the next.

### Never destroy DOM you may restore
- `el.remove()` permanently destroys the node; if a user can later clear a filter,
  the post can't come back. Use a **collapse class + `:hover` expand** instead:

```css
.hidden-item { max-height: 2.5em; overflow: hidden; opacity: .35; transition: max-height .25s ease, opacity .25s ease; }
.hidden-item:hover { max-height: 4000px; opacity: 1; }
```

- State stays derivable from the class; a "Show all" button just removes the class
  and sets an override flag so the immediate re-scan doesn't re-hide.

### Keyword / text matching
- **Exclude = substring**: `.net` must match `ASP.NET`, `.NET Core` but **not**
  "internet", "network", "connect". Use `text.includes(kw)`, never a raw regex —
  `.` in a regex matches any char.
- **Include = word boundary**: `react` must match `React Developer`, `react!` but
  not `reactions`, `preact`, `ReactJS`. Use an escaped keyword with
  `(^|[^a-z0-9])kw([^a-z0-9]|$)`.
- Escape regex metachars in keywords (`c++`, `node.js`, `react.js`) before building
  any regex.
- Guard empty keywords: `''.includes('')` is `true` — an empty exclude keyword
  silently matches every item.
- For matching the host app's structural markers (e.g. "Feed post"), match a set of
  case-insensitive strings — exact visible text breaks under localization/DOM drift.

### Scrolling on SPAs
- Many SPAs (LinkedIn, etc.) scroll a **nested container** (`<main>`), not
  `documentElement`. Pick the scroller by **largest scrollable delta**, not a fixed
  element:

```js
const candidates = [document.querySelector('main'), document.scrollingElement, document.documentElement, document.body];
let best = null, bestDelta = 0;
for (const el of candidates) {
  if (!el) continue;
  const d = el.scrollHeight - el.clientHeight;
  if (d > bestDelta) { bestDelta = d; best = el; }
}
```

- Don't fight scroll restoration with a **fixed timeout**: it yanks the user's
  deliberate scrolls back to top for the whole window and stops too early (the app
  restores scroll *after* load). Instead, pin to top while content is still growing
  and **release on user interaction** (wheel / touch / pointerdown / scroll keys),
  ignoring keys typed into `input, textarea`.

### Concurrency in async loops
- Async loops with `await sleep()` need an `isRunning` guard at the **entry point**
  (a second START must be coalesced, not spawn a parallel chain) and a **check after
  every await** (a STOP during the wait must abort before the side effect fires).

### chrome.storage edge cases
- `onChanged` fires `{ oldValue }` with **no `newValue`** when a key is removed.
  Guard with `changes[k] && changes[k].newValue !== undefined`, then coerce keyword
  lists back to arrays so `.length`/`.forEach` callers never crash on `undefined`.

### MutationObserver churn
- Your own UI writes (panel innerHTML, injected styles, badge) trigger the observer
  you use to watch the feed → infinite re-scan loop. Guard by checking every
  mutation's target **and** its added/removed nodes for your own prefix:

```js
const own = mutations.every(m => {
  for (const n of [...(m.addedNodes || []), ...(m.removedNodes || [])]) {
    if (n && n.nodeType === 1 && n.id && /^my-prefix-/.test(n.id)) return true;
  }
  const t = m.target;
  const node = t && t.nodeType === 3 ? t.parentElement : t;
  return !!(node && node.nodeType === 1 && node.closest && node.closest('#my-panel, #my-styles'));
});
if (own) return;
```

### iframes (`all_frames: true`)
- With `all_frames: true`, a popup's `chrome.tabs.sendMessage` (no `frameId`)
  delivers to **every** frame → duplicate work and "port closed" warnings. Add a
  top-frame guard at the top of the content script:
  `if (window.top && window !== window.top) return;` — or pass `{ frameId: 0 }`.

### XSS in injected UI
- `innerHTML` with any user-supplied or feed-derived text (keywords, emails,
  snippets) requires HTML-escaping (`& < > " '`). A crafted post can otherwise
  inject markup into the page world. Escape emails/snippets even though their
  charsets look safe.

### Dialog / modal scoping
- A global `document.querySelector('[role="dialog"]')` can pick up a stale dialog
  from a previous iteration or an unrelated modal. Scope the lookup to the element
  you just acted on (`el.closest('[role="dialog"]')`) and fall back to the global
  query only if needed.

### Debugging in the field
- Persist a `debug` flag in storage and gate a `dbg()` helper on it. Log per-item
  decisions (kept vs hidden, why), scan counts, and restore events. Lets users
  troubleshoot via the console without rebuilding.
- Validate numeric inputs from the popup (clamp delays/limits) — a 0 or negative
  delay turns into a hot loop that can trip the host site's rate limiting.

## Fast live-iteration loop (devtools MCP)

Editing + page reload alone is NOT enough for unpacked extensions — Chrome caches
the bundle. The reliable loop:

1. Edit the content script / popup / background.
2. Navigate to `chrome://extensions/`, take a snapshot, and **click the Reload
   button in the extension's card row** (identify it by the extension id/name
   shown in the snapshot — pick the card that matches your extension).
3. Reload the target site page so the fresh content script re-injects.
4. Verify **with `evaluate_script` on DOM state**, not screenshots:
   - Assert on the classes/ids you inject (`.my-hl`, `#my-panel`, `.my-hidden`).
   - The content script runs in an **isolated world** — its `globalThis` test
     surface is NOT reachable from the page world. Test real behavior via DOM.
5. Drive flows by synthesizing clicks/inputs in `evaluate_script`
   (checkbox `click()`, `dispatchEvent(new KeyboardEvent('keydown', {key:'Enter'}))`)
   then reading the resulting DOM. Account for debounced scans (wait a beat or
   trigger the scan path explicitly).
6. Run the Jest suite before committing.

For repo-specific selectors, flows, and test commands, prefer a project-level
`AGENTS.md` so any agent working in that repo gets the exact loop.
