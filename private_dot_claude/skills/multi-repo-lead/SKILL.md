---
name: multi-repo-lead
description: Plan a change across repositories and coordinate its implementation through worker threads in Mooring or worker tabs in Rex or Herdr.
disable-model-invocation: true
---

# Multi-repo lead

Run this workflow from a Claude session inside Mooring, Rex or Herdr, started in the folder that holds the repos (`<repos>`). Workers run in the app the lead runs in:

- `T3CODE_THREAD_ID` is set: follow [mooring.md](mooring.md).
- Otherwise, `HC_TERMINAL_ID` or `REX_SESSION` is set: follow [terminal.md](terminal.md).
- None: ask me to start the lead in Mooring, Rex or Herdr.

Use `$ARGUMENTS` and the current conversation as the brief.

Invoking `/multi-repo-lead` requests the runs described here. You lead planning and handoff. Before I approve the plan, inspect the repos yourself. Work runs make the edits after I approve the plan.

## Runs

Each run starts in its repo's checkout. Work runs are interactive Claude sessions with their own tab or thread, so I can watch them; the runner file says how to start one, send it follow-ups, get its report, and wait for it. Every brief starts by having the agent check that `git rev-parse --show-toplevel` is the repo, and stop if it isn't.

A work turn ends `done` (read its report), `blocked` (it waits on a question or approval), or `error` (it failed or exited: read it and tell me).

Review runs are the `codex exec` commands from my instructions, not work sessions: run each as a background command with `-C` set to the repo's checkout, with its brief and report in a run directory in your scratchpad, and read its report when it exits.

Work happens in the main checkout at `<repos>/<repo>` unless the work calls for a worktree (for example, unrelated work in progress there that a branch switch would disturb) or I ask for one. The plan names, per repo, the branch you will create, its base, and the checkout. At handoff, create the branch (unless the runner file says the worktree creates it); the work run commits its tasks there freely, following my commit rules. Pushing still needs my approval.

Before each repo's handoff, record its starting commit and capture any existing staged, unstaged, and untracked changes separately. Include the starting commit and tell the work run how to identify those existing changes and to leave them out of its commits. Reviews of a repo's changes cover the task's delta from that baseline. If a task touches a file with existing edits, compare the actual changes in that file so the review covers the task's edits too.

## Plan

- Specify the same shared contract (API shapes, field names) for producer and consumer repos, and surface any open decisions for me.
- If my instructions call for a plan review, run one in each repo the plan touches, with the whole plan in the brief, and reconcile producer and consumer findings before showing me the plan.

## Handoff, per repo, after approval

- The work brief has the goal, that repo's tasks, the contracts it shares with other repos, the baseline, and what "done" means.
- The brief tells the work run that my usual rules apply, with two adjustments: the plan in the brief is already approved, so it plans its own steps if needed but doesn't brainstorm or ask for approval again; and where it would ask me a question it can't settle itself, it asks as the runner file says.
- The work report asks for: summary, commits, files changed, tests run with results, uncommitted changes, open questions.
- Answer or relay its questions and check its report against the plan.
- The work run reviews its own changes as my instructions say. You check each report against that repo's tasks and the shared contracts from the plan, and send gaps back to the same work session.
- A repo counts as done once its report checks out against the plan and any required review has passed. Its work is committed on its branch by then, so close its tab or thread.

## Ordering

- Within a repo, run one agent turn at a time per checkout. Never two at once.
- Different repos may run in parallel when neither depends on the other.
- Start a downstream repo once its upstream repo is done and the downstream brief can include the agreed contract.
