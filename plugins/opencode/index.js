import { spawn } from "node:child_process"
import { existsSync, realpathSync } from "node:fs"
import { isAbsolute, join, relative, sep } from "node:path"
import { fileURLToPath } from "node:url"

const checkout = fileURLToPath(new URL("../../", import.meta.url))
const maxLine = 2_000_000
const events = [
  "session.created", "session.inbox.delivered", "session.execution.started",
  "session.execution.succeeded", "session.execution.failed", "session.execution.interrupted",
  "session.text.ended", "session.tool.called", "session.tool.success", "session.tool.failed",
  "session.step.ended", "session.compaction.ended", "session.compaction.failed",
  "session.deleted", "session.moved",
]

function sessionDirectory(session) {
  const directory = session.location?.directory
  return directory && join(directory, session.subpath ?? "")
}

function within(root, directory) {
  if (typeof directory !== "string" || !isAbsolute(directory)) return false
  try {
    const path = relative(root, realpathSync(directory))
    return path !== ".." && !path.startsWith(`..${sep}`) && !isAbsolute(path)
  } catch {
    return false
  }
}

function millis(value) {
  if (typeof value === "number") return value
  if (typeof value === "string") return Date.parse(value)
  return value?.epochMillis ?? value?.getTime?.()
}

function toolText(content) {
  return content?.filter(part => part.type === "text").map(part => part.text).join("\n")
}

function* historyEvents(info, history) {
  const worker = Boolean(info.parentID)
  yield { key: "session-start", event: worker ? "SubagentStart" : "SessionStart",
    time: millis(info.time?.created), data: { agent_type: info.agent } }
  let lastText
  for (const message of history) {
    const time = millis(message.time?.created)
    if (message.type === "user") {
      lastText = undefined
      yield { key: message.id, event: worker ? "DelegatedPrompt" : "UserPromptSubmit",
        time, data: { prompt: message.text } }
    } else if (message.type === "assistant") {
      for (const [index, part] of message.content.entries()) {
        if (part.type === "text" && part.text) {
          lastText = part.text
          yield { key: `${message.id}:text:${index}`, event: "AssistantMessage", data: { text: part.text } }
        } else if (part.type === "tool" && part.state.status !== "streaming") {
          const key = `${message.id}:tool:${index}`
          const data = { tool_name: part.name, tool_use_id: part.id, tool_input: part.state.input }
          yield { key, event: "PreToolUse", time: millis(part.time?.ran) ?? time, data }
          if (part.state.status === "completed") {
            yield { key: `${key}:result`, event: "PostToolUse", time: millis(part.time?.completed),
              data: { ...data, tool_response: toolText(part.state.content) } }
          } else if (part.state.status === "error") {
            yield { key: `${key}:result`, event: "PostToolUseFailure", time: millis(part.time?.completed),
              data: { ...data, error: part.state.error?.message } }
          }
        }
      }
    } else if (message.type === "idle") {
      yield { key: message.id, event: worker ? "SubagentStop" : "Stop", time,
        data: { last_assistant_message: lastText, outcome: message.outcome, error: message.error?.message } }
      lastText = undefined
    } else if (message.type === "compaction" && message.status !== "running") {
      yield { key: message.id, event: "PostCompact", time, data: { trigger: message.reason } }
    }
  }
}

function writeRows(base, rows) {
  const lines = rows.map(row => {
    const line = JSON.stringify({ ...base, ...row }) + "\n"
    if (Buffer.byteLength(line) <= maxLine) return line
    return JSON.stringify({ ...base, key: row.key, time: row.time, event: "CaptureGap",
      data: { reason: "OpenCode event exceeded the capture limit" } }) + "\n"
  })
  return new Promise((resolve, reject) => {
    const child = spawn("python3", ["-m", "eye.opencode_watch"], {
      cwd: checkout, stdio: ["pipe", "ignore", "ignore"], timeout: 2000,
    })
    child.once("error", reject)
    child.stdin.once("error", reject)
    child.once("close", code => code === 0 ? resolve() : reject(new Error("collector failed")))
    child.stdin.end(lines.join(""))
  })
}

