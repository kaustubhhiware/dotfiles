# date regex, customised - refer http://www.adminschoice.com/unix-date-format-examples
# complicated matter,since I don't need timezone
set -g theme_date_timezone (readlink /etc/localtime | string replace '/var/db/timezone/zoneinfo/' '')
set -g theme_date_format "+%a %d %B %Y %l:%M %p"

set -gx GOPATH $HOME/go
set -gx PATH $PATH $GOPATH/bin
fish_add_path --prepend /usr/local/bin

# Python 3.12.2_1 runs into an error "no module named imp"
export CLOUDSDK_PYTHON=python3.14
set -x GCLOUD_DIR /opt/homebrew/share/google-cloud-sdk
set -gx PATH $PATH $GCLOUD_DIR/bin
. $GCLOUD_DIR/path.fish.inc

set -x NVM_DIR $HOME/.nvm
[ -s "$NVM_DIR/nvm.sh" ] && bash "$NVM_DIR/nvm.sh" # This loads nvm

# folder abbreviations
abbr --add mia redacted
abbr --add pp redacted
abbr --add k8 redacted
abbr --add tf redacted
abbr --add plat redacted

abbr --add gb git branch
abbr --add gd git diff

fzf --fish | source
zoxide init fish | source
thefuck --alias | source

# pnpm
set -gx PNPM_HOME "/Users/kaustubh/Library/pnpm"
if not string match -q -- "$PNPM_HOME/bin" $PATH
  set -gx PATH "$PNPM_HOME/bin" $PATH
end
# pnpm end

# Hermes Agent command
fish_add_path "$HOME/.local/bin"
