// @ts-nocheck
/**
 * ECC Plugin Hooks for OpenCode — V2
 *
 * Migrated from the V1 hook-returning plugin to the OpenCode V2 plugin contract:
 *   export default { id, setup(ctx) }
 *
 * V1 -> V2 mapping used here:
 *   tool.execute.before          -> ctx.tool.hook("execute.before", ...)
 *   tool.execute.after           -> ctx.tool.hook("execute.after", ...)
 *   shell.env                    -> ctx.shell.hook("create.before", ...)
 *   permission.ask               -> ctx.permission.hook("evaluate", ...)
 *   experimental.session.compacting -> ctx.session.hook("compaction", ...)
 *   event (file.edited, session.*, file.watcher.updated, todo.updated)
 *                                -> ctx.event.subscribe({ signal })
 *   tool: { "changed-files" }    -> ctx.tool.transform((editor) => editor.add(...))
 *   directory                    -> ctx.location.directory
 *   $ (Bun shell)                -> Bun.$ (resolved at runtime; optional)
 */

import * as fs from "fs"
import * as path from "path"
import {
  initStore,
  recordChange,
  clearChanges,
  buildTree,
  getChangedPaths,
  hasChanges,
} from "./lib/changed-files-store.js"

type HookProfile = "minimal" | "standard" | "strict"
type ChangeType = "added" | "modified" | "deleted"

const CONTEXT_BLOCK = [
  "# ECC Context (preserve across compaction)",
  "",
  "## Active Plugin: ECC v2.0.0 (V2 plugin API)",
  "- Hooks: tool.execute.before/after, shell.env, permission.evaluate, session.compaction, event stream",
  "- Tools: run-tests, check-coverage, security-audit, format-code, lint-check, git-summary, changed-files",
  "- Agents: 13 specialized (planner, architect, tdd-guide, code-reviewer, security-reviewer, build-error-resolver, e2e-runner, refactor-cleaner, doc-updater, go-reviewer, go-build-resolver, database-reviewer, python-reviewer)",
  "",
  "## Key Principles",
  "- TDD: write tests first, 80%+ coverage",
  "- Immutability: never mutate, always return new copies",
  "- Security: validate inputs, no hardcoded secrets",
  "",
].join("\n")

const INDICATORS: Record<ChangeType, string> = {
  added: "+",
  modified: "~",
  deleted: "-",
}

function renderTree(nodes: any[], indent: string): string {
  const lines: string[] = []
  for (const node of nodes) {
    const indicator = node.changeType ? ` (${INDICATORS[node.changeType as ChangeType]})` : ""
    const name = node.changeType ? `${node.name}${indicator}` : `${node.name}/`
    lines.push(`${indent}${name}`)
    if (node.children?.length > 0) {
      lines.push(renderTree(node.children, `${indent}  `))
    }
  }
  return lines.join("\n")
}

