// Runs the Claude Code hooks in OpenCode, so both follow the same scripts: the vault plugin's vault.py (session start, stop, Area note check) and no-wrapped-comments.py.
// Not covered: edits through the `patch` tool, which GPT models use. The scripts expect one file per edit.
import { spawn } from "node:child_process"
import { homedir } from "node:os"
import { resolve } from "node:path"
import { Plugin } from "@opencode/plugin"

const VAULT = `${homedir()}/.local/share/chezmoi/claude-plugins/vault/vault.py`
const COMMENTS = `${homedir()}/.claude/hooks/no-wrapped-comments.py`

// Resolves to the hook's output, or "" when it fails or takes too long: a broken hook must not get in the way of the session.
function run(args: string[], input: object, seconds: number): Promise<string> {
  return new Promise((done) => {
    const child = spawn("python3", args, { timeout: seconds * 1000, stdio: ["pipe", "pipe", "ignore"] })
    let out = ""
    child.stdout.on("data", (chunk) => (out += chunk))
    child.stdin.on("error", () => {})
    child.on("error", () => done(""))
    child.on("close", (code) => done(code === 0 ? out.trim() : ""))
    child.stdin.end(JSON.stringify(input))
  })
}

function parse(output: string) {
  try {
    return JSON.parse(output)
  } catch {
    return undefined
  }
}

export default Plugin.define({
  id: "claude-hooks",
  async setup(ctx) {
    // Resolves to true for main sessions. Subagents get no context, as in Claude Code: they don't write to the vault.
    const started = new Map<string, Promise<boolean>>()

    async function start(sessionID: string) {
      const session = await ctx.session.get({ sessionID })
      if (session.parentID) return false
      const value = await run([VAULT, "session-start"], { session_id: sessionID, cwd: session.location.directory }, 20)
      // Not event.system in a `context` hook: at the time of writing (2026-12-28, opencode 2.5.1) the Claude Agent provider ignores text added there.
      if (value) await ctx.session.instructions.entry.put({ sessionID, key: "vault", value })
      return true
    }

    await ctx.session.hook("prompt", async ({ sessionID }) => {
      if (!started.has(sessionID)) started.set(sessionID, start(sessionID).catch((error) => {
        console.error("claude-hooks start:", error)
        started.delete(sessionID) // so the next prompt tries again
        return false
      }))
      await started.get(sessionID)
    })

    await ctx.tool.hook("execute.after", async (event) => {
      if (event.status !== "completed" || (event.tool !== "edit" && event.tool !== "write")) return
      const input = event.input as { path: string; content?: string; newString?: string }
      const { location } = await ctx.session.get({ sessionID: event.sessionID })
      const tool_input = {
        file_path: resolve(location.directory, input.path.replace(/^~(?=\/)/, homedir())),
        ...(event.tool === "write" ? { content: input.content } : { new_string: input.newString }),
      }
      const outputs = await Promise.all([run([VAULT, "check-area"], { tool_input }, 10), run([COMMENTS], { tool_input }, 10)])
      const notes = outputs.map((output) => parse(output)?.hookSpecificOutput?.additionalContext).filter(Boolean)
      if (notes.length === 0) return
      event.result = { ...event.result, content: [...(event.result.content ?? []), ...notes.map((text) => ({ type: "text" as const, text }))] }
    })

    async function stop(sessionID: string) {
      // Every location's plugin sees every session's events; only the one that started the session handles it.
      if (!(await started.get(sessionID))) return
      const session = await ctx.session.get({ sessionID })
      // Set by the /lead skill, which waits for the worker's turn to end: a message after that would hide its report.
      if (session.metadata?.leadWorker) return
      const result = parse(await run([VAULT, "stop"], { session_id: sessionID, cwd: session.location.directory }, 30))
      if (result?.systemMessage) await ctx.session.synthetic({ sessionID, text: result.systemMessage, description: "Vault sync problem", resume: false })
      if (result?.decision === "block") await ctx.session.synthetic({ sessionID, text: result.reason, description: "Unlogged commits" })
    }

    const controller = new AbortController()
    void (async () => {
      for await (const event of ctx.event.subscribe({ types: ["session.execution.succeeded"], signal: controller.signal })) {
        void stop(event.data.sessionID).catch((error) => console.error("claude-hooks stop:", error))
      }
    })().catch((error) => controller.signal.aborted || console.error("claude-hooks events:", error))
    return () => controller.abort()
  },
})
