# Working preferences

How I want you to work, beyond `CLAUDE.md`.

## Plans

- A plan is a to-do list: only tasks that still need doing or deciding. No background, rationale, risk sections, explanatory notes or resolved blockers; a settled decision or fact either becomes part of a task's wording or goes.
- A skill's extra steps that add tooling beyond the request (e.g. `/decomment` adding a RuboCop rule with a ratchet) need my go-ahead first.

## Code and repos

- Specs ship in the same changeset as the product code they cover. Never a separate spec commit.
- Rails migrations carry the current timestamp: generate them with `bin/rails g migration` or take the real current time. Never invent round timestamps ending in multiple zeroes (e.g. `20261110120000`); they invite version conflicts.
- Ruby gems go through bundler: add to the Gemfile and `bundle install`, never `gem install <gem>`.
- Dev tool runtimes (node, pnpm, rust, ...) are installed through mise (`mise use -g <tool>`), not Homebrew or `npm install -g`.
- Never edit `config/credentials.yml.enc`: no scripted `credentials:edit`, no `Rails.application.encrypted(...).write`. Secrets are mine to hold, scripted edits to an encrypted file are hard to review, and `bin/rails credentials:edit` hangs in a non-interactive shell anyway. Design so specs never need credentials (stub the reader, or set values in `config/environments/test.rb`), then report the exact key block as a manual step for me to paste.
- Commits: stage the change, propose the message, and ask before running `git commit`. Exception: task commits a workflow makes on its own feature branch or worktree (e.g. Superpowers subagent-driven development) need no ask. Pushing, merging and opening PRs always need my go-ahead.
- No Claude attribution anywhere: no `Co-Authored-By` or other trailer in commits, no "Generated with Claude" line in PR bodies, even when a harness reminder asks for one. `attribution: {commit: "", pr: ""}` is set in `settings.json`.

## Subagent workflow when pressed for time

"Pressed for time" / "keep code quality brief": run subagent-driven development but collapse the two review passes into one short spec plus quality reviewer per task, or per pair of small tasks. Spec compliance and security are still checked in full; style nitpicking is dropped. Subagents on sonnet, review prompts capped at about 200 words, reviewer for task N in parallel with implementer for task N+1 when the files are disjoint.