export default {
  id: "divergence-eye",
  async setup(ctx) {
    const workspace = process.env.DIVERGENCE_EYE_WORKSPACE
    if (!workspace || !isAbsolute(workspace) || !existsSync(workspace)) return
    const rootDirectory = realpathSync(workspace)
    if (!within(rootDirectory, ctx.location.directory)) return

    const controller = new AbortController()
    const sessions = new Map()
    let closing = false

    async function lineage(info, options) {
      const visited = new Set()
      let current = info
      for (;;) {
        if (visited.has(current.id) || current.fork || !within(rootDirectory, sessionDirectory(current))) return
        visited.add(current.id)
        if (!current.parentID) return current.id
        current = await ctx.session.get({ sessionID: current.parentID }, options)
      }
    }

    async function reconcile(session, slot) {
      if (slot.deleted) {
        if (slot.base) await writeRows(slot.base, [{ key: slot.deleted.id, event: "SessionEnd",
          time: slot.deleted.created, data: { reason: "deleted" } }])
        return
      }
      const options = { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(1000)]) }
      const info = await ctx.session.get({ sessionID: session }, options)
      const root = await lineage(info, options)
      if (!root) return
      const history = await ctx.session.context({ sessionID: session }, options)
      // A moved session can carry context from a directory the user did not opt in to capture.
      if (history.some(message => message.type === "location-switched" &&
          (!within(rootDirectory, sessionDirectory(message)) ||
            (message.previous && !within(rootDirectory, sessionDirectory(message.previous)))))) return
      const base = { cwd: sessionDirectory(info), session, root, parent: info.parentID }
      const rows = [...historyEvents(info, history)].filter(row => !slot.seen.has(row.key))
      slot.base = base
      for (let offset = 0; offset < rows.length; offset += 50) {
        const batch = rows.slice(offset, offset + 50)
        await writeRows(base, batch)
        for (const row of batch) slot.seen.add(row.key)
      }
    }

    function sessionSlot(session) {
      const slot = sessions.get(session) ?? { seen: new Set(), pending: false }
      sessions.set(session, slot)
      return slot
    }

    function flush(session, slot) {
      if (slot.running) return slot.running
      clearTimeout(slot.timer)
      slot.timer = undefined
      slot.pending = false
      slot.running = reconcile(session, slot).then(() => {
        slot.warned = false
        if (slot.deleted && !slot.pending) sessions.delete(session)
      }).catch(() => {
        if (closing) return
        if (!slot.warned) console.warn("Divergence Eye could not reconcile an OpenCode session. Retrying.")
        slot.warned = true
        slot.pending = true
      }).finally(() => {
        slot.running = undefined
        if (slot.pending) schedule(session, slot, slot.warned ? 1000 : 25)
      })
      return slot.running
    }

    function schedule(session, slot, delay) {
      if (slot.timer || slot.running || closing) return
      slot.timer = setTimeout(() => void flush(session, slot), delay)
    }

    function enqueue(event) {
      const session = event.data?.sessionID
      if (!session) return
      if (event.type === "session.execution.interrupted" && event.data.reason === "shutdown") return
      const directory = event.location?.directory
      if (directory && !within(rootDirectory, directory)) return
      const slot = sessionSlot(session)
      if (event.type === "session.deleted") slot.deleted = event
      slot.pending = true
      if (slot.deleted || (event.type.startsWith("session.execution.") && event.type !== "session.execution.started")) {
        void flush(session, slot)
      } else {
        schedule(session, slot, 25)
      }
    }

    void (async () => {
      while (!controller.signal.aborted) {
        try {
          for await (const event of ctx.event.subscribe({ signal: controller.signal, types: events })) enqueue(event)
        } catch {
          if (!controller.signal.aborted) console.warn("Divergence Eye lost OpenCode's event stream. Reconnecting.")
        }
        if (controller.signal.aborted) break
        await new Promise(resolve => setTimeout(resolve, 1000))
        for (const [session, slot] of sessions) {
          slot.pending = true
          schedule(session, slot, 25)
        }
      }
    })()

    // The standalone CLI can exit as soon as the engine goes idle. Flush completed
    // messages before that boundary, while the history API can still serve them.
    const idleHook = await ctx.session.hook("experimental.idle", async ({ sessionID }) => {
      const slot = sessionSlot(sessionID)
      let timeout
      const capture = async () => {
        await slot.running
        if (!closing) await flush(sessionID, slot)
      }
      try {
        await Promise.race([capture(), new Promise(resolve => { timeout = setTimeout(resolve, 750) })])
      } finally {
        clearTimeout(timeout)
      }
    })

    return async () => {
      closing = true
      try {
        await idleHook.dispose()
        await Promise.all([...sessions].map(async ([session, slot]) => {
          await slot.running
          if (slot.pending) await flush(session, slot)
        }))
      } finally {
        controller.abort()
        for (const slot of sessions.values()) clearTimeout(slot.timer)
      }
    }
  },
}
