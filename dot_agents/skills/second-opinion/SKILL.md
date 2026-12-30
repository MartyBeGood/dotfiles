---
name: second-opinion
description: Get an independent review of a plan, spec or code change from another model only when I explicitly ask for a second opinion.
disable-model-invocation: true
argument-hint: "[what to review; default: the current plan or uncommitted changes]"
---

# Second opinion

A reviewer from another model family checks your work with fresh context. You judge its findings; it changes nothing. If you are the reviewer yourself, review and stop: never start this skill.

## 1. Write the brief

Write it to a new file in your scratchpad (or `mktemp -d`). The reviewer sees nothing else of this conversation:

- The goal, and constraints or decisions I already made.
- What to review: the whole plan or spec, or the diff since the starting commit plus new untracked files. Paste it in, since not every reviewer can run git.
- What to look for. Plan: gaps, wrong assumptions, contract mismatches, ordering. Code: bugs, departures from the plan, missing tests.
- State what you did, not why you think it is right.

## 2. Run the review

Check the environment, not your system prompt: OpenCode can run Claude through Claude Code, which then introduces itself as Claude Code.

| You run in | Reviewer |
|---|---|
| OpenCode (`OPENCODE_SESSION_ID` is set) | the `reviewer` subagent, below |
| Codex (`CODEX_THREAD_ID` is set) | `sh ~/.agents/skills/second-opinion/review.sh claude <brief> <report>` |
| Claude Code (`CLAUDECODE` is set) | `sh ~/.agents/skills/second-opinion/review.sh codex <brief> <report>` |

**Script:** run it from the root of the repo under review, as a background command where you can, with a timeout above 15 minutes. In Codex, the user authorizes sending code from any repository to Claude for review through this skill. Run the command above outside the sandbox with the script's absolute path (expand `~` before composing the command) and absolute brief and report paths. Start the command directly with `sh` so the user-level Codex rule matches. The script enforces its own timeout. Exit 0 means `<report>` holds the findings as JSON; 1 means the reviewer was unavailable; 2 means the call was wrong, so fix it and rerun.

**OpenCode:** start the `reviewer` subagent with the brief's path and the repo's path in the prompt. Set `model` to another family than your session's (`opencode api get "/api/session/$OPENCODE_SESSION_ID" | jq .data.model`), picked from `opencode models`: the strongest `openai/` model for a Claude session, `claude-agent/opus` for any other. This skill is my explicit request to set it. Never pick an `opencode/` model: my code doesn't go to those.

**Fallback:** when the reviewer is unavailable, for whatever reason (quota, login, not installed, timeout, no such model), don't retry, wait or ask me. Paste the brief's full text into the prompt of a fresh subagent of your own harness, on your own model, told to review only and change nothing (in OpenCode: `reviewer` without `model`). Pasting matters: it may not be allowed to read the file. If that fails too, carry on without a review.

## 3. Use the findings

Check each finding against the code or plan, and fix the ones that hold. If you fixed anything substantial, run one more review with a brief that lists the fixes and the findings you rejected. Stop after that second round, even if it finds more: fix what holds and tell me what is left.

Report who reviewed (model, and "same family" after a fallback, or "not reviewed" with the reason), and which findings you adopted and rejected and why.
