# Codex workers in Rex

Start one interactive Codex session per unit. Use the model I named or the lead's model. If the lead's model is unclear, read the latest `turn_context` entry for `$CODEX_THREAD_ID` in the local session records:

```sh
rg --files "${CODEX_HOME:-$HOME/.codex}/sessions" -g "*${CODEX_THREAD_ID}.jsonl" |
  while IFS= read -r rollout; do
    jq -r 'select(.type == "turn_context") | .payload.model // empty' "$rollout" | tail -n 1
  done
```

If no model is recorded, ask me which to use. Use an absolute path for the brief and give the worker write access to its scratch directory for the report. Use the workspace-write sandbox and keep the usual Codex approval settings. If the sandbox denies access to the Rex socket, request approval for the Rex command.

```sh
rex run -s "${REX_SESSION:-$REX_BLOCK}" -c "$checkout" --label "${unit}-work" --focus=false --keep-open --json -- \
  codex --model "$model" --sandbox workspace-write --add-dir "$run_dir" "Read and follow the brief in $brief."
```

Save the worker block ID from `.block_ids[0]`. Use a separate run directory per unit. Give each turn its own brief and report path in that directory.

Start the wait as a background command and keep polling it until it returns. If several workers are running, cycle through their waits. Keep the lead turn open while there is work to monitor. On a timeout with `.current == "working"`, wait again. For any other timeout, inspect the tab. A new checkout may show a Codex workspace trust prompt. If it does, ask me to respond in that tab and resume waiting after I do.

```sh
rex do -s "${REX_SESSION:-$REX_BLOCK}" ~/.agents/skills/lead/rex-turn.lua block="$block" app=codex
```

- `done`: read the report and check it against the brief. If it is missing, read the tab to see what happened.
- `blocked`: read the tab and tell me what needs my input. After I respond, wait again. If a worker cannot ask through the interface, it should put its question in its report and finish the turn.
- `error` or an exited pane: read the tab and tell me where it stopped.

Send follow-ups to the same worker after its turn has finished. Tell me which tab you are about to send to and check its composer is empty first. Rex writes into the terminal and cannot hold the send while I am typing.

```sh
rex do -s "${REX_SESSION:-$REX_BLOCK}" ~/.agents/skills/lead/rex-turn.lua block="$block" app=codex \
  "message=Read and follow the brief in $brief."
```

This submits the follow-up and waits for its result. If you need to wait again, omit the message. Use [rex.md](rex.md) to read and close the tab.
