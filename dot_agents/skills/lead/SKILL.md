---
name: lead
description: Plan a change across one or more repositories and coordinate its implementation through parallel work runs, each in its own checkout, as threads in Mooring or tabs in Rex or Herdr.
disable-model-invocation: true
---

# Lead

Start in the folder that holds the repos (`<repos>`). Use Claude Code or OpenCode in Mooring, Rex or Herdr, or Codex in Rex. Workers run in the same harness as the lead.

- `T3CODE_THREAD_ID` is set and the harness is Claude Code or OpenCode: follow [mooring.md](mooring.md).
- Otherwise, `HC_TERMINAL_ID`, `REX_BLOCK` or `REX_SESSION` is set: follow [terminal.md](terminal.md).
- None: ask me to start the lead in Mooring, Rex or Herdr.

Use the text passed to the skill and the current conversation as the brief.

Invoke `/lead` in Claude Code or OpenCode, or `$lead` in Codex, to request the runs described here. You lead planning and handoff. Before I approve the plan, inspect the repos yourself. Work runs make the edits after I approve the plan.

## Units

A unit is one branch in one checkout of one repo, with its own work run. A repo gets one unit, or several when its work splits into parts that are independent and touch different files. Each such part branches off the default branch and lands on its own. Parts that depend on each other's code go in one unit.

A repo's first unit runs in its main checkout `<repos>/<repo>`, unless the work calls for a worktree (for example, unrelated work in progress there that a branch switch would disturb) or I ask for one. Every other unit runs in a worktree `<repos>/<branch>.<repo>`: devbox derives a worktree's services, port and URL from that folder name, so use no other place or name, and pick branch names without slashes.

The plan names, per unit, the repo, the branch, its base, the checkout, and for a worktree its database. A worktree gets its own copy of the main checkout's database, except in a repo whose `script/prepare_worktree` shares it by default (auctionet's does, and gives each worktree its own test database): there it shares, unless the branch has migrations or changes data, or its base has migrations the main checkout lacks (`git -C <repos>/<repo> diff --name-only HEAD <base> -- db/migrate`), since setup runs them. Some services stay shared even then (`dev worktree-status` lists them, e.g. Redis in xavier); units that both rely on one run in order.

## Runs

Each run starts in its unit's checkout. Work runs are interactive sessions with their own tab or thread, so I can watch them. They use the harness you run in and a model from your model's family (Claude for Claude, GPT for GPT): your own model, unless I name another. The runner file says how to start one, send it follow-ups, get its report, and wait for it. Name a run `<unit>-work`, where the unit is its checkout's folder name with each `.` replaced by `-`. Every brief starts by having the agent check that `git rev-parse --show-toplevel` is that checkout, and stop if it isn't.

A work turn ends `done` (read its report), `blocked` (it waits on a question or approval), or `error` (it failed or exited: read it and tell me).

Reviews go through the `second-opinion` skill, not work sessions. Run each from the unit's checkout, with its brief and report in a run directory in your scratchpad.

At handoff, create each unit's branch in its checkout; the work run commits its tasks there freely, following my commit rules. Pushing still needs my approval.

Set up a repo's worktrees one at a time, before any run in that repo starts, since a database copy briefly stops the main checkout's Postgres:

1. `git -C <repos>/<repo> worktree add ../<branch>.<repo> -b <branch> <base>` creates the worktree and its branch.
2. If the repo has `script/prepare_worktree`, run the main checkout's copy from inside the worktree (with `--own-database` for its own copy). It exits 0 after some failures, so read its output for warnings. Otherwise, if the repo has a `dev.yml`, follow the `devbox-worktree` skill, leaving out its clone step and its Postgres check when `dev.yml` has no postgres service. A repo without a `dev.yml` needs no setup.
3. Start no run in a worktree whose setup reported a failure: tell me what failed. If a copy says the main checkout's Postgres came back on a new port, tell me before starting runs, so I can restart what runs against it.

Before each unit's handoff, record its starting commit and capture any existing staged, unstaged, and untracked changes in its checkout separately. Include the starting commit and tell the work run how to identify those existing changes and to leave them out of its commits. Reviews of a unit's changes cover the task's delta from that baseline. If a task touches a file with existing edits, compare the actual changes in that file so the review covers the task's edits too.

## Plan

- Specify the same shared contract (API shapes, field names) for producer and consumer repos, and surface any open decisions for me.
- If my instructions call for a plan review, run one in each repo the plan touches, with the whole plan in the brief, and reconcile producer and consumer findings before showing me the plan.

## Handoff, per unit, after approval

- The work brief has the goal, that unit's tasks, the contracts it shares with other repos, the baseline, and what "done" means.
- The brief tells the work run that my usual rules apply, with two adjustments: the plan in the brief is already approved, so it plans its own steps if needed but doesn't brainstorm or ask for approval again; and where it would ask me a question it can't settle itself, it asks as the runner file says.
- The work report asks for: summary, commits, files changed, tests run with results, uncommitted changes, open questions.
- Answer or relay its questions and check its report against the plan.
- The work run reviews its own changes as my instructions say. You check each report against that unit's tasks and the shared contracts from the plan, and send gaps back to the same work session.
- A unit counts as done once its report checks out against the plan and any required review has passed. Its work is committed on its branch by then, so close its tab or thread.

## Ordering

- One agent turn at a time per checkout. Never two at once.
- Units in different checkouts may run in parallel when neither depends on the other.
- Start a downstream repo's units once its upstream repo is done and the downstream brief can include the agreed contract.

## Worktrees after the work

A worktree goes once its branch has landed. At the end, list the worktrees you created and how to remove each: the repo's `script/tear_down_worktree <branch>`, run in its main checkout, if it has one; otherwise, with a `dev.yml`, the "Remove a worktree" steps in devbox's `documentation/Worktrees.md` (without `dev worktree-db remove` when there is no postgres service); otherwise `git worktree remove` and `git branch -d`. Remove one only when I ask.
