# ECC Reference — Agents, Commands & Skills

## Agents (31)

Invoke with `@<agent>` in TUI or via commands that route to them.

### Primary

| Agent | Invoke | Tools | Use Case |
|-------|--------|-------|----------|
| **build** | default `Tab` agent | read, write, edit, bash, changed-files | General development |

### Planning & Architecture

| Agent | Invoke | Example | Output |
|-------|--------|---------|--------|
| **planner** | `@planner plan this...` | `@planner break the auth system into steps` | → reads codebase → produces numbered implementation plan with dependencies, risks, file list (2-5s) |
| **architect** | `@architect design...` | `@architect design a microservices split` | → analyzes current structure → outputs architecture diagram proposal, interface contracts, migration order (3-8s) |

### Review

| Agent | Invoke | Example | Output |
|-------|--------|---------|--------|
| **code-reviewer** | `@code-reviewer review this` | `@code-reviewer review @src/api/handler.ts` | → reads file → returns issues grouped by severity (critical/high/medium/low) with line refs and fix suggestions (3-10s) |
| **security-reviewer** | `@security-reviewer audit` | `@security-reviewer check @src/auth/login.ts` | → scans for OWASP top 10, injection, XSS, auth flaws → returns risk table with CVE-like entries and remediation (5-15s) |
| **python-reviewer** | `@python-reviewer check` | `@python-reviewer check @src/models.py` | → PEP 8 compliance, type hints, anti-patterns, performance issues (3-10s) |
| **go-reviewer** | `@go-reviewer review` | `@go-reviewer review @internal/api/handler.go` | → idiomatic Go, error handling, concurrency safety (3-10s) |
| **rust-reviewer** | `@rust-reviewer review` | `@rust-reviewer review @src/lib.rs` | → ownership, lifetimes, unsafe blocks, clippy warnings (3-10s) |
| **java-reviewer** | `@java-reviewer review` | `@java-reviewer review @src/main/Service.java` | → Spring Boot patterns, JPA, thread safety, exception handling (3-10s) |
| **kotlin-reviewer** | `@kotlin-reviewer review` | `@kotlin-reviewer check @src/ViewModel.kt` | → coroutine safety, Compose best practices, null safety (3-10s) |
| **cpp-reviewer** | `@cpp-reviewer review` | `@cpp-reviewer check @src/engine.cpp` | → memory safety, modern C++ idioms, const correctness (3-10s) |
| **php-reviewer** | `@php-reviewer review` | `@php-reviewer check @src/UserController.php` | → PSR-12, type system, Eloquent patterns, SQL injection (3-10s) |
| **typescript-reviewer** | `@typescript-reviewer review` | `@typescript-reviewer check @src/components/Button.tsx` | → type safety, strict mode, discriminated unions, any usage (3-10s) |
| **django-reviewer** | `@django-reviewer review` | `@django-reviewer check @myapp/views.py` | → DRF patterns, ORM queries, migration safety (3-10s) |
| **fsharp-reviewer** | `@fsharp-reviewer review` | `@fsharp-reviewer check @src/Domain.fs` | → discriminated unions, computation expressions, type safety (3-10s) |
| **mle-reviewer** | `@mle-reviewer review` | `@mle-reviewer check @training/pipeline.py` | → model evals, serving, monitoring, data leakage (5-15s) |
| **database-reviewer** | `@database-reviewer review` | `@database-reviewer check schema.sql` | → query plans, indexes, N+1, normalization, migrations (3-10s) |

### Build & Fix

| Agent | Invoke | Example | Output |
|-------|--------|---------|--------|
| **build-error-resolver** | `@build-error-resolver fix` | `@build-error-resolver fix the ts errors` | → reads compiler output → applies minimal diffs to fix each error, one commit per fix (5-20s) |
| **go-build-resolver** | `@go-build-resolver fix` | `@go-build-resolver fix go build` | → reads `go build` errors → fixes imports, types, signatures (5-15s) |
| **rust-build-resolver** | `@rust-build-resolver fix` | `@rust-build-resolver fix cargo build` | → reads cargo errors → fixes lifetimes, trait bounds, feature flags (5-20s) |
| **java-build-resolver** | `@java-build-resolver fix` | `@java-build-resolver fix mvn compile` | → reads Maven/Gradle errors → fixes deps, classpath, generics (5-20s) |
| **kotlin-build-resolver** | `@kotlin-build-resolver fix` | `@kotlin-build-resolver fix gradle build` | → reads Kotlin compiler errors → fixes type mismatches, visibility, DSL config (5-20s) |
| **cpp-build-resolver** | `@cpp-build-resolver fix` | `@cpp-build-resolver fix cmake build` | → reads CMake/compiler errors → fixes linker, templates, includes (5-20s) |
| **django-build-resolver** | `@django-build-resolver fix` | `@django-build-resolver fix migrate` | → fixes migrations, collectstatic, dependency issues (5-15s) |
| **pytorch-build-resolver** | `@pytorch-build-resolver fix` | `@pytorch-build-resolver fix cuda error` | → CUDA version mismatches, tensor shape, device placement (5-20s) |

