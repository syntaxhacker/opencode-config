---
name: interactive-demo
description: Generate clean, interactive Vite + React + Bun demos and art-directed product/game sites that teach a concept or tell a product story. Use when asked to create a demo, build an interactive example, explain something with examples, or build a beautiful non-AI-slop website.
---

# Skill: interactive-demo

Generate clean, interactive Vite + React + Bun demos and art-directed product/game sites. Each concept gets its own section with a live working example — no slop, no filler, no template taste.

## When to Use

- "Create a demo for [library/concept]"
- "Build an interactive example of [X]"
- "Explain how [framework] works with a demo"
- "Teach [topic] with interactive examples"
- "Build a beautiful site / game / product experience"
- "Make it feel premium, not AI-generated"
- "No AI slop colors / no template look"

## Two Modes — Pick Before You Code

| | **Mode A — Concept demo** | **Mode B — Art-directed product/game** |
|---|---|---|
| Goal | Teach one library/API/concept | Tell a product story; game; campaign; interactive reference |
| Scope | Single page, one `App.tsx`, split demo/code panels | Multi-page app, feature folders, real content |
| Visuals | Documentation-like, dark/light toggle | One art direction, dark-only allowed, custom type/illustration |
| Content | 5–8 sections, live demos + snippets | Data-driven chapters/levels, quizzes, progress, reference |
| Complexity | Low | High; plan first, build in slices |
| Default for | “Explain X” | “Build the best site ever / no AI slop / game” |

**Mode A** keeps the rest of this document (Steps 1–6, split-panel demos, code snippets).
**Mode B** uses the **PREMIUM playbook** below. Do not force a product/game site into the single-file docs-demo shape.

## Workflow

### Step 1: Understand the Source

Research the target library/concept thoroughly:

1. **Web docs** — `webfetch` the README, docs, or official site
2. **Source code** — if available, explore the actual source to understand internals
3. **Key concepts** — identify 5-8 distinct concepts worth demonstrating

Use the `explore` agent for source code deep-dives. Always read real code — never guess APIs.

### Step 2: Plan Sections

Map out sections before coding. Each section must have:

- A **numbered title** (e.g., "3. How prepare() Works: Segmentation")
- A **short explanation** (2-4 sentences, no filler)
- A **live interactive demo** (not just code snippets)
- A **code snippet** showing the actual API (only when it clarifies)

Good section structure:
```
1. The Problem — why this exists, what was broken
2. The Idea — the core insight in one sentence + live demo
3-7. Individual concepts — one per section, each with its own demo
8. Real-world use case — ties it together
```

### Step 3: Scaffold the Project

Always use Vite + React + TypeScript + Bun:

```bash
cd /tmp
bunx create-vite@latest <demo-name> --template react-ts
cd <demo-name>
bun install
bun add <target-library>
bun add prismjs @types/prismjs
```

### Step 4: Write the Code

#### Design Principles — Mode A (Concept Demo)

These are for the single-page “teach a library” demo. For an art-directed product/game, use Part II instead.

- **Dark theme default.** Dark background, clean typography. Include a light mode toggle.
- **Split-panel layout.** Each section uses a two-column layout: live demo on the left, relevant code snippet on the right. Use the `Section` component (see below).
- **One concept per section.** Each section is self-contained.
- **Every section has a live demo.** Not just text — something the user can interact with.
- **Minimal UI.** No hero images, no decorative animations, no gradients. Content-first.
- **No comments in code.** The surrounding text IS the documentation.
- **No emoji in UI.** Only in console output if requested.

#### File Structure

```
src/
  App.tsx       — all sections and logic (single file is fine)
  index.css     — global styles
  main.tsx      — entry point (don't touch)
```

Keep it in one `App.tsx` unless it exceeds ~1500 lines.

#### CSS Style Guide

Use CSS custom properties with dark as the default (`:root`) and a `[data-theme="light"]` override. Toggle via `data-theme` attribute on `<html>`. In React: `document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light')`.

