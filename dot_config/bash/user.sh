#!/bin/bash

export PATH=~/.local/bin:~/bin:$PATH
export EDITOR=nvim

# common functions
[ -f ~/.functions ] && source ~/.functions

# common aliases
[ -f ~/.aliases ] && source ~/.aliases

# fzf
if [ -f ~/.fzf.bash ]; then
  source ~/.fzf.bash
  export FZF_DEFAULT_OPTS="--color=16"
fi

if [ -f ~/.local/bin/mise ]; then
  eval "$(~/.local/bin/mise activate bash)"
else
  if [ command -v 'mise' ] &>/dev/null; then
    eval "$(mise activate bash)"
  else
    echo "mise not available. chezmoi setup might be borked."
  fi
fi

if [[ "$TERM_PROGRAM" == "vscode" ]]; then
  export EDITOR="code --wait"
  export VISUAL="code --wait"
else
  export EDITOR="nvim"
  export VISUAL="nvim"
fi

# load starship prompt if the command exists
if [ -x "$(command -v starship)" ]; then
  eval "$(starship init bash)"
fi

# load zoxide if it exists
if [ -x "$(command -v zoxide)" ]; then
  eval "$(zoxide init bash)"
fi

# machine- or layer-specific additions
for conf in ~/.config/bash/conf.d/*.sh; do [ -f "$conf" ] && source "$conf"; done
unset conf
