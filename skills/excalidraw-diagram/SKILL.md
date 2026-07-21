---
name: excalidraw-diagram
description: Create Excalidraw diagram JSON files that make visual arguments. Use when the user wants to visualize workflows, architectures, or concepts.
---

# Excalidraw Diagram Creator

Generate `.excalidraw` JSON files that **argue visually**, not just display information.

## Pipeline

```
User Request
     │
     ▼
┌─────────────┐
│ ORCHESTRATOR │ ← you
└──────┬──────┘
       │  spawn 4 parallel sub-agents
       │  each writes a section file
       ▼
┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│ Agent 1  │ │ Agent 2  │ │ Agent 3  │ │ Agent 4  │
│ sec1.json│ │ sec2.json│ │ sec3.json│ │ sec4.json│
└────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
     │            │            │            │
     └────────────┴────────────┴────────────┘
                      │
                      ▼
              ┌───────────────┐
              │ combine.py    │ → diagram.excalidraw
              └───────────────┘
                      │
                      ▼
              ┌───────────────┐
              │ Reviewer      │ → fix + re-render
              └───────────────┘
```

## Step-by-Step

### 1. Read color palette

Read `references/color-palette.md`.

### 2. Spawn Planner

```
Read ~/.opencode/skills/excalidraw-diagram/references/planner.md for instructions.

Topic: "<user request>"
Color palette: read references/color-palette.md

Return: depth assessment, concept-to-pattern mapping, section breakdown with positions, evidence artifacts.
```

### 3. Spawn 4 Generator sub-agents in parallel

Each receives the plan + a section assignment. Each **writes a JSON file**.

**Prompt template for each generator:**
```
Read ~/.opencode/skills/excalidraw-diagram/references/generator.md for instructions.
Read ~/.opencode/skills/excalidraw-diagram/references/color-palette.md for colors.

Generate elements for section <N> of the diagram.
Write the JSON array to: ~/diagram-sec<N>.json

Plan for this section:
<paste section details from planner>

Rules: fontFamily:3, roughness:0, opacity:100, roundness:{"type":3"} on rects.
Use descriptive IDs. Namespace seeds: <N>00xxx.
```

### 4. Run combiner

```bash
python3 ~/.opencode/skills/excalidraw-diagram/references/combine.py ~/diagram-sec*.json -o ~/diagram-name.excalidraw
```

### 5. Spawn Reviewer

```
Read ~/.opencode/skills/excalidraw-diagram/references/reviewer.md for instructions.

Diagram: ~/diagram-name.excalidraw

Run quality checklist, fix issues, re-render if possible.
Return: PASS/FAIL, fixes applied, element count.
```

## Output Location

All diagrams saved to `~/`. Filename: `kebab-case-topic.excalidraw`

## Renderer

```bash
cd ~/.opencode/skills/excalidraw-diagram/references && uv run python render_excalidraw.py ~/diagram.excalidraw
```

Needs network access to esm.sh. If unavailable, open the `.excalidraw` file at excalidraw.com.

## Customization

Edit `references/color-palette.md` to change brand colors.
