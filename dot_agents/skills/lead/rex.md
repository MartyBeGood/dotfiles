# Runs in Rex

Tabs open in the lead's session without taking focus. Save each tab's block id (`.block_ids[0]` from `--json`).

Work run:

- Start: `rex run -s "${REX_SESSION:-$REX_BLOCK}" -c <checkout> --label <unit>-work --focus=false --json -- <agent command>`
- Wait for the turn (Claude Code): `rex do -s "${REX_SESSION:-$REX_BLOCK}" ~/.agents/skills/lead/rex-turn.lua block=<block>` as a background command. It prints the status record that ended the turn; `.state` is `done`, `blocked`, or `error`; `timeout` is an hourly check-in while the turn still runs: wait again.
- Follow up (Claude Code): `rex do -s "${REX_SESSION:-$REX_BLOCK}" ~/.agents/skills/lead/rex-turn.lua block=<block> 'message=Read and follow <path>.'` as a background command. It types the message and waits for that turn. It refuses unless the agent's last turn ended `done`.
- After I answer a blocked agent, wait again without a message. It returns at once while the agent still reports `blocked`, so read its screen before waiting again.

Read a tab's screen with `rex capture -s "${REX_SESSION:-$REX_BLOCK}" -b <block> --trim | tail -n 100`. Close a tab with `rex block close -s "${REX_SESSION:-$REX_BLOCK}" <block>`.

Rex can't tell when I'm typing in a worker's tab, so a follow-up typed by `rex-turn.lua` could mix with my draft. Before sending one, tell me which tab you're about to send to.

For more usage options, see the `/rex` skill.
