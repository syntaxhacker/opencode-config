---
name: gsap-demo-course
description: Create self-contained GSAP + SVG animated demo pages or multi-module courses (dark theme, live examples). Use when asked to build a gsap demo, animation explainer, tutorial page, or course with animated diagrams.
---

# GSAP Demo / Course Builder

Build **self-contained HTML pages** that teach a topic through live SVG+GSAP animations.
Works for a single demo page or a full indexed course.

## When to use

- "create a gsap demo about X"
- "make an animated course on Y"
- "explain Z with animated diagrams"
- "add a module to my svg-gsap-course"

## Workflow

1. **Clarify topic + scope** — one demo page, or N modules + index?
2. **Single file per topic** — every page must work standalone via `file://` (no build step).
3. **Follow the style contract** below (consistency across all pages).
4. **Each concept gets a demo** — prose explains, the SVG proves.
5. **Verify in browser** (chrome-devtools MCP): screenshot, check console for errors,
   click replay buttons programmatically to confirm they re-trigger.
6. **Wire navigation** — index links every module; each module has prev/next.

## Loading GSAP

```html
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<!-- add only the plugins you use (all free since 3.13): -->
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/MotionPathPlugin.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/ScrollTrigger.min.js"></script>
<script>
gsap.registerPlugin(MotionPathPlugin); // once, top of script
</script>
```

## Style Contract (never deviate)

```css
:root{
  --bg:#1b1b1b; --card:#232323; --border:#333; --txt:#e8e8e8;
  --mid:#8a8a8a; --dim:#6f6f6f;
  --amber:#f2b544;  /* primary accent: events/highlights/numbers */
  --blue:#7ab3e0;   /* secondary: clients/links/live */
  --coral:#e8837a;  /* danger/bearish/breaks */
}
body{background:var(--bg);color:var(--txt);
  font-family:'JetBrains Mono','Fira Code',ui-monospace,Menlo,Consolas,monospace;}
```

- max-width `880px` centered wrap; h1 letter-spacing 6px; section h2 with amber number prefix.
- Demos inside `.card` (#232323, border #333, radius 14px) with uppercase figcaptions.
- Buttons: dark, border #444, hover amber. Code blocks: #202020 bg, `.kw`=amber `.str`=blue `.cm`=#5f5f5f.
- NO other colors. No green/red defaults.

## Demo Patterns (pick per concept)

| Concept type | Pattern |
|---|---|
| Flow/pipeline | dots via MotionPathPlugin along invisible path |
| Sequence/steps | gsap.timeline() with labels, Play/Step buttons |
| Comparison | split panel, toggle buttons |
| Data/state | counters via onUpdate, bars via scaleY from data |
| Structure | stagger reveal (grid/each/from) |
| Process loop | repeat:-1 yoyo timeline |

## Mandatory Guards

```js
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
if (!reduced) { /* autoplay loops */ } else { /* set final states */ }

// pause offscreen:
const io = new IntersectionObserver(es => es.forEach(e =>
  e.isIntersecting ? tl.play() : tl.pause()), {threshold:0.35});
io.observe(document.querySelector('#demo'));
```

## Pitfalls (learned the hard way)

1. **SVG needs explicit size** — no width/height attr → renders 0×0.
   Fix: CSS `width:min(96vw,1400px); aspect-ratio:14/9`.
2. **Replay + `.from()`** — never `clearProps:"all"` then rebuild: it resets SVG
   attributes (opacity=0) and `.from()` tweens 0→0 = stuck invisible.
   Fix: kill old tween, `gsap.set()` elements to END states, then rebuild.
3. **MotionPath** — always pass `align:pathSel, alignOrigin:[0.5,0.5]`; keep an
   invisible `<path id="...">` as guide (`stroke:none`).
4. **Switching staggers/tweens on same targets** — `killTweensOf(targets)` first.
5. **file:// origin errors** are harmless (favicon) but real JS errors show in console — always check.
6. **Parallel agent generation**: give every agent the SAME style block + nav spec,
   one file each, verify all files exist afterward (agents sometimes return empty).

## Course Structure

```
<course-folder>/
  index.html          # hero (animated), grid of module cards, prev/next wired
  01-topic.html ... NN-topic.html
```

Module nav pattern:

```html
<nav class="topnav"><a href="index.html">COURSE</a>
  <span><a href="00-prev.html">← PREV</a> / <a href="NN-next.html">NEXT →</a></span></nav>
<!-- same links again in footer -->
```

## Templates

Copy-paste starting points in `templates/`:
- `module.html` — full single-module skeleton with one working demo
- `index.html` — course home with animated hero + card grid

## Verification checklist

- [ ] Opens via file:// with zero console errors (ignore favicon origin warning)
- [ ] Every demo animates without user input (or has explicit Play button)
- [ ] Replay buttons re-trigger correctly (click twice!)
- [ ] Reduced-motion shows static final states, not blank
- [ ] prev/next/index links resolve to real files
