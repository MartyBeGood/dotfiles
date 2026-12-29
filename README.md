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


## Shared agent skills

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
