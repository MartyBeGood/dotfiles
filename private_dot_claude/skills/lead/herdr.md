# Runs in Herdr

Workers are hc terminals started from the lead's terminal, so they end when the lead's program ends. Name them `<unit>-work`; hc allows only 1-32 of `a-z 0-9 - _`, so lowercase the name, replace any other character with `-`, and shorten it to 32, keeping it unique.

Work run:

- Start: `hc run --bg --name <unit>-work --cwd <checkout> <agent command>`
- Wait for the turn (Claude Code): `hc wait <unit>-work --timeout 3600 --json` as a background command. `.status` is `done`, `blocked`, or `error`; `.exit_code` set means it exited. `.ended: false` is a timeout check-in: wait again.
- Follow up (Claude Code): `hc send <unit>-work 'Read and follow <path>.' --wait --timeout 3600 --json` as a background command. The turn's result is under `.wait`. hc holds the send while I'm typing in that terminal.
- After I answer a blocked agent, wait again. `hc wait` returns at once while the agent still reports `blocked`, so read its screen before waiting again.

hc may type notes about workers into your session. Treat them as status updates and confirm by waiting for the turn.

Read a terminal's screen with `hc read <name> --lines 100`. Close one with `hc kill <name>` while it runs, then `hc rm <name>`.