### Testing

| Agent | Invoke | Example | Output |
|-------|--------|---------|--------|
| **tdd-guide** | `@tdd-guide test this` | `@tdd-guide write tests for auth service` | → writes failing test first (RED) → implements (GREEN) → refactors → reports coverage (10-30s) |
| **e2e-runner** | `@e2e-runner e2e this` | `@e2e-runner write e2e for login flow` | → generates Playwright tests → runs them → reports pass/fail with screenshots (15-45s) |

### Cleanup & Docs

| Agent | Invoke | Example | Output |
|-------|--------|---------|--------|
| **refactor-cleaner** | `@refactor-cleaner clean` | `@refactor-cleaner find dead code in src/` | → scans for unused exports, dead branches, duplicate functions → proposes deletions (5-15s) |
| **doc-updater** | `@doc-updater update docs` | `@doc-updater document @src/api/` | → reads files → writes/updates README, JSDoc, inline docs (5-20s) |
| **docs-lookup** | `@docs-lookup find docs` | `@docs-lookup how does Prisma batch update work` | → queries Context7 MCP → returns API docs with code examples (3-8s) |

### Operations

| Agent | Invoke | Example | Output |
|-------|--------|---------|--------|
| **loop-operator** | `@loop-operator` | `@loop-operator run loop: train model with hyperparam search` | → starts autonomous loop with checkpoints, monitors progress, intervenes on stalls (varies) |
| **harness-optimizer** | `@harness-optimizer tune` | `@harness-optimizer optimize my config` | → audits opencode.json → recommends model routing, permissions, cost settings (5-15s) |

---

## Commands (35)

Type `/command` in TUI. Arguments after the command name are passed as `$ARGUMENTS`.

### Core Workflow

| Command | Syntax | What it does | Timeline |
|---------|--------|-------------|----------|
| `/plan` | `/plan add user auth` | Spawns `planner` agent → reads project → outputs implementation plan with steps, files, risks | 3-10s |
| `/tdd` | `/tdd implement cart` | Spawns `tdd-guide` → RED (write failing test) → GREEN (implement) → IMPROVE (refactor) → coverage report | 15-45s |
| `/code-review` | `/code-review @src/api.ts` | Spawns `code-reviewer` → reads file → returns categorized issues with line refs | 3-10s |
| `/security` | `/security @src/auth/` | Spawns `security-reviewer` → scans for OWASP top 10 → risk table with remediation | 5-15s |
| `/build-fix` | `/build-fix` | Spawns `build-error-resolver` → reads compiler output → applies minimal diffs | 5-20s |
| `/e2e` | `/e2e test checkout flow` | Spawns `e2e-runner` → generates Playwright tests → runs → screenshots on fail | 15-45s |
| `/refactor-clean` | `/refactor-clean src/` | Spawns `refactor-cleaner` → finds dead code, duplicates → removes or consolidates | 5-15s |
| `/orchestrate` | `/orchestrate build full auth` | Spawns `planner` → decomposes into sub-tasks → dispatches to parallel agents | 10-30s |
| `/verify` | `/verify` | Runs verification loop: lint → typecheck → test → security → reports pass/fail | 10-30s |
| `/eval` | `/eval "criteria: all endpoints tested"` | Runs evaluation against criteria → pass/fail per criterion | 5-15s |
| `/checkpoint` | `/checkpoint finished auth` | Saves current session state with note → can resume later | 2-5s |
| `/learn` | `/learn` | Extracts patterns from session → saves as instincts for future reuse | 3-8s |

### Documentation

| Command | Syntax | What it does | Timeline |
|---------|--------|-------------|----------|
| `/update-docs` | `/update-docs @src/api/` | Spawns `doc-updater` → reads files → writes/updates docs | 5-20s |
| `/update-codemaps` | `/update-codemaps` | Spawns `doc-updater` → updates codemap files for navigation | 5-15s |

### Testing

| Command | Syntax | What it does | Timeline |
|---------|--------|-------------|----------|
| `/test-coverage` | `/test-coverage` | Runs coverage tool → identifies gaps → suggests tests | 10-25s |
| `/quality-gate` | `/quality-gate` | Runs lint + typecheck + tests + coverage against thresholds | 10-30s |

### Language-Specific

