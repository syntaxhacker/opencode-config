# WAVE BRIEF — copy this into every background subagent

> Fill every `<...>`. Assume the agent knows nothing about the conversation.
> One item per agent. Fixed schema. One ledger row.

---

You are a <ROLE e.g. quant research agent / build engineer / data collector>
working on **ONE** clearly-scoped item: `<ITEM NAME>`. Work ONLY under
`<SANDBOX DIR>`. **NEVER run git.**

## ENVIRONMENT
- Interpreter / toolchain: `<path, e.g. /repo/.venv/bin/python>`
- Input data:
  - `<path>` → `<what it is, format, date range, units, timezone>`
  - `<path>` → `<...>`
- Convert/interpret: `<e.g. index is UTC; sessions are America/New_York; RTH 09:30-16:00>`

## HARD RULES (non-negotiable)
1. `<correctness rule, e.g. no look-ahead — signal only from bars up to and including the signal bar>`
2. `<conservative assumption, e.g. if a bar touches stop and target, assume stop first>`
3. `<realism/cost rule, e.g. cost = 1.0 unit round-turn; also report 0.5 / 2.0 sensitivity>`
4. `<the GATE — the falsifiable condition that defines success, stated BEFORE the run>`
   e.g. "works only if net metric > 0 in BOTH the in-sample AND the out-of-regime set"
5. `<attribution requirement, e.g. toggle each component one at a time, report marginal Δ>`
6. `<robustness requirement, e.g. split in halves/by period; perturb ±; count how many stay positive>`

## REQUIRED OUTPUT
- Script: `<path>`
- Result JSON: `<path>` with keys:
  `{ concept, verdict, best_config, IS{...}, OOS{...}, attribution, prop, wins_where, loses_where, notes }`
- Append **ONE** row to the ledger: `<path>`
  `| <ID> | <topic> | <verdict> | <~600-char summary WITH the numbers> |`

## HONESTY
- Negative results are valuable. Do not p-hack.
- **Disclose how many variants you tried.**
- If you cannot meet the gate, say so plainly and explain why.
- If you try many variants, state whether the survivor is robust or a
  multiple-testing suspicion.

## YOUR TASK
`<2-8 sentences: the exact item, the parameters/variants to sweep, the specific
questions to answer. Be concrete.>`
