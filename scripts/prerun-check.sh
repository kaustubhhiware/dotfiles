#!/bin/bash

CLAUDE_SETTINGS="$HOME/.claude/settings.json"
VSCODE_SETTINGS="$HOME/Library/Application Support/Code/User/settings.json"
CMUX_HOOK="$HOME/.claude/hooks/cmux-notify.sh"

jq 'walk(if type == "object" then to_entries | sort_by(.key) | from_entries elif type == "array" then sort else . end)' "$CLAUDE_SETTINGS" | sponge "$CLAUDE_SETTINGS"
jq -S . "$VSCODE_SETTINGS" | sponge "$VSCODE_SETTINGS"
chmod +x "$CMUX_HOOK"

# ensure blocked words are not committed
git config core.hooksPath .githooks

echo "|> Initial clean done"