```css
/* Dark theme (default) */
:root {
  --bg: #0f1117;
  --bg2: #1a1d27;
  --text: #e2e4e9;
  --text2: #9ca3af;
  --text3: #6b7280;
  --border: #2d3140;
  --border2: #2d3140;
  --code-bg: #1e2130;
  --note-bg: #2a1f0a;
  --note-border: #d97706;
  --note-text: #fbbf24;
  --accent: #3b82f6;
  --shadow: 0 1px 3px rgba(0,0,0,0.3);
}

/* Light theme override */
[data-theme="light"] {
  --bg: #fafafa;
  --bg2: #fff;
  --text: #1a1a1a;
  --text2: #555;
  --text3: #999;
  --border: #e0e0e0;
  --border2: #e5e5e5;
  --code-bg: #f0f0f0;
  --note-bg: #fffbeb;
  --note-border: #f59e0b;
  --note-text: #78350f;
  --accent: #0066cc;
  --shadow: 0 1px 3px rgba(0,0,0,0.06);
}

/* Base — always use variables, never hardcode colors */
body { background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
#root { max-width: 1200px; margin: 0 auto; padding: 40px 24px 80px; }

/* Typography */
h1 { font-size: 32px; font-weight: 700; letter-spacing: -0.5px; }
h2 { font-size: 22px; margin: 56px 0 16px; border-bottom: 2px solid var(--border2); }
p { color: var(--text2); margin-bottom: 16px; }
code { font-size: 13px; background: var(--code-bg); padding: 2px 6px; border-radius: 4px; color: var(--text); }

/* Demo boxes */
.demo { background: var(--bg2); border: 1px solid var(--border); border-radius: 12px; padding: 24px; margin: 20px 0 32px; box-shadow: var(--shadow); }
.demo-label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; color: var(--text3); margin-bottom: 16px; }

/* Inputs */
textarea, input[type=text] { background: var(--bg); border: 1px solid var(--border); padding: 10px 12px; border-radius: 8px; font-family: 'SF Mono', monospace; font-size: 14px; color: var(--text); }
input[type=range] { accent-color: var(--accent); }

/* Buttons */
.btn { padding: 8px 16px; border-radius: 8px; font-size: 13px; font-weight: 600; border: none; cursor: pointer; }
.btn-primary { background: var(--text); color: var(--bg); }
.btn-outline { background: var(--bg2); color: var(--text); border: 1px solid var(--border); }

/* Result cards */
.result { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.result-card { background: var(--bg); border-radius: 8px; padding: 12px 16px; }
.result-card .num { font-size: 24px; font-weight: 700; font-family: 'SF Mono', monospace; color: var(--text); }

/* Notes/callouts */
.note { background: var(--note-bg); border-left: 3px solid var(--note-border); padding: 12px 16px; border-radius: 0 8px 8px 0; margin: 16px 0; color: var(--note-text); }

/* Theme toggle button */
.theme-toggle { background: var(--bg2); border: 1px solid var(--border); border-radius: 8px; padding: 6px 14px; font-size: 13px; font-weight: 600; cursor: pointer; color: var(--text); }

/* Split-panel layout: demo left, code right */
.split-section { margin-bottom: 48px; }
.section-header { margin-bottom: 20px; }
.section-header h2 { font-size: 20px; font-weight: 700; color: var(--text); margin-bottom: 8px; display: flex; align-items: center; gap: 8px; }
.section-num { color: var(--accent); font-family: 'SF Mono', monospace; font-size: 16px; }
.section-header p { color: var(--text2); font-size: 14px; line-height: 1.6; max-width: 700px; }
.split-panel { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; align-items: start; }
.split-left { background: var(--bg2); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; }
.split-right { border: 1px solid #3e3d32; border-radius: 10px; overflow: hidden; background: #272822; }
.panel-label { font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.2px; color: var(--text3); padding: 12px 16px 0; }
.split-right .panel-label { color: #75715e; }
.demo-inner { padding: 16px; }
.code-block { padding: 16px; overflow-x: auto; background: #272822; }
.code-block pre { margin: 0; }
.code-block code { font-family: 'SF Mono', 'Cascadia Code', Consolas, monospace; font-size: 12.5px; line-height: 1.7; color: #f8f8f2; background: none; padding: 0; white-space: pre; display: block; }
.code-block .token.comment,.code-block .token.prolog,.code-block .token.doctype,.code-block .token.cdata { color: #75715e; }
.code-block .token.punctuation { color: #f8f8f2; }
.code-block .token.property,.code-block .token.tag,.code-block .token.boolean,.code-block .token.number,.code-block .token.constant,.code-block .token.symbol,.code-block .token.deleted { color: #ae81ff; }
.code-block .token.selector,.code-block .token.attr-name,.code-block .token.string,.code-block .token.char,.code-block .token.builtin,.code-block .token.inserted { color: #e6db74; }
.code-block .token.operator,.code-block .token.entity,.code-block .token.url { color: #f8f8f2; }
.code-block .token.atrule,.code-block .token.attr-value,.code-block .token.keyword { color: #f92672; }
.code-block .token.function,.code-block .token.class-name { color: #a6e22e; }
.code-block .token.regex,.code-block .token.important,.code-block .token.variable { color: #fd971f; }
.code-block .token.parameter { color: #fd971f; }

@media (max-width: 900px) {
  .split-panel { grid-template-columns: 1fr; }
}
```

