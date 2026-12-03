---
name: decomment
description: Use when asked to audit, triage or remove the code comments in a codebase or a part of it.
argument-hint: "[path or scope; default: whole repo]"
disable-model-invocation: true
---

# Delete comments

Scope: `$ARGUMENTS`, or the whole repository when empty. Comments outside the scope stay untouched.

## 1. Categorise every comment in scope

| Category | Meaning | Action |
|---|---|---|
| Tautology | Repeats what the code already shows | Delete |
| Stale | Refers to code or behaviour that no longer exists or no longer applies | Delete |
| Excuse | Justifies a hack ("temporary", "workaround", "should really...", most TODO/FIXME/HACK) and lets it spread | Delete, and file an issue to fix the hack |
| Decision record | Documents an important, non-obvious decision | Move into an ADR, then delete |

Find comments with a tokenizer or the language's parser, not a bare `#`/`//` grep: strings, heredocs, regexes and URLs contain those characters too.

These are not comments for this purpose; leave them: shebangs, magic comments (`frozen_string_literal`, encoding, `# typed:`), linter and coverage directives (`rubocop:disable`, `eslint-disable`, `:nocov:`), type annotations, license headers, and generated files.

Read the code around each comment before judging it: "stale" and "tautology" need checking against the current code, not guessing from the text.

## 2. Act

- **Issues:** one per hack, in the repo's tracker (Linear when available, else GitHub). Search for an existing issue first. Include file:line, what the hack is and what a fix looks like. Several comments excusing the same hack share one issue.
- **ADRs:** use the repo's existing ADR directory and format. If none exists, create `docs/adr/NNNN-<slug>.md` (Context, Decision, Consequences). Related decision comments can share one ADR. Keep any "at the time of writing (date, version)" detail in the ADR.
- Removing a comment must not change code. If a comment can't be removed without a code change (it disables a check, it is parsed), it is exempt, not deleted.

## 3. Report

- Counts per category, with the issues filed and ADRs written (links/paths).
- Comments left in place and why.
- **Estimate of lines shed** if every comment in scope went: whole-line comments plus the blank lines they leave orphaned. Trailing comments on code lines shed no lines; count them separately. Say how you counted.
