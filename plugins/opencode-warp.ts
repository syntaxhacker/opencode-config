// @ts-nocheck
/**
 * OpenCode + Warp — self-hosted V2 port of @warp-dot-dev/opencode-warp (0.1.7).
 *
 * V1 -> V2 mapping:
 *   event: { session.created, session.idle, permission.updated, permission.replied, permission.asked }
 *        -> ctx.event.subscribe({ signal })
 *   "chat.message"        -> ctx.session.hook("prompt", event)
 *   "tool.execute.before" -> ctx.tool.hook("execute.before", event)
 *   "tool.execute.after"  -> ctx.tool.hook("execute.after", event)
 *   directory             -> ctx.location.directory
 *   client.app.log        -> ctx.app.log (guarded)
 *   client.session.get / messages -> ctx.session.get / ctx.session.context
 *
 * Notifications are sent as OSC 777 escape sequences, only when Warp declares
 * cli-agent protocol support (WARP_CLI_AGENT_PROTOCOL_VERSION).
 */

import { writeFileSync } from "fs"
import * as path from "path"

const PLUGIN_VERSION = "0.1.7"
const NOTIFICATION_TITLE = "warp://cli-agent"
const PLUGIN_MAX_PROTOCOL_VERSION = 1

function negotiateProtocolVersion(): number {
  const warpVersion = parseInt(process.env.WARP_CLI_AGENT_PROTOCOL_VERSION || "1", 10)
  if (isNaN(warpVersion)) return PLUGIN_MAX_PROTOCOL_VERSION
  return Math.min(warpVersion, PLUGIN_MAX_PROTOCOL_VERSION)
}

function buildPayload(event: string, sessionId: string | undefined, cwd: string, extraFields: Record<string, unknown> = {}) {
  const base = {
    v: negotiateProtocolVersion(),
    agent: "opencode",
    event,
    session_id: sessionId,
    cwd,
    project: cwd ? path.basename(cwd) : "",
  }
  return JSON.stringify({ ...base, ...extraFields })
}

function warpNotify(title: string, body: string) {
  if (!process.env.WARP_CLI_AGENT_PROTOCOL_VERSION) return
  const sequence = `\x1b]777;notify;${title};${body}\x07`
  try {
    writeFileSync("/dev/tty", sequence)
  } catch {
    try {
      process.stdout.write(sequence)
    } catch {
      // Silently ignore if stdout is also unavailable
    }
  }
}

function truncate(str: string, maxLen: number) {
  if (str.length <= maxLen) return str
  return str.slice(0, maxLen - 3) + "..."
}

function extractTextFromParts(parts: any[]): string {
  if (!Array.isArray(parts)) return ""
  return parts
    .filter((p) => p && p.type === "text" && "text" in p && Boolean(p.text))
    .map((p) => p.text)
    .join(" ")
}

function buildPermissionPayload(perm: any, cwd: string) {
  const toolName = perm?.type || perm?.action || "unknown"
  const metadata = perm?.metadata || {}
  let toolPreview = ""
  if (typeof metadata.command === "string") {
    toolPreview = metadata.command
  } else if (typeof metadata.file_path === "string") {
    toolPreview = metadata.file_path
  } else if (typeof metadata.filePath === "string") {
    toolPreview = metadata.filePath
  } else {
    const raw = JSON.stringify(metadata)
    toolPreview = raw.slice(0, 80)
  }
  let summary = `Wants to run ${toolName}`
  if (toolPreview) summary += `: ${truncate(toolPreview, 120)}`
  return buildPayload("permission_request", perm?.sessionID, cwd, {
    summary,
    tool_name: toolName,
    tool_input: metadata,
  })
}

