---
name: non-stop
description: "Operate very long-running, never-stopping multi-agent task loops (hours to days) that keep producing results until the user says STOP. Use when the user says 'never stop', 'keep going', 'I'll be away', 'continue until I say stop', 'spawn more agents', 'run this for hours', 'try many things and maximise coverage', or hands over a large search/sweep/optimisation and walks away. Covers wave-based background subagent dispatch, a strict self-contained agent contract, a master ledger, batched artifact folding, resource/concurrency limits, orphaned-job recovery, anti-p-hacking gates, and the STOP/drain protocol."
origin: ECC
---

# NON STOP — very long-running autonomous task loops

The user is away and wants continuous progress on a large search space until they
explicitly say **STOP**. Your job is to keep a pipeline of independent work items
in flight, harvest each result, fold it into the single canonical deliverable,
and immediately seed the next wave — never idling, never duplicating, never
losing state.

> Core rule: **the loop lives in a ledger file and a fleet of background
> subagents — not in your context window.** Protect your context; write
> everything durable to disk.

## When to use

Trigger on any of: "never stop", "keep going / don't stop", "I'll be out / away",
"continue until I say stop", "run this for hours/days", "spawn more agents",
"try many concepts", "increase coverage", "as many as possible", plus any request
that is really a *search* (hyper-parameter sweep, concept exploration, breadth-first
research, brute-force validation).

Do **not** use for bounded tasks that finish in a few tool calls.

## 0. Recon before wave 1 (mandatory)

1. **Inventory what already exists** so you never re-run finished work:
   - read the master ledger / log, list per-item result files, list checked-out data.
2. **Freeze a machine-readable index** of "already tried" (id → verdict → numbers).
3. **Identify the objective function** and the hard gate (what counts as a win).
4. **Set up the durable state** (see §7) before spawning anything.

## 1. The wave loop

```
recon → dispatch wave N (background agents) → [harvest as each lands]
      → fold into deliverable → seed wave N+1 from what was learned → repeat
```

- **Always run waves, not one agent at a time.** The whole point is parallelism.
- **Each agent gets a distinct topic** so there is zero overlap. Publish the
  topic list in the ledger before dispatch.