#### Section Component

Every section uses a reusable `Section` component that renders a split-panel layout (demo left, code right):

```tsx
import Prism from 'prismjs'
import 'prismjs/components/prism-javascript'

function CodeBlock({ code }: { code: string }) {
  const html = useMemo(() => {
    const grammar = Prism.languages.javascript
    const tokens = Prism.tokenize(code, grammar) as (string | Prism.Token)[]
    return tokens.map((token) => {
      if (typeof token === 'string') return token
      const cls = `token ${token.type}`
      const content = Array.isArray(token.content)
        ? token.content.map((t) => typeof t === 'string' ? t : `<span class="token ${(t as Prism.Token).type}">${(t as Prism.Token).content}</span>`).join('')
        : String(token.content)
      return `<span class="${cls}">${content}</span>`
    }).join('')
  }, [code])

  return (
    <div className="code-block">
      <pre><code dangerouslySetInnerHTML={{ __html: html }} /></pre>
    </div>
  )
}

function Section({ num, title, description, children, code }: {
  num: number; title: string; description: string;
  children: React.ReactNode; code: string
}) {
  return (
    <section className="split-section">
      <div className="section-header">
        <h2><span className="section-num">{num}.</span> {title}</h2>
        <p>{description}</p>
      </div>
      <div className="split-panel">
        <div className="split-left">
          <div className="panel-label">Live Demo</div>
          {children}
        </div>
        <div className="split-right">
          <div className="panel-label">Code</div>
          <CodeBlock code={code} />
        </div>
      </div>
    </section>
  )
}
```

Usage:
```tsx
<Section
  num={1}
  title="Basic Counter"
  description="Each call creates independent private state via closures."
  code={`function createCounter() {
  let count = 0
  return {
    increment: () => ++count,
    get: () => count
  }
}`}
>
  <CounterDemo />
</Section>
```

#### Interactive Patterns

Use these proven patterns for demos:

