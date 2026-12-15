# Runs in Mooring

Work runs are top-level Mooring threads, one per repo, titled `<repo>-work`. Mention each by the `link` the Mooring tools return. Briefs and reports travel with the thread's messages, so no files are needed.

- Start: find the repo's `projectId` with `t3_project_list` (if the repo isn't a project yet, ask me), then `t3_thread_launch` with that `projectId`, the title, the whole brief as `message`, and the report fields as `outputSchema`. Omit the model and modes so the thread inherits yours. For the main checkout, create the branch there and pass `workspaceStrategy: { type: "root" }`; for a worktree, pass `{ type: "worktree", branch: <branch>, baseRef: <base>, startFromOrigin: false }`, which creates the branch. Save the returned `threadId`.
- Each brief and follow-up tells the agent to return its report with `t3_submit_output` and stop.
- Wait: `t3_thread_wait` with the `threadId` and `untilOutput: true`. On a timeout that returns `next`, follow it and end your turn; Mooring wakes you when the run ends. On a timeout without `next`, call it again.
- `done`: the result carries `output`, the report. If the run completed without one, read the thread and ask for it in a follow-up.
- `blocked`: `status` is `waiting`. Where the agent would ask me a question it can't settle itself, it asks it with its question tool. List and read open questions with `t3_pending_request`; answer what the plan settles with `respond`, relay the rest to me and respond with my answer, then wait again. A permission approval isn't listed there: tell me, I approve it in its thread.
- `error`: `status` is `failed`, `interrupted` or `cancelled`. Read the thread with `t3_thread_read` (`view: "activity"` for tool calls and errors).
- Follow up: `t3_thread_send` with `mode: "queue"`, the follow-up as `message`, and the report fields as `outputSchema`, then wait as above. Never steer or restart a work thread.
- Close a done repo's thread with `t3_thread_organize` `action: "settle"`.
