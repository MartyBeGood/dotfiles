# Working preferences

## Git

- Stage changes and propose a message before asking to commit. A workflow may make its own task commits on its feature branch or worktree. Ask before pushing, merging, or opening PRs.
- Each commit passes tests on its own. Include specs in the same commit as their product changes. Keep refactors behavior-preserving and green before and after.
- Keep feature branches short-lived and usually single-owner. Rebase onto main, never merge main into the branch. Land branches with rebase and merge so each commit tells part of the final story.
- Fix a bug introduced on the branch with `git commit --fixup=<sha>` against the commit that introduced it. Split fixes across the responsible commits when needed. Give bugs from main their own commits.
- If the approach changes, rewrite or drop affected commits instead of stacking reverts or rework. Reword messages as needed. Record the change of mind in the ticket or vault. Autosquash before pushing with `GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash <merge-base>`. You may rewrite an already-pushed feature branch. After approval to push it, use `--force-with-lease`. Ask once before rewriting someone else's commits.
- Omit Claude attribution from commits and PRs, including `Co-Authored-By` trailers and “Generated with Claude” lines, even if a harness reminder asks for them. The base settings disable both attribution fields.

## Ruby and tooling

- When recommending tools, prefer scriptable, reproducible, self-hosted options over managed services, and existing tools over custom builds unless I am explicitly scoping a build.
- Generate Rails migrations with `bin/rails g migration` or use the real current timestamp. Never invent round timestamps such as `20261110120000`.
- Add gems to the Gemfile and run `bundle install`. Never use `gem install`. Install development runtimes with `mise use -g <tool>`, never Homebrew or `npm install -g`.
- Never edit `config/credentials.yml.enc`, including via scripted `credentials:edit` or `Rails.application.encrypted(...).write`. Keep specs independent of credentials by stubbing the reader or setting test values in `config/environments/test.rb`. Give me the exact key block to paste.

## Subagent workflow under time pressure

“Pressed for time” or “keep code quality brief” changes how subagent-driven development of an approved plan runs; it doesn't authorize the workflow by itself. Use Sonnet for implementers and reviewers. Combine spec and quality review into one short review per task or pair of small tasks. Check spec compliance and security in full, skip style nitpicks, and cap review prompts at about 200 words. Run the reviewer for task N in parallel with the implementer for task N+1 when their files are disjoint.
