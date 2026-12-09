# Writing vault notes

## Where things go

- `Areas/` has one living note per system (`kind: system`). Its `path:` lists the repos it covers. Keep the note current by rewriting affected lines. The hook warns above 6000 bytes or when it finds dated headings or inline history markers.
- `Resources/` holds gotchas, how-tos, decisions, and outside-tool references (`kind: trap|howto|decision|reference`). Record the reason for a decision here.
- `Projects/` holds open work and backlog (`kind: task`).
- `Log/<repo>-log.md` is append-only (`kind: log`). Record what happened in one line per session with commits. Use the main checkout’s directory name for the repo, including when working in a worktree.
- `Archive/` holds finished or superseded notes.

Every note has frontmatter with `title`, `date`, `updated`, `tags`, `status` (`draft|active|backlog|complete|superseded`), and `kind`. Bump `updated` on each edit. Projects, Resources, and Log notes have `area: '[[<area-stem>]]'`. Optional fields include `summary`, `superseded_by`, and `source`. Put provenance such as conversation and date in `source`. Backlog notes have a `priority` of `urgent`, `high`, `medium`, or `low`.

## Task lifecycle

1. When work is deferred, add `Projects/<area>-<slug>.md` with `status: backlog`, its priority and area, and a one-line body.
2. When picking it up, set `status: active` and fill in Background, Goal, What we know, Open questions, and Source.
3. When the work lands, set `status: complete`, add evidence (commit SHAs or the log line), and move the note to Archive. Give any leftovers their own backlog notes.

At session end, append this line for each repo with commits. Create the log with the standard frontmatter if needed.

```text
- [YYYY-MM-DD] <what happened> | branch: <branch> | commits: <short shas> | [[<area>]]
```

When a task lands, begin the description with `done [[<task-stem>]]`.
