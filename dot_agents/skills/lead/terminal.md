# Runs in a terminal multiplexer

Workers run in the multiplexer the lead runs in:

- `HC_TERMINAL_ID` is set: follow [herdr.md](herdr.md).
- Otherwise (`REX_SESSION` or `REX_BLOCK` is set): follow [rex.md](rex.md).

Workers run in the harness the lead runs in. Check the environment, not your system prompt: OpenCode can run Claude through Claude Code, which then introduces itself as Claude Code.

- `OPENCODE_SESSION_ID` is set: follow [opencode.md](opencode.md) for the agent command, waiting and follow-ups. The multiplexer file covers opening, reading and closing the tab.
- Otherwise, `CLAUDECODE` is set: the agent command is `claude --model <your model id> 'Read and follow the brief in <brief path>.'`, and the multiplexer file covers the rest.
- Otherwise, `CODEX_THREAD_ID` is set and Rex is the selected multiplexer: follow [codex.md](codex.md) for the worker command, waiting and follow-ups.
- Otherwise, tell me which harness and multiplexer combination needs support and stop.

Keep briefs, follow-ups, schemas, reports, and logs in a run directory in your scratchpad. Wait for runs with background commands, following your harness's instructions for collecting their results.

- Start a work run with the prompt `Read and follow the brief in <brief path>.` Send follow-ups the same way: write the follow-up to a file and send `Read and follow <path>.`
- Each brief and follow-up ends by telling the agent to write its report as JSON with the requested fields to a report path that is new for that turn, then stop.
- Where the agent would ask me a question it can't settle itself, it puts the question in its report and stops.
- A `blocked` turn: tell me what it waits for; I answer in its tab; then wait again. On `error` or exit, read its screen.
- Create the branch, and for a worktree unit set up the worktree, before starting the work run.