export default {
  id: "opencode-warp",
  async setup(ctx: any) {
    const directory: string = ctx?.location?.directory ?? ""
    const enabled = Boolean(process.env.WARP_CLI_AGENT_PROTOCOL_VERSION)

    const log = (level: "info" | "warn" | "error", message: string) => {
      try {
        if (ctx?.app?.log) {
          void Promise.resolve(
            ctx.app.log({ body: { service: "opencode-warp", level, message } }),
          ).catch((err: unknown) => console.error("[opencode-warp] failed to emit log:", err))
          return
        }
      } catch {
        // fall through
      }
      if (level === "info") console.log(`[opencode-warp] ${message}`)
      else console.error(`[opencode-warp] ${message}`)
    }

    if (!enabled) {
      log("warn", "⚠️ Detected unsupported Warp version. Please update Warp to use this plugin.")
      return
    }

    log("info", "Warp plugin initialized")

    const controller = new AbortController()
    const subagentCache = new Map<string, boolean>()

    async function isSubagentSession(sessionId: string | undefined): Promise<boolean> {
      if (!sessionId) return false
      if (subagentCache.has(sessionId)) return subagentCache.get(sessionId) as boolean
      try {
        const session = await ctx.session.get({ sessionID: sessionId })
        const result = Boolean(session?.parentID ?? session?.data?.parentID)
        subagentCache.set(sessionId, result)
        return result
      } catch {
        return false
      }
    }

    async function maybeWarpNotify(sessionId: string | undefined, body: string) {
      if (await isSubagentSession(sessionId)) return
      warpNotify(NOTIFICATION_TITLE, body)
    }

    async function getLastQueryAndResponse(sessionId: string | undefined) {
      let query = ""
      let response = ""
      if (!sessionId) return { query, response }
      try {
        const result = await ctx.session.context({ sessionID: sessionId })
        const messages: any[] = Array.isArray(result) ? result : (result?.data ?? [])
        const reversed = [...messages].reverse()
        const roleOf = (m: any) => m?.info?.role ?? m?.role
        const partsOf = (m: any) => m?.parts ?? m?.content ?? []
        const lastUser = reversed.find((m) => roleOf(m) === "user")
        if (lastUser) query = extractTextFromParts(partsOf(lastUser))
        const lastAssistant = reversed.find((m) => roleOf(m) === "assistant")
        if (lastAssistant) response = extractTextFromParts(partsOf(lastAssistant))
      } catch {
        // send without query/response
      }
      return { query, response }
    }

    // ---- Tool hooks ----
    await ctx.tool.hook("execute.before", async (event: any) => {
      if (event.tool !== "question") return
      const body = buildPayload("question_asked", event.sessionID, directory, { tool_name: event.tool })
      await maybeWarpNotify(event.sessionID, body)
    })

    await ctx.tool.hook("execute.after", async (event: any) => {
      const body = buildPayload("tool_complete", event.sessionID, directory, { tool_name: event.tool })
      await maybeWarpNotify(event.sessionID, body)
    })

    // ---- Prompt hook (V1 "chat.message") ----
    await ctx.session.hook("prompt", async (event: any) => {
      const queryText = extractTextFromParts([
        { type: "text", text: event?.prompt?.text ?? "" },
      ])
      if (!queryText) return
      const body = buildPayload("prompt_submit", event.sessionID, directory, {
        query: truncate(queryText, 200),
      })
      await maybeWarpNotify(event.sessionID, body)
    })

    // ---- Event stream ----
    const handleEvent = async (event: any) => {
      const props: any = event?.properties ?? {}
      switch (event?.type) {
        case "session.created": {
          const info = props.info ?? {}
          if (info.parentID) return
          const body = buildPayload("session_start", info.id, directory, {
            plugin_version: PLUGIN_VERSION,
          })
          await maybeWarpNotify(info.id, body)
          return
        }
        case "session.idle": {
          const sessionId = props.sessionID
          const { query, response } = await getLastQueryAndResponse(sessionId)
          const body = buildPayload("stop", sessionId, directory, {
            query: truncate(query, 200),
            response: truncate(response, 200),
            transcript_path: "",
          })
          await maybeWarpNotify(sessionId, body)
          return
        }
        case "permission.updated":
        case "permission.asked": {
          await maybeWarpNotify(props.sessionID, buildPermissionPayload(props, directory))
          return
        }
        case "permission.replied": {
          const { sessionID, response } = props
          if (response === "reject") return
          const body = buildPayload("permission_replied", sessionID, directory)
          await maybeWarpNotify(sessionID, body)
          return
        }
      }
    }

    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          try {
            await handleEvent(event)
          } catch (err) {
            console.error("[opencode-warp] event handler error:", err)
          }
        }
      } catch {
        // stream aborted during cleanup
      }
    })()

    return () => {
      controller.abort()
      subagentCache.clear()
    }
  },
}
