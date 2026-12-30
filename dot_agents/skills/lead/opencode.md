# OpenCode workers

The OpenCode TUI has no model flag, so create the worker's session first, on the lead's model, and open that session in the tab. Save the session id.

```sh
model=$(opencode api get "/api/session/$OPENCODE_SESSION_ID" | jq -c .data.model)
opencode api post /api/session --data "$(jq -nc --argjson model "$model" --arg title <unit>-work --arg dir <checkout> \
  '{title: $title, model: $model, location: {directory: $dir}, metadata: {leadWorker: true},
    permissions: [{action: "shell", resource: "git commit *", effect: "allow"}, {action: "shell", resource: "git -C * commit *", effect: "allow"}]}')" | jq -r .data.id
```

The permission lets the worker commit on its branch without asking me each time. Pushing still asks. `leadWorker` turns off the vault's stop hook for the worker, since its reminder would start a new turn after the report: log the unit's commits in the vault yourself when it is done.

If I name another model, set `model` to `{"providerID": "...", "id": "..."}` from `opencode models` (`provider/model`).

- Agent command: `opencode -s <session> --prompt 'Read and follow the brief in <brief path>.'`
- Wait for the turn: `sh ~/.agents/skills/lead/opencode-turn.sh <session>` as a background command with a timeout of 3700000 ms. It prints `.state`: `done`, `blocked`, or `error`; `timeout` is an hourly check-in while the turn still runs: wait again.
- Follow up: `sh ~/.agents/skills/lead/opencode-turn.sh <session> 'Read and follow <path>.'`, run the same way. It sends through OpenCode's API, not the keyboard, so it can't mix with what I'm typing in the tab. It refuses while the session is in a turn or blocked.
- `blocked`: `.request` holds the question or the permission the worker waits for. After I answer it in the tab, wait again without a message.
- `done` without a report can mean the worker waits for a background command: read its screen before following up.
- Closing the tab doesn't stop the session. To stop a turn: `opencode api post /api/session/<session>/interrupt`.