| Pattern | When to use | Implementation |
|---------|-------------|---------------|
| **Slider** | Adjust a parameter and see results live | `<input type="range">` + `useState` |
| **Drag-to-resize** | Show how output changes with width/size | Custom `useDragResize` hook with `mousedown`/`mousemove` |
| **Draggable element** | Move something and see side effects | `mousedown` + `mousemove` + `mouseup` with offset tracking |
| **Editable text** | User types input, see processed output | `<textarea>` + `onChange` |
| **Toggle** | Show/hide a feature or comparison | `useState(false)` + button toggle |
| **Benchmark button** | Run a timed comparison | `performance.now()` before/after |
| **Step-through** | Click through pipeline stages | `useState(stepIndex)` + conditional rendering |
| **Mapping table** | Show how API X maps to concept Y | HTML `<table>` with `.mapping-table` CSS class |
| **Comparison grid** | Side-by-side comparison of two approaches | 2-column CSS grid with `.comparison-card` items |
| **Live log output** | Show sequential events with timestamps | Array of `{ time, msg, type }` rendered in a scrollable container |
| **Gantt/timeline** | Show scheduling or execution over time | Absolutely-positioned divs inside a relative container |
| **CPU/core bars** | Show utilization across cores | Array of progress bars, driven by `useInterval` |
| **Animated ring/orbit** | Show cyclical process (event loop phases) | Absolutely-positioned nodes around a circle using trigonometry |
| **Stack push/pop** | Visualize call stack or undo history | `transform: translateY` + `scaleY` with `@keyframes` enter/exit |
| **Queue animation** | Show items entering/leaving a queue | `transform: translateX` + opacity with `@keyframes` |
| **Code editor highlight** | Show which line of code is executing | Line-level background color change on active line |
| **Terminal console** | Show sequential output with typing effect | Dark background, monospace font, `border-right` blink animation |
| **Progressive timeline** | Step through events sequentially | Vertical timeline with dots, `opacity` + `translateY` reveal per step |
| **Quiz/game** | Test user understanding interactively | Click-to-order items, correct/wrong shake animation |
| **Floating particles** | Ambient background effect (use sparingly) | Fixed-position container with `pointer-events: none`, random `@keyframes` |

#### Custom Hooks to Reuse

**Drag resize** (drag right edge of a container):
```tsx
function useDragResize(initial = 320, min = 60, max = 700) {
  const [w, setW] = useState(initial)
  const active = useRef(false)
  const startX = useRef(0)
  const startW = useRef(0)

  const onDown = (e: React.MouseEvent) => {
    e.preventDefault()
    active.current = true
    startX.current = e.clientX
    startW.current = w
    const onMove = (e: MouseEvent) => {
      if (!active.current) return
      setW(Math.max(min, Math.min(max, startW.current + e.clientX - startX.current)))
    }
    const onUp = () => {
      active.current = false
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('mouseup', onUp)
    }
    window.addEventListener('mousemove', onMove)
    window.addEventListener('mouseup', onUp)
  }
  return { width: w, onDown, setWidth: setW }
}
```

**Draggable position** (move an element freely):
```tsx
function useDragPosition(initial = { x: 40, y: 20 }) {
  const [pos, setPos] = useState(initial)
  const dragging = useRef(false)
  const offset = useRef({ x: 0, y: 0 })

  const onDown = (e: React.MouseEvent) => {
    e.preventDefault()
    offset.current = { x: e.clientX - pos.x, y: e.clientY - pos.y }
    dragging.current = true
    const onMove = (e: MouseEvent) => {
      if (!dragging.current) return
      setPos({ x: e.clientX - offset.current.x, y: e.clientY - offset.current.y })
    }
    const onUp = () => {
      dragging.current = false
      window.removeEventListener('mousemove', onMove)
      window.removeEventListener('mouseup', onUp)
    }
    window.addEventListener('mousemove', onMove)
    window.addEventListener('mouseup', onUp)
  }
  return { pos, dragging, onDown }
}
```

#### Animation Patterns

When animations help teach a concept (event loop phases, stack operations, execution order), use CSS `@keyframes` — not JS animation libraries. Keep them subtle and purposeful.

**Key principles:**
- Always use `cubic-bezier(0.4, 0, 0.2, 1)` for smooth, natural easing
- Use `transform` and `opacity` for animations (GPU-accelerated, no layout thrash)
- Never animate `width`, `height`, `top`, `left` directly — use `transform` instead
- Use `transition: all 0.3s` on interactive elements for smooth state changes

**Reusable CSS animations:**