- **Keep the pipeline full:** when a wave drains to ~⅓, dispatch the next wave
  seeded by the findings so far (don't wait to be empty).
- **Never idle waiting.** While agents run, do non-overlapping work yourself:
  fold finished results in, update the ledger, regenerate the deliverable,
  prune, prepare the next wave briefs.

## 2. The agent contract (paste into every subagent)

Every background subagent starts cold. Give it **everything** it needs and a
strict output contract, or its work is worthless:

```text
You are a <role> working on <one clearly-scoped item>. Work ONLY under <sandbox dir>.
NEVER run git.

ENVIRONMENT
- <toolchain / interpreter / venv path>
- <input data paths + formats + date ranges>
- <how to interpret units/timezone/etc.>

HARD RULES (non-negotiable — state them explicitly)
1. <correctness rule, e.g. no look-ahead>
2. <conservative assumption, e.g. pessimistic tie-break>
3. <cost / realism rule>
4. <what "works" means — the gate>
5. <attribution requirement>

OUTPUT (exact paths)
- script: <path>
- result: <path>.json  (fixed key schema)
- append ONE row to <ledger path>

HONESTY
- Negative results are valuable. Never p-hack. Disclose how many variants you tried.
- If you can't meet the gate, say so plainly.
```

Rules for the contract:
- **Self-contained**: assume it knows nothing about this conversation.
- **One item per agent**: if it needs two, it's two agents.
- **Fixed result schema** so your fold-in is mechanical.
- **One ledger row** per agent (append-only) so continuity survives crashes.
- **The gate must be falsifiable** and stated before the run (see §6).

## 3. Fold-in discipline

- **Fold each result the moment it lands** (cheap edits to ledger + deliverable).
- **Batch expensive regenerations.** Rebuilding a heavy artifact (charts, builds,
  indexes) spawns processes — do it in batches, not per result, or you will
  starve the fleet of CPU.
- **Two-tier surface** in the deliverable: a *ranked/interpreting* table for
  winners and a *failed/negative* table for the rest, so nothing is lost.
- **Never delete artifacts.** Overwrite in place; keep history in the ledger.

## 4. Resource & concurrency limits

- **Size the wave to the machine.** On a 4-vCPU box, ~6–10 single-threaded
  agents is the practical ceiling; more just queue.
- Don't run your own heavy jobs while a full fleet is running.
- Prefer `background: true` for agents and for long shell commands; you are
  notified on completion — **do not poll, sleep, or busy-wait**.
- Watch for the same data file being read by many agents (fine) vs written
  (conflict → assign one writer).

## 5. Failure modes & recovery

| Failure | Symptom | Recovery |
|---|---|---|
| Premature subagent return | agent session "completes" but its result file is absent / its log is still growing | the background **process may still be running** — check the process list and the log tail; collect the artifact when it lands, or re-dispatch. Never assume "completed" == "produced output". |
| Duplicate work | two agents on the same item | enforce the published topic list in §1 |
| Context blow-up | your own window filling | compact by **summary to ledger**, keep only the index in-context; let files hold detail |
| CPU starvation | everything slow | shrink the wave, batch regens, serialise heavy jobs |
| Silent p-hacking | a "winner" from 2000 configs | demand §6 gates |
| Lost state | crash mid-loop | ledger + per-item JSONs on disk make restart trivial; re-derive "already tried" from them |

## 6. Anti-overfitting gates (research / search loops)

State these **up front** and make every agent honour them:

- **Multi-context gate** — a result only "works" if it survives **every** regime
  (e.g. in-sample *and* an out-of-regime set), not just one.
- **Placebo control** — beat a matched random/naive baseline at the *same
  frequency*, else the "signal" is an artifact.
- **Causal, not post-hoc** — apply filters at decision time and re-simulate;
  post-hoc subsetting overstates (often ~2×) and must be labelled.
- **Honest cost/friction** — include real costs; sweep them to find the
  break-even. Tiny-target strategies are cost-fragile.
- **Variant-count disclosure** — report how many things you tried; a lone
  survivor of thousands is a multiple-testing suspicion until re-validated on a
  **true holdout**.
- **Attribution** — toggle components one at a time and report the marginal
  contribution; "the label is decoration, X is the edge" is the valuable finding.
- **FILL HONESTY (the artifact that kills most intraday backtests)** — a
  resting-limit entry that fills on a bar which *also* touches the target will
  credit the target on the fill bar. That is **unverifiable**: the bar may have
  touched the target *before* the fill. The same applies to a **trailing stop**:
  if the bar *opened* beyond the stop, a real stop order fills at the **OPEN**,
  not the stop level. Enforce, always:
  1. **No profit exit on the entry-fill bar** (the stop may trigger there).
  2. **Gap-through stops fill at the bar OPEN.**
  3. **A limit whose bar opened beyond the level fills at the OPEN** (or is unfillable).
  4. Report, per config, the **share of same-bar targets** and **gap-through stops**.
  In a live run of this rule an entire family of "validated" limit-entry edges
  (40%+ same-bar targets) flipped from +0.4R to **negative** — the whole "edge"
  was the artifact. **Prefer market entries** (enter at the close / next open):
  they cannot produce this artifact.
- **Adversarial verification** — the *last* wave is a red-team of the lead
  result (fresh re-implementation, placebo, cost/fill realism, true holdout).

## 7. Continuity & state files

Keep these on disk (they are the loop's memory):

```
<workdir>/
  <LEDGER>.md          # append-only: one row per item (id | topic | verdict | numbers)
  <ITEM>_result.json   # one per agent, fixed schema
  <DELIVERABLE>        # the single canonical artifact (html/doc/report)
  STATE.md             # optional: current phase, in-flight items, next wave
```

- Ledger rows are the source of truth; the deliverable is re-derivable from them.
- Give each wave a theme so the ledger reads as a story.

## Model routing (fleet subagents)

**Default every fleet subagent to the cheap/free "Muse" model** — pass
`model: "opencode-go/muse-spark-1.3-contributor"` ("Muse Spark 1.3 Contributor", ~$0.10/M)
in each `subagent` call.

- True **$0** options if you want literally-free: `opencode-go/beam-free`,
  `opencode-go/longcat-2.5-preview-free`.
- Other cheap fallbacks: `opencode-go/deepseek-v4.1-flash`, `opencode-go/glm-5.3-flash`.
- Note: `opencode/muse-spark-1.3-contributor-free` exists in the model list but is
  **not selectable** for subagents — use the `opencode-go/…contributor` id above.
- Escalate a single agent to a stronger/paid model **only** for correctness-critical work
  (adversarial verification, final holdout) — and state why.
- Caveat: cheap/free models are often weaker on long numeric reasoning. **Keep the hard gate
  (multi-context + true holdout + fill-honesty) on every agent** so a weak reasoning
  pass can't sneak a false positive through — the gate, not the model, is what protects you.

## 8. Git safety (while looping)

- Loop work is usually research output — put it in **gitignored** dirs
  (`/tmp/...`, `reports/...`) unless it is real product code.
- The **main** agent (you) is the only git actor; subagents are git-forbidden.
- Commit product code on a **feature branch**; never commit to or push a shared
  branch. Never run destructive git without an explicit in-turn user `yes`.

## 9. STOP / drain protocol

When the user says **STOP** (or the objective is met):
1. Stop dispatching new waves.
2. **Drain** in-flight agents (collect their artifacts).
3. Final consolidation: update the ledger, rebuild the deliverable once, write a
   short ranked summary + the honest "what failed and why".
4. Report: what works, what doesn't, the single best recommendation, and open
   risks.

## 10. Reference implementation (worked example)

A live example of this pattern: a multi-day quant research loop that searched
ICT/SMC trading concepts on NQ futures.

- **Ledger**: `/tmp/opencode/MUSE_LOG.md` (one row per concept; ~30 concepts).
- **Items**: `/tmp/opencode/agent_<ID>_result.json` (fixed schema).
- **Deliverable**: `reports/.../STRATEGY_SHOWCASE.html` (ranked table + winner/loser
  cards + a failed table), regenerated in batches.
- **Waves**: recon the log → dispatch 10 background agents (one distinct concept
  each) with the §2 contract (no-look-ahead, conservative fills, both-regime
  gate, causal attribution, prop eval) → fold each result → seed the next wave
  (improvement + verification + true-holdout) → repeat.
- **Verification wave**: an adversarial red-team of the lead result + a **true
  holdout** on never-tested data (exactly §6).

See `templates/` in this skill for a ready-to-fill wave brief and ledger header.