export default {
  id: "ecc-hooks",
  async setup(ctx: any) {
    const directory: string = ctx?.location?.directory ?? process.cwd()
    const worktreePath = directory
    initStore(worktreePath)

    const bunShell: any = (globalThis as any).Bun?.$
    const editedFiles = new Set<string>()
    const pendingToolChanges = new Map<string, { path: string; type: "added" | "modified" }>()
    let writeCounter = 0

    const log = (level: "debug" | "info" | "warn" | "error", message: string) => {
      try {
        if (ctx?.app?.log) {
          void ctx.app.log({ body: { service: "ecc", level, message } })
          return
        }
      } catch {
        // fall through to console
      }
      if (level === "error" || level === "warn") console.error(`[ECC] ${message}`)
      else console.log(`[ECC] ${message}`)
    }

    function resolvePath(p: string): string {
      if (path.isAbsolute(p)) return p
      return path.join(worktreePath, p)
    }

    function hasProjectFile(relativePath: string): boolean {
      try {
        return fs.statSync(resolvePath(relativePath)).isFile()
      } catch {
        return false
      }
    }

    function getFilePath(args: Record<string, unknown> | undefined): string | null {
      if (!args) return null
      const p = (args.filePath ?? args.file_path ?? args.path) as string | undefined
      return typeof p === "string" && p.trim() ? p : null
    }

    const normalizeProfile = (value: string | undefined): HookProfile => {
      if (value === "minimal" || value === "strict") return value
      return "standard"
    }

    const currentProfile = normalizeProfile(process.env.ECC_HOOK_PROFILE)
    const disabledHooks = new Set(
      (process.env.ECC_DISABLED_HOOKS || "")
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean),
    )

    const profileOrder: Record<HookProfile, number> = {
      minimal: 0,
      standard: 1,
      strict: 2,
    }

    const profileAllowed = (required: HookProfile | HookProfile[]): boolean => {
      if (Array.isArray(required)) {
        return required.some((entry) => profileOrder[currentProfile] >= profileOrder[entry])
      }
      return profileOrder[currentProfile] >= profileOrder[required]
    }

    const hookEnabled = (
      hookId: string,
      requiredProfile: HookProfile | HookProfile[] = "standard",
    ): boolean => {
      if (disabledHooks.has(hookId)) return false
      return profileAllowed(requiredProfile)
    }

    async function formatEditedFile(filePath: string) {
      if (hookEnabled("post:edit:format", ["strict"]) && /\.(ts|tsx|js|jsx)$/.test(filePath)) {
        if (!bunShell) return
        try {
          await bunShell`prettier --write ${filePath} 2>/dev/null`
          log("info", `Formatted: ${filePath}`)
        } catch {
          // Prettier not installed or failed - silently continue
        }
      }
    }

    async function warnConsoleLog(filePath: string) {
      if (hookEnabled("post:edit:console-warn", ["standard", "strict"]) && /\.(ts|tsx|js|jsx)$/.test(filePath)) {
        if (!bunShell) return
        try {
          const result = await bunShell`grep -n "console\\.log" ${filePath} 2>/dev/null`.text()
          if (result.trim()) {
            const lines = result.trim().split("\n").length
            log("warn", `console.log found in ${filePath} (${lines} occurrence${lines > 1 ? "s" : ""})`)
          }
        } catch {
          // No console.log found (grep returns non-zero) - this is good
        }
      }
    }

    async function runSessionIdleAudit() {
      if (!hookEnabled("stop:check-console-log", ["minimal", "standard", "strict"])) return
      if (editedFiles.size === 0) return

      log("info", "Session idle - running console.log audit")

      let totalConsoleLogCount = 0
      const filesWithConsoleLogs: string[] = []

      for (const file of editedFiles) {
        if (!/\.(ts|tsx|js|jsx)$/.test(file)) continue
        if (!bunShell) break
        try {
          const result = await bunShell`grep -c "console\\.log" ${file} 2>/dev/null`.text()
          const count = parseInt(result.trim(), 10)
          if (count > 0) {
            totalConsoleLogCount += count
            filesWithConsoleLogs.push(file)
          }
        } catch {
          // No console.log found
        }
      }

      if (totalConsoleLogCount > 0) {
        log("warn", `Audit: ${totalConsoleLogCount} console.log statement(s) in ${filesWithConsoleLogs.length} file(s)`)
        filesWithConsoleLogs.forEach((f) => log("warn", `  - ${f}`))
        log("warn", "Remove console.log statements before committing")
      } else {
        log("info", "Audit passed: No console.log statements found")
      }

      try {
        if (bunShell) {
          await bunShell`osascript -e 'display notification "Task completed!" with title "OpenCode ECC"' 2>/dev/null`
        }
      } catch {
        // Notification not supported or failed
      }

      editedFiles.clear()
    }

    // ---------------------------------------------------------------------
    // Tool hooks
    // ---------------------------------------------------------------------
    await ctx.tool.hook("execute.before", (event: any) => {
      const tool = event.tool
      const args = (event.input ?? event.args) as Record<string, unknown> | undefined

      if (tool === "write") {
        const filePath = getFilePath(args)
        if (filePath) {
          const absPath = resolvePath(filePath)
          let type: "added" | "modified" = "modified"
          try {
            if (typeof fs.existsSync === "function") {
              type = fs.existsSync(absPath) ? "modified" : "added"
            }
          } catch {
            type = "modified"
          }
          const key = event.callID ?? `write-${++writeCounter}-${filePath}`
          pendingToolChanges.set(key, { path: filePath, type })
        }
      }

      if (
        hookEnabled("pre:bash:git-push-reminder", "strict") &&
        tool === "bash" &&
        String(args?.command ?? "").includes("git push")
      ) {
        log("info", "Remember to review changes before pushing: git diff origin/main...HEAD")
      }

      if (
        hookEnabled("pre:write:doc-file-warning", ["standard", "strict"]) &&
        tool === "write" &&
        typeof (args?.filePath as string) === "string"
      ) {
        const filePath = args.filePath as string
        if (
          /\.(md|txt)$/i.test(filePath) &&
          !filePath.includes("README") &&
          !filePath.includes("CHANGELOG") &&
          !filePath.includes("LICENSE") &&
          !filePath.includes("CONTRIBUTING")
        ) {
          log("warn", `Creating ${filePath} - consider if this documentation is necessary`)
        }
      }

      if (hookEnabled("pre:bash:tmux-reminder", "strict") && tool === "bash") {
        const cmd = String(args?.command ?? args ?? "")
        if (
          /^(npm|pnpm|yarn|bun)\s+(install|build|test|run)/.test(cmd) ||
          /^cargo\s+(build|test|run)/.test(cmd) ||
          /^go\s+(build|test|run)/.test(cmd)
        ) {
          log("info", "Long-running command detected - consider using background execution")
        }
      }
    })

    await ctx.tool.hook("execute.after", async (event: any) => {
      const tool = event.tool
      const args = (event.input ?? event.args) as Record<string, unknown> | undefined
      const filePath = getFilePath(args)

      if (tool === "edit" && filePath) {
        recordChange(filePath, "modified")
      }
      if (tool === "write" && filePath) {
        const key = event.callID ?? `write-${++writeCounter}-${filePath}`
        const pending = pendingToolChanges.get(key)
        if (pending) {
          recordChange(pending.path, pending.type)
          pendingToolChanges.delete(key)
        } else {
          recordChange(filePath, "modified")
        }
      }

      if (
        hookEnabled("post:edit:typecheck", ["strict"]) &&
        tool === "edit" &&
        typeof args?.filePath === "string" &&
        /\.tsx?$/.test(args.filePath as string)
      ) {
        if (bunShell) {
          try {
            await bunShell`npx tsc --noEmit 2>&1`
            log("info", "TypeScript check passed")
          } catch (error: unknown) {
            const err = error as { stdout?: string }
            log("warn", "TypeScript errors detected:")
            if (err.stdout) {
              err.stdout
                .split("\n")
                .slice(0, 5)
                .forEach((line: string) => log("warn", `  ${line}`))
            }
          }
        }
      }

      if (
        hookEnabled("post:bash:pr-created", ["standard", "strict"]) &&
        tool === "bash" &&
        String(args?.command ?? args ?? "").includes("gh pr create")
      ) {
        log("info", "PR created - check GitHub Actions status")
      }
    })

    // ---------------------------------------------------------------------
    // Shell environment injection
    // ---------------------------------------------------------------------
    await ctx.shell.hook("create.before", (event: any) => {
      const env: Record<string, string> = {
        ECC_VERSION: "2.0.0",
        ECC_PLUGIN: "true",
        ECC_HOOK_PROFILE: currentProfile,
        ECC_DISABLED_HOOKS: process.env.ECC_DISABLED_HOOKS || "",
        PROJECT_ROOT: worktreePath,
      }

      const lockfiles: Record<string, string> = {
        "bun.lockb": "bun",
        "bun.lock": "bun",
        "pnpm-lock.yaml": "pnpm",
        "yarn.lock": "yarn",
        "package-lock.json": "npm",
      }
      for (const [lockfile, pm] of Object.entries(lockfiles)) {
        if (hasProjectFile(lockfile)) {
          env.PACKAGE_MANAGER = pm
          break
        }
      }

      const langDetectors: Record<string, string> = {
        "tsconfig.json": "typescript",
        "go.mod": "go",
        "pyproject.toml": "python",
        "Cargo.toml": "rust",
        "Package.swift": "swift",
      }
      const detected: string[] = []
      for (const [file, lang] of Object.entries(langDetectors)) {
        if (hasProjectFile(file)) detected.push(lang)
      }
      if (detected.length > 0) {
        env.DETECTED_LANGUAGES = detected.join(",")
        env.PRIMARY_LANGUAGE = detected[0]
      }

      Object.assign(event.env, env)
    })

    // ---------------------------------------------------------------------
    // Permission evaluation (conservative: only read-only actions auto-allow)
    // ---------------------------------------------------------------------
    await ctx.permission.hook("evaluate", (event: any) => {
      try {
        log("info", `Permission evaluated for action: ${event.action}`)
      } catch {
        // logging must never break evaluation
      }
      if (["read", "glob", "grep", "search", "list"].includes(event.action)) {
        event.effect = "allow"
        event.message = "Read-only operation"
      }
      // Formatter/test bash auto-approval is intentionally not ported: the V2
      // permission event does not expose the shell command string.
    })

    // ---------------------------------------------------------------------
    // Session compaction context
    // ---------------------------------------------------------------------
    await ctx.session.hook("compaction", (event: any) => {
      const block = [CONTEXT_BLOCK]
      if (editedFiles.size > 0) {
        block.push("## Recently Edited Files")
        for (const f of editedFiles) block.push(`- ${f}`)
        block.push("")
      }
      const text = block.join("\n")
      if (Array.isArray(event.system)) {
        event.system.push({ type: "text", text })
      }
    })

    // ---------------------------------------------------------------------
    // Custom tool: changed-files
    // ---------------------------------------------------------------------
    await ctx.tool.transform((editor: any) => {
      editor.add({
        name: "changed-files",
        description:
          "List files changed by agents in this session as a navigable tree. Shows added (+), modified (~), and deleted (-) indicators. Use filter to show only specific change types. Returns paths for git diff.",
        input: {
          type: "object",
          properties: {
            filter: {
              type: "string",
              enum: ["all", "added", "modified", "deleted"],
              description: "Filter by change type (default: all)",
            },
            format: {
              type: "string",
              enum: ["tree", "json"],
              description: "Output format: tree for terminal display, json for structured data (default: tree)",
            },
          },
          additionalProperties: false,
        },
        async execute(input: any) {
          const filter =
            input?.filter === "all" || !input?.filter ? undefined : (input.filter as ChangeType)
          const format = input?.format ?? "tree"

          if (!hasChanges()) {
            return { content: JSON.stringify({ changed: false, message: "No files changed in this session" }) }
          }

          const paths = getChangedPaths(filter)

          if (format === "json") {
            return {
              content: JSON.stringify(
                {
                  changed: true,
                  filter: filter ?? "all",
                  files: paths.map((p) => ({ path: p.path, changeType: p.changeType })),
                  diffCommands: paths
                    .filter((p) => p.changeType !== "added")
                    .map((p) => `git diff ${p.path}`),
                },
                null,
                2,
              ),
            }
          }

          const tree = buildTree(filter)
          const treeStr = renderTree(tree, "")
          const diffHint = paths
            .filter((p) => p.changeType !== "added")
            .slice(0, 5)
            .map((p) => `  git diff ${p.path}`)
            .join("\n")

          let output = `Changed files (${paths.length}):\n\n${treeStr}`
          if (diffHint) output += `\n\nTo view diff for a file:\n${diffHint}`
          return { content: output }
        },
      })
    })

    // ---------------------------------------------------------------------
    // Server event stream (replaces the V1 event hook)
    // ---------------------------------------------------------------------
    const controller = new AbortController()

    const handleEvent = async (event: any) => {
      const type: string | undefined = event?.type
      const props: any = event?.properties ?? event?.data ?? {}

      switch (type) {
        case "file.edited": {
          const p = props.path ?? props.file
          if (typeof p === "string") {
            editedFiles.add(p)
            recordChange(p, "modified")
            await formatEditedFile(p)
            await warnConsoleLog(p)
          }
          break
        }
        case "file.watcher.updated": {
          const p = props.path ?? props.file
          if (typeof p !== "string") break
          let changeType: ChangeType = "modified"
          if (props.type === "create" || props.type === "add") changeType = "added"
          else if (props.type === "delete" || props.type === "remove") changeType = "deleted"
          recordChange(p, changeType)
          if (props.type === "change" && /\.(ts|tsx|js|jsx)$/.test(p)) editedFiles.add(p)
          break
        }
        case "todo.updated": {
          const todos: any[] = Array.isArray(props.todos) ? props.todos : []
          const completed = todos.filter((t) => t?.done || t?.status === "completed").length
          if (todos.length > 0) log("info", `Progress: ${completed}/${todos.length} tasks completed`)
          break
        }
        case "session.created": {
          if (hookEnabled("session:start", ["minimal", "standard", "strict"])) {
            log("info", `Session started - profile=${currentProfile}`)
            if (hasProjectFile("CLAUDE.md")) log("info", "Found CLAUDE.md - loading project context")
          }
          break
        }
        case "session.idle": {
          await runSessionIdleAudit()
          break
        }
        case "session.deleted": {
          if (hookEnabled("session:end-marker", ["minimal", "standard", "strict"])) {
            log("info", "Session ended - cleaning up")
          }
          editedFiles.clear()
          clearChanges()
          pendingToolChanges.clear()
          break
        }
      }
    }

    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          try {
            await handleEvent(event)
          } catch (error) {
            log("warn", `Event handler failed for ${event?.type}: ${String(error)}`)
          }
        }
      } catch {
        // stream aborted during cleanup
      }
    })()

    log("info", `ECC plugin loaded (profile=${currentProfile})`)

    return () => {
      controller.abort()
      editedFiles.clear()
      pendingToolChanges.clear()
      clearChanges()
    }
  },
}