```css
/* Stack push: frame slides in from above */
@keyframes stack-push {
  0% { transform: translateY(-20px) scaleY(0.8); opacity: 0; }
  100% { transform: translateY(0) scaleY(1); opacity: 1; }
}

/* Queue add: item slides in from right */
@keyframes queue-add {
  0% { transform: translateX(30px); opacity: 0; }
  100% { transform: translateX(0); opacity: 1; }
}

/* Queue dequeue: item slides out to left */
@keyframes queue-dequeue {
  0% { transform: translateX(0); opacity: 1; }
  100% { transform: translateX(-40px); opacity: 0; }
}

/* Wrong answer shake */
@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-8px); }
  75% { transform: translateX(8px); }
}

/* Blinking cursor for terminal */
.typing { border-right: 2px solid var(--accent); animation: blink 0.8s step-end infinite; }
@keyframes blink { 50% { border-color: transparent; } }

/* Pulse glow for active elements */
.pulse { animation: pulse-glow 2s ease-in-out infinite; }
@keyframes pulse-glow {
  0%, 100% { box-shadow: 0 0 5px rgba(99,102,241,0.2); }
  50% { box-shadow: 0 0 25px rgba(99,102,241,0.6); }
}

/* Spinning dashed ring (event loop) */
.loop-ring { border: 2px dashed var(--border); animation: ring-spin 60s linear infinite; }
@keyframes ring-spin { to { transform: translate(-50%, -50%) rotate(360deg); } }
```

**Triggering animations from React:**

```tsx
// Add entering class, remove it after animation completes
const pushFrame = (name: string) => {
  const id = nextId()
  setStack(prev => [...prev, { id, name, entering: true }])
  setTimeout(() => setStack(prev => prev.map(f => f.id === id ? { ...f, entering: false } : f)), 350)
}

// In JSX:
<div className={`stack-frame ${frame.entering ? 'entering' : ''}`} />
```

**Circular/orbital layout for cyclical processes:**

```tsx
const RADIUS = 150
const ANGLE_START = -90
const ANGLE_STEP = 360 / phases.length

{phases.map((phase, i) => {
  const angle = (ANGLE_START + i * ANGLE_STEP) * (Math.PI / 180)
  const x = centerX + RADIUS * Math.cos(angle)
  const y = centerY + RADIUS * Math.sin(angle)
  return <div style={{ position: 'absolute', left: x, top: y }} />
})}
```

### Step 5: Run and Verify

```bash
bun run --bun vite
```

Check for:
- No console errors
- All interactive elements work
- Text is readable and concise
- No unnecessary complexity

### Step 6: Present to User

