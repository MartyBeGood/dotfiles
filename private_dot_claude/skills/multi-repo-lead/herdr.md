# Runs in Herdr

Workers are hc terminals started from the lead's terminal, so they end when the lead's program ends. Name them `<repo>-work`.

Work run:

- Start: `hc run --bg --name <repo>-work --cwd <repos>/<repo> claude 'Read and follow the brief in <brief path>.'`
- Wait for the turn: `hc wait <repo>-work --timeout 3600 --json` as a background command. `.status` is `done`, `blocked`, or `error`; `.exit_code` set means it exited. `.ended: false` is a timeout check-in: wait again.
- Follow up: `hc send <repo>-work 'Read and follow <path>.' --wait --timeout 3600 --json` as a background command. The turn's result is under `.wait`. hc holds the send while I'm typing in that terminal.
- After I answer a blocked agent, wait again. `hc wait` returns at once while the agent still reports `blocked`, so read its screen before waiting again.

hc may type notes about workers into your session. Treat them as status updates and confirm with `hc wait`.

Read a terminal's screen with `hc read <name> --lines 100`. Close one with `hc kill <name>` while it runs, then `hc rm <name>`.