| Command | Syntax | What it does | Timeline |
|---------|--------|-------------|----------|
| `/go-review` | `/go-review @handler.go` | Go code review via `go-reviewer` | 3-10s |
| `/go-test` | `/go-test implement service` | Go TDD via `tdd-guide` | 15-45s |
| `/go-build` | `/go-build` | Fix Go build errors via `go-build-resolver` | 5-15s |
| `/rust-review` | `/rust-review @lib.rs` | Rust code review via `rust-reviewer` | 3-10s |
| `/rust-test` | `/rust-test implement parser` | Rust TDD via `tdd-guide` | 15-45s |
| `/rust-build` | `/rust-build` | Fix Rust build errors via `rust-build-resolver` | 5-20s |

### Instinct System

| Command | Syntax | What it does | Timeline |
|---------|--------|-------------|----------|
| `/instinct-status` | `/instinct-status` | Lists all learned instincts with confidence scores | 2-5s |
| `/instinct-import` | `/instinct-import @pattern.yaml` | Imports instincts from file | 2-5s |
| `/instinct-export` | `/instinct-export` | Exports all instincts to YAML | 2-5s |
| `/evolve` | `/evolve` | Clusters related instincts into reusable skills | 5-15s |
| `/promote` | `/promote project-xyz` | Promotes project-level instincts to global scope | 2-5s |
| `/projects` | `/projects` | Lists all known projects with instinct stats | 2-5s |
| `/skill-create` | `/skill-create` | Generates skills from git history | 5-20s |

### Setup & Ops

| Command | Syntax | What it does | Timeline |
|---------|--------|-------------|----------|
| `/setup-pm` | `/setup-pm` | Auto-detects and configures package manager (npm/yarn/pnpm/bun) | 3-8s |
| `/security-scan` | `/security-scan` | Runs AgentShield → scans configs for injection, secrets, misconfig | 5-20s |
| `/harness-audit` | `/harness-audit` | Audits harness reliability, eval readiness, risk posture | 5-15s |
| `/loop-start` | `/loop-start optimize params` | Starts autonomous loop with checkpoints and monitoring | varies |
| `/loop-status` | `/loop-status` | Inspects active loop checkpoints and progress | 2-5s |
| `/model-route` | `/model-route review 3 files` | Routes task to optimal model by complexity/cost | 3-8s |

---

## Skills (loaded via instructions & paths)

Skills are auto-discovered from `~/.opencode/skills/` via the `"skills"` config. They load as instruction context for the model. Key ones:

| Skill | File | Purpose |
|-------|------|---------|
| tdd-workflow | `skills/tdd-workflow/SKILL.md` | RED-GREEN-IMPROVE cycle, 80% coverage gate |
| security-review | `skills/security-review/SKILL.md` | OWASP Top 10, input validation, secrets |
| coding-standards | `skills/coding-standards/SKILL.md` | Naming, immutability, error handling |
| frontend-patterns | `skills/frontend-patterns/SKILL.md` | React, Next.js, state management |
| frontend-slides | `skills/frontend-slides/SKILL.md` | HTML presentation builder |
| backend-patterns | `skills/backend-patterns/SKILL.md` | API design, DB optimization, Node.js |
| e2e-testing | `skills/e2e-testing/SKILL.md` | Playwright patterns, Page Object Model |
| verification-loop | `skills/verification-loop/SKILL.md` | Lint → typecheck → test → security → coverage |
| api-design | `skills/api-design/SKILL.md` | REST naming, pagination, error formats |
| strategic-compact | `skills/strategic-compact/SKILL.md` | Context window management |
| eval-harness | `skills/eval-harness/SKILL.md` | Eval-driven development framework |

100+ additional skills in `skills/` are available on-demand via the native `skill` tool.

---

## Hook Events (from ecc-universal plugin)

| Event | What it does |
|-------|-------------|
| `tool.execute.before` | Security scan on bash (checks for secrets, dangerous commands) |
| `tool.execute.after` | TypeScript typecheck after file edits |
| `file.edited` | Auto-format JS/TS with Prettier, warn on console.log |
| `session.created` | Load project context from instinct store |
| `session.idle` | Desktop notification, console.log audit |
| `permission.asked` | Auto-approve safe read-only operations |

---

## Custom Tools (from ecc-universal plugin)

| Tool | Use |
|------|-----|
| `run-tests` | Run test suite with configurable args |
| `check-coverage` | Analyze and report test coverage |
| `security-audit` | Scan for vulnerabilities |
| `format-code` | Auto-detect and apply formatter |
| `lint-check` | Auto-detect and run linter |
| `git-summary` | Branch, status, recent diff in one view |
| `changed-files` | Files modified this session as tree |
| `dependency-analyzer` | Outdated, vulnerable, unused deps |