Return:
- The local URL (http://localhost:5173)
- A brief summary of sections covered
- Any notable interactive features

## Part II — Art-Directed Product/Game Sites (PREMIUM Playbook)

Use this when the request is not “explain this API” but “build something beautiful”, “make it the best site ever”, “no AI slop”, “a game”, or a multi-page product experience.

### 0. The rule

**Plan before pixels. Do not start app code until design lock + content outline + engine/game brief exist.**

The order that worked:

```
product decisions → docs → design lock → content briefs → engine briefs → free-agent content
→ vertical slice → full build → screenshots → accessibility/performance → commit
```

### 1. Lock product decisions first

Write a small table before designing:

| Decision | Example |
|---|---|
| Name | PREMIUM |
| Audience | Beginner → intermediate + light advanced |
| Scope | 24 chapters, 5 acts |
| Market context | India first |
| Tone | Dry desk comedy; serious math |
| Platform | Independent app, fresh repo |
| Theme | Dark only — Midnight Ledger |

If the user says **independent app**, do not read or reuse the existing app. Create a fresh folder outside it, `git init`, and build from zero.

### 2. Write the planning docs before the UI

Create and maintain:

- `README.md` — promise, run commands, routes, status
- `docs/TODO.md` — living checklist; update after every session
- `docs/DESIGN.md` — palette, type, layout, wireframes, components, motion, no-slop audit
- `docs/CURRICULUM.md` or `docs/CONTENT.md` — chapters/levels/sections and what each teaches
- `docs/TECH.md` — stack, data model, engine, tests, deploy
- `docs/briefs/` — self-contained briefs for content/engine agents
- `docs/reviews/` — accuracy and design review notes

**Do not** let the TODO become fiction. Tick items only when build/lint/test/screenshot pass.

### 3. Design lock — one art direction, not a template

Decide these before writing components:

1. **Name + one-line rule.** Example: “Midnight Ledger — an editorial trading desk after hours. Data is the hero; the accent is earned.”
2. **Palette with semantic jobs.** One primary accent, one alarm, one warning, one info. No rainbow.
3. **Type pairing.** Display + body + data mono. Example: Fraunces + Inter + IBM Plex Mono.
4. **Layout grid.** 12 columns, 1240px max, 24px gutters, 1px borders, radii 8/12/16.
5. **Five wireframes.** Landing, map/index, detail/lesson, game/dashboard, reference.
6. **Component inventory.** Buttons, inputs, panels, tables, chips, progress, modal, toast, empty/loading/error.
7. **Motion rules.** 120/180/240ms; purposeful; `prefers-reduced-motion`.
8. **No-AI-slop audit.** See §9.

**Proven palette — “Midnight Ledger”:**

| Token | Hex | Role |
|---|---|---|
| `--ink` | `#070A0D` | page background |
| `--surface` | `#0D1319` | panels |
| `--surface-2` | `#141D25` | raised panel |
| `--line` | `#22323F` | 1px borders |
| `--text` | `#EAF2F8` | primary text |
| `--text-muted` | `#91A3B3` | secondary text |
| `--mint` | `#59E3B1` | primary accent, profit |
| `--coral` | `#FF6B6B` | loss, risk, danger |
| `--amber` | `#F4C95D` | time, premium, warning |
| `--sky` | `#6FA8FF` | selection, info |

**Layout patterns that worked:**

- Asymmetric landing: 5/7 split, interactive payoff canvas on the right — not a centered gradient hero.
- Chapter: 5/7 split, lesson left, lab right, quiz under lesson; mobile order = lesson → lab → quiz.
- Game: HUD top, ticket left, risk panel right, chart center.
- Reference: 3-column nav / prose / on-this-page.
- One border per section; no nested bordered cards; no glass.

**Type scale:** display 56–72, H1 44, H2 32, H3 24, body 16/1.65, micro 12, data 13 mono. Tabular numbers always.

### 4. Content as data, not hardcoded pages

For a 24-chapter game, hardcoding each page is dead code by chapter 6. Use a typed data file:

```ts
type Chapter = {
  id: string; act: number; title: string; kicker: string;
  subtitle: string; minutes: number; hook: string;
  objectives: string[]; beats: { title: string; body: string }[];
  oneRule: string; deskNote: string;
  lab: LabConfig;
  quiz: QuizQuestion[];
};
```

```ts
type LabConfig =
  | { kind: 'contract' }
  | { kind: 'payoff'; type: 'call' | 'put'; side: 'buy' | 'sell'; strike: number; premium: number }
  | { kind: 'greeks'; focus: 'theta' | 'vega' | 'delta' | 'gamma' | 'all' | 'pricing' }
  | { kind: 'strategy'; preset: StrategyPreset }
  | { kind: 'risk'; mode: 'sizing' | 'margin' | 'portfolio' }
  | { kind: 'expiry' } | { kind: 'assignment' } | { kind: 'execution' } | { kind: 'cost' }
  | { kind: 'riskdesk' };
```

Then the page shell is generic: header → lesson → `LabRenderer` → quiz → progress. The content changes, the shell does not.

### 5. Use free agents for content, not for taste

Free models are good at **structured content JSON** and outlines. They are not the art director and should not own final layout, palette, or integration.

Working IDs (opencode):

```text
opencode/deepseek-v4.1-flash-free
opencode/nemotron-3.5-super-vl-free
opencode/pulse-alpha-free
```

Rules:

1. Split content into independent files (`chapters-act1-2.json`, `chapters-act3-5.json`, `field-guide.json`).
2. Give each agent a **strict schema**, exact file path, hard rules (no git, no existing app, no other files).
3. Use `background: true`; do not poll.
4. Validate output before integration:
   ```bash
   python3 -c "import json; d=json.load(open('src/content/chapters.json')); print(len(d))"
   ```
5. Review arithmetic, labels, and tone yourself. Agents will produce plausible errors.
6. If a free model fails, returns malformed JSON, or is quota-blocked, do the work yourself — do not block the build.

### 6. Build architecture for a real experience

Stack that worked:

- Vite + React + TypeScript
- Tailwind CSS v4 + CSS custom properties (`@theme`)
- Zustand + local persistence
- React Router
- Custom SVG for payoff/strategy charts; no chart library needed for the hero
- Pure TS engine (`lib/`) for pricing, payoff, RNG, risk, scoring
- Vitest + Testing Library
- Independent repo, small commits

Suggested tree:

```
src/
  app/            # routes, shell
  design/         # tokens
  content/        # chapters, field guide, types
  lib/            # blackScholes, strategy, rng, options
  components/     # labs, charts, UI
  pages/          # Landing, Learn, Chapter, Play, Guide
  state/          # zustand
```

Route map that worked:

```
/                 landing
/learn            chapter map
/learn/:id        chapter + lab + quiz
/play             game hub
/play/risk-desk   20-day campaign
/play/expiry-arena
/play/sandbox
/play/daily
/guide            searchable field guide
```

### 7. Build a vertical slice first

Before 24 chapters:

1. Landing with the real hero interaction
2. One chapter shell + one lab + one quiz
3. Progress persistence
4. Mobile layout
5. Build/lint/test/screenshot

Only then expand. The vertical slice catches the design language and shell problems while they are cheap to fix.

### 8. Verification is part of the design

A screenshot is part of done. Run:

```bash
bun run build
bun run lint
bun run test
```

Then:

- Lighthouse on landing + reference page: Accessibility / Best Practices / SEO ≥ 90 (aim 100).
- Desktop screenshot at 1440px.
- Mobile screenshot at 390px.
- Route smoke test: `/`, `/learn`, `/learn/24`, `/play`, `/play/risk-desk`, `/guide`.
- No console errors.
- Check contrast after dark palette: `#5E7182` on `#0D1319` fails; `#7F93A4` passes.
- Check that base `a { color: inherit }` is inside `@layer base`, or it will override Tailwind `text-*` utilities.
- Check `aria-label` does not hide visible wordmark text from accessible name.

### 9. No-AI-slop audit

**Banned:**
- Purple → pink gradients
- Glassmorphism
- Generic 3D blobs / stock AI people / stock “finance” photos
- Emoji as primary icons
- Centered hero with gradient text
- “Unlock the power of…” copy
- Fake urgency, fake testimonials, fake counters
- Rainbow chart palette
- 24px radius on everything
- Autoplay carousels
- Dark patterns / casino flashing

**Required:**
- One accent with a semantic job
- Custom type pairing (display + body + data mono)
- Custom line illustration or data visualization
- 1px borders, 8pt spacing, editorial hierarchy
- Real content with specific nouns, not lorem ipsum
- Meaningful motion only
- Accessible by default: contrast, focus, keyboard, reduced motion, color-blind-safe labels
- A footer/disclaimer when the subject involves money, health, or risk

### 10. Launch checks (do not skip)

- Re-verify current rates/rules (STT, margin, lot sizes, settlement, tax) against primary sources.
- Legal review for certificates, claims, disclaimers.
- Playwright critical flows + axe.
- Privacy-friendly analytics.
- Deploy + domain + OG images.
- Keep a “known limitations” section in the README/TODO.

### 11. What made PREMIUM feel non-AI

- A real art direction (“Midnight Ledger”), not a component-library default.
- One accent used with meaning; coral only for risk/loss.
- Editorial typography and generous spacing; numbers in mono.
- Custom payoff charts and contract builder, not stock illustrations.
- Content depth: 24 chapters, 72 quiz questions, 60 glossary terms, 20 strategies.
- Humor in the copy, seriousness in the math.
- Defined-risk game mechanics, not a fake “win big” loop.
- Verification screenshots and Lighthouse, not vibes.

## Anti-Patterns to Avoid

**Universal**

- **Don't add comments to code.** The prose around it explains everything.
- **Don't use emoji in the UI.** Keep it clean and professional.
- **Don't add gratuitous animations.** Only animate when it teaches something or supports the art direction. Avoid decorative noise.
- **Don't explain what you're going to do.** Just build it.
- **Don't copy marketing language** from the library's README. Explain in your own words.
- **Don't guess APIs.** Always verify against real source code or docs.
- **Don't use `<` or `>` in JSX text.** Escape them as `{'<'}` and `{'>'}` to avoid parse errors.
- **Don't use bare numbers in JSX inline styles.** Always include units as strings: `padding: '8px'`, not `padding: 8`. Vite's OXC parser will reject bare numbers.

**Mode A only — concept demo**

- **Don't hardcode only one theme.** Support dark + light with a toggle.
- **Don't create multiple files** unless the component count warrants it.
- **Don't add a footer with links** unless the user asks.

**Mode B only — art-directed product/game**

- **Don't use a component-library default as the design.** Art-direction is the product.
- **Don't ship a centered gradient hero with generic copy.**
- **Don't use more than one primary accent** or a rainbow chart palette.
- **Don't use glassmorphism, stock AI art, or fake 3D blobs.**
- **Don't start coding before design lock + content outline.**
- **Don't let free agents own final layout, palette, or integration.** They write content; you own taste.
- **Don't ship without screenshots at 1440px and 390px.**
- **Don't claim “done” before build, lint, tests, Lighthouse, and route smoke test.**

**Dark-only is allowed in Mode B** when the art direction calls for it. Contrast, focus, and accessibility are still mandatory. Do not add a light toggle just to satisfy a rule.

## Multi-Topic Tabs

When a demo covers multiple related topics (e.g., "Threads vs Processes vs CPU"), use tab navigation to organize them:

```tsx
const [tab, setTab] = useState<'topic1' | 'topic2'>('topic1')

<div className="tabs">
  <button className={`tab ${tab === 'topic1' ? 'active' : ''}`} onClick={() => setTab('topic1')}>Topic 1</button>
  <button className={`tab ${tab === 'topic2' ? 'active' : ''}`} onClick={() => setTab('topic2')}>Topic 2</button>
</div>
{tab === 'topic1' && <Topic1Tab />}
{tab === 'topic2' && <Topic2Tab />}
```

Each tab should have 3-5 sections with its own intro paragraph. Tabs are preferable over one extremely long scrolling page.

## Quality Checklist

- [ ] Dark theme by default, clean design — looks like documentation, not a landing page
- [ ] Every section teaches one concept
- [ ] Every section has a live, interactive demo
- [ ] Explanations are 2-4 sentences, no filler
- [ ] Code snippets are minimal and annotated
- [ ] No comments in JSX/TSX code
- [ ] Works in the browser without errors
- [ ] All interactive elements are wired up
- [ ] Text reads like a tutorial, not a README

### Mode B quality checklist — art-directed product/game

- [ ] Product decisions locked before code
- [ ] Design doc: palette with semantic jobs, type pairing, grid, wireframes, components, motion
- [ ] One art direction; no component-library default look
- [ ] Content is data-driven, not 24 hardcoded pages
- [ ] Every chapter/level has a lab or meaningful interaction
- [ ] Mobile layout checked at 390px
- [ ] Desktop layout checked at 1440px
- [ ] Build + lint + unit tests green
- [ ] Lighthouse Accessibility / Best Practices / SEO ≥ 90
- [ ] Route smoke test on all major routes
- [ ] No console errors
- [ ] Contrast checked on dark palette
- [ ] No AI-slop audit items present
- [ ] Current rates/rules/legal items listed as launch checks, not silently assumed
- [ ] README has run commands, routes, and known limitations
- [ ] `docs/TODO.md` reflects reality

## Example Output Structure

```
http://localhost:5173/

1. The Problem — why this library exists
2. The Idea — the core insight + drag-to-resize demo
3. Concept A — slider demo showing X
4. Concept B — editable text demo showing Y
5. Concept C — draggable element demo showing Z
6. Performance — benchmark button comparing old vs new
7. Real-World Use Case — ties concepts together
```

Each section: ~20 lines of prose + 1 interactive demo + 1 code snippet (optional).
