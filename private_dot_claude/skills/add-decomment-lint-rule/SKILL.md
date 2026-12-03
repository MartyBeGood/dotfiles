---
name: add-decomment-lint-rule
description: Use when asked to add a lint rule that bans or enforces a code pattern, especially when existing code already violates it and can't all be fixed in one change.
argument-hint: "<what the rule bans or enforces> [path or scope; default: whole repo]"
disable-model-invocation: true
---

# Add a ratcheted lint rule

Rule and scope: `$ARGUMENTS`. With no scope given, the rule covers the whole repository.

## 1. Write the rule

- Use the linter the repo already runs (RuboCop, ESLint, Stylelint, ...). Check for a built-in rule or option first; write a custom one (e.g. a cop under `lib/rubocop/cop/`) only when none fits. No new dependency unless the user agrees.
- Match with the linter's parser or tokens, not regexes over source text.
- Exempt what tools or the runtime depend on. For a no-comments rule: shebangs, magic comments (`frozen_string_literal`, encoding, `# typed:`), linter and coverage directives (`rubocop:disable`, `eslint-disable`, `:nocov:`), type annotations, license headers, generated files.
- Limit it to the scope in the linter config (`Include`/`Exclude`, `overrides`), not inside the rule's code.
- Tests for a custom rule: an offence, a non-offence, each exemption, and edge cases.

## 2. Ratchet

Assume existing violations won't all be fixed in this change.

- Record the remaining offences in a baseline: `.rubocop_todo.yml` exclusions (`rubocop --auto-gen-config` scoped to the new cop), an ESLint suppressions file, or a checked-in count per file when the linter has neither.
- New violations fail; the baseline may only shrink. If it's a count, CI fails when a file's count goes up, and asks to lower the number when it goes down.
- Don't disable the rule inline to get green.

## 3. Verify and report

Run the linter and the tests. Show that a fresh violation fails, and that baseline files still pass. Report the rule, its exemptions, the baseline size (files and offences), and how to shrink it.
