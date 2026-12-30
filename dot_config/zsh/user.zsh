# user binaries
typeset -gaU path=(~/.local/bin $path)

# fzf
if [ -f ~/.fzf.zsh ]; then
  source ~/.fzf.zsh
fi


[ -f ~/.aliases ] && source ~/.aliases

# common functions
[ -f ~/.functions ] && source ~/.functions

# Put custom completions here
typeset -gaU fpath=($fpath ~/.local/share/zsh/completions)
if type brew &>/dev/null; then
  eval "$(/opt/homebrew/bin/brew shellenv zsh)"
fi
autoload -Uz compinit && compinit

function kop() {
  if [ $1 ]; then lsof -n -i:$1 | grep LISTEN | awk '{ print $2 }' | uniq | xargs kill -9;
  else cat << EOF
Kills all processes on a portnumber
Usage: kop [port_number]
EOF
  fi
}

if [[ "$TERM_PROGRAM" == "vscode" ]]; then
  export EDITOR="code --wait"
  export VISUAL=$EDITOR
elif type nvim &> /dev/null; then
  export EDITOR='nvim'
elif type vim &> /dev/null; then
  export EDITOR='vim'
elif type vi &> /dev/null; then
  export EDITOR='vi'
fi

# emacs keys by default
bindkey -e

if type starship &>/dev/null
then
  eval "$(starship init zsh)"
fi

# Tell the terminal when a command starts and ends (OSC 133 C and D). Martty refreshes its Changes panel on them.
if [[ -n "$HC_TERMINAL_ID" ]]; then
  autoload -Uz add-zsh-hook
  _command_started() { print -n '\e]133;C\a' }
  _command_ended() { print -n "\e]133;D;$?\a" }
  add-zsh-hook preexec _command_started
  add-zsh-hook precmd _command_ended
fi

if type zoxide &>/dev/null; then
  eval "$(zoxide init zsh)"
fi

if [ -f ~/.local/bin/mise ]; then
  eval "$(~/.local/bin/mise activate zsh)"
else
  if command -v mise &>/dev/null; then
    eval "$(mise activate zsh)"
  else
    echo "mise not available. chezmoi setup might be borked."
  fi
fi

# mise completion registers via compdef, needs compinit first
if command -v mise &>/dev/null; then
  (( $+functions[compdef] )) || { autoload -Uz compinit; compinit; }
  eval "$(mise completion zsh)"
fi

if command -v usage &>/dev/null; then
  source <(usage g completion-init zsh)
fi

# machine- or layer-specific additions
for conf in ~/.config/zsh/conf.d/*.zsh(N); do source "$conf"; done
unset conf
