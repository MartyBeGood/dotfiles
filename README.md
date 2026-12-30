# Dotfiles

## Install

1. Fork this repo
1. Install [chezmoi](https://www.chezmoi.io/install). Having the `chezmoi` binary on your path is convenient
1. Run `chezmoi init <YOUR_GITHUB_USERNAME>`
1. [optional] Run `chezmoi diff` to see which files would clash with your existing config. Back up things you want to store & reintroduce later.
1. Run `chezmoi apply`. It will not overwrite existing files without asking you
1. In your shell's init file, source the appropriate customization:
    - If you use zsh, source `~/.config/zsh/user.zsh`
    - If you use bash, source `~/.config/bash/user.sh`
    - Note that I use zsh, so the bash files receive a bit less love. I do my best to keep the functionality the same though.


## Agent setup

Claude Code, Codex and OpenCode share one set of instructions, skills and hooks. Each piece has one source, and each harness gets a link, a pointer or a small adapter to it.

| | Claude Code | OpenCode | Codex |
|---|---|---|---|
| Instructions: `~/.agents/AGENTS.md` | `~/.claude/CLAUDE.md` links to it | reads the same link | needs a pointer in `~/.codex/AGENTS.md` |
| Extra rules: `~/.agents/rules/*.md` | links in `~/.claude/rules` | `instructions` in `opencode.jsonc` | needs the same pointer |
| Skills: `~/.agents/skills` | links in `~/.claude/skills` | built in | built in |
| Vault hooks | `vault` plugin | `claude-hooks` plugin | needs entries in `~/.codex/hooks.json` |
| Comment hook | `settings.json` | `claude-hooks` plugin | none |

This repo doesn't manage `~/.codex/AGENTS.md` or `~/.codex/hooks.json`. The first should tell Codex to read the instructions and rules above. The second should run `claude-plugins/vault/vault.py` with `session-start` and `stop`.

### Instructions

Edit `dot_agents/AGENTS.md`, never `~/.claude/CLAUDE.md`: that is a link. No harness reads `~/.agents/AGENTS.md` by itself.

Rules that belong to one machine go in `~/.agents/rules/`, each with a link in `~/.claude/rules/` for Claude Code. Only Claude Code obeys their `paths` frontmatter, so a rule for certain files should also say so in its text.

### Vault and hooks

The vault is a folder of Markdown notes outside this repo that serves as the agents' long-term memory. `~/.local/share/llmvault` links to it.

- **Session start:** pulls the vault, then prints its rules (`claude-plugins/vault/MEMORY.md`) and the notes for the current repo.
- **After an edit:** warns when a vault Area note gets too long or collects history, and when a code comment is hard-wrapped.
- **Stop:** syncs the vault and reminds the agent once about each commit missing from the log.

`~/.local/bin/knowledge` does the vault work. `vault.py` only launches it, so all harnesses run the same code. `knowledge` also manages private notes for a single repo in `.knowledge/`; run it without arguments for its commands.

Claude Code runs a cached copy of the `vault` plugin. Bump the version in its `plugin.json` when you change `vault.py` or `hooks.json`. `MEMORY.md` and `WRITING.md` are read from this repo, so edits to them apply at once.

In OpenCode, the edit checks don't cover the `patch` tool, which GPT models use.

### Settings

Harnesses write to their own settings, so chezmoi only manages the shared part:

- **Claude Code:** `modify_settings.json` enforces the keys in `private_dot_claude/.settings.json` and leaves the rest of `~/.claude/settings.json` alone.
- **OpenCode:** shared settings go in `opencode.jsonc`, per-machine ones in `opencode.json`. OpenCode merges them, and the shared file wins. `opencode plugin add` and `opencode mcp add --global` write to `opencode.json` as long as it exists, so chezmoi creates an empty one and never overwrites it.

### Reviews and parallel work

- `second-opinion` has another model review a plan or change: Claude Code asks Codex, Codex asks Claude, and OpenCode uses its `reviewer` agent with a model from another family.
- `/lead` in Claude Code and OpenCode, and `$lead` in Codex, plan changes and run work in parallel sessions. Codex uses Rex worker tabs.

### Skills

Codex and OpenCode discover personal skills in `~/.agents/skills`. Claude Code
discovers the same skills through individual links in `~/.claude/skills`.

Chezmoi pins the Matt Pocock bundle in
`.chezmoiexternals/mattpocock-skills.toml`. Its links in both skill directories
match the upstream plugin's manifest. When updating the pin, update the
checksum and the links to match the new manifest.

Before applying on an existing machine, back up any local changes in skill
directories that chezmoi will replace with links. After applying, check that the
links resolve to readable `SKILL.md` files and that Claude lists the personal
skills in `/skills`. If the Claude plugin is enabled, then run
`claude plugin disable --scope user mattpocock-skills@claude-plugins-official`.
Use commands such as `/grill-with-docs` in Claude after the switch.

Keep shared personal skill files under `dot_agents/skills` in this repo.
