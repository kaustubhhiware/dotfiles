#!/usr/bin/env bash
# This script syncs specified files and folders (with entire trees)

# BOSSMAN is system variable, containing packages installed for BOSSMAN
# These packages will be ignored in diff.
# Don't commit them to a public repo, or else BOSSMAN comes knocking.
if [ ! -n "$BOSSMAN" ]; then
    echo ">>> Error: BOSSMAN variable is empty"
    exit 1
fi


# --step4/-4: skip steps 1-3, run only step 4
STEP4_ONLY=false
CLEAR_SEQ='\033[H\033[2J\033[3J' # home cursor, clear screen, clear scrollback
RESOLVE_PROMPT="   [c]ode / [s]kip / [h]ome→repo / [r]epo→home (whole file): "
STEP4_PROMPT="Start step 4? (Y/N): "
STEP3_PROMPT="   Copy to source? (Y/N): "
SKILL_PROMPT="   Add to SKILLS_ALLOW? (Y/N, N = never ask again): "
SKILL_PREVIEW_LINES=15
DENY_KEY="SKILLS_DENY" # comma-separated list, stored in the repo .env file
DENY_SEP=","
for arg in "$@"; do
    case "$arg" in
        --step4|-4) STEP4_ONLY=true ;;
    esac
done

# Left pane = local (src), right pane = repo (dest)
resolve_conflict() {
    local src="$1" dest="$2" choice
    while true; do
        read -r -p "$RESOLVE_PROMPT" choice </dev/tty
        case "$choice" in
            c) code --diff --wait "$src" "$dest"; return ;;
            h) cp "$src" "$dest"; return ;;
            r) cp "$dest" "$src"; return ;;
            s|"") return ;;
        esac
    done
}

SOURCE_DIR="$HOME"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIPT_PATH="$SCRIPT_DIR/$(basename "$0")"
DEST_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="$DEST_DIR/.env"

# "src_rel:dest_rel"
FILES=(
    ".claude/CLAUDE.md:claude/CLAUDE.md"
    ".claude/colored-usage.sh:claude/colored-usage.sh"
    ".claude/keybindings.json:claude/keybindings.json"
    ".claude/settings.json:claude/settings.json"
    ".claude/scripts/skill-learn.py:claude/scripts/skill-learn.py"
    "Library/LaunchAgents/com.kaustubh.skill-learn.learn.plist:claude/launchd/com.kaustubh.skill-learn.learn.plist"
    "Library/LaunchAgents/com.kaustubh.skill-learn.fold.plist:claude/launchd/com.kaustubh.skill-learn.fold.plist"
    ".claude/skills/.claude-plugin/marketplace.json:claude/skills/.claude-plugin/marketplace.json"
    ".claude/statusline.sh:claude/statusline.sh"
    ".config/ccstatusline/settings.json:ccstatusline/settings.json"
    ".gitconfig:gitconfig"
    "Library/Application Support/Code/User/settings.json:vscode/settings.json"
)

FOLDERS=(
    ".claude/hooks:claude/hooks"
    ".claude/plugins:claude/plugins"
    ".config/bat:bat"
    ".config/fastfetch:fastfetch"
    ".config/fish:fish"
    ".config/ghostty:ghostty"
    ".config/cmux:cmux"
    ".config/raycast/scripts:raycast/scripts"
)

# Only these skills are synced. Private skills live in the dotclaude repo.
SKILLS_SRC=".claude/skills"
SKILLS_DEST="claude/skills"
SKILLS_ALLOW=(
    "atomic-commits"
    "coding-principles"
    "commute"
    "compushup"
    "describe-pr"
    "design-taste-frontend"
    "frontend-design"
    "frontend-slides"
    "fullstack-guardian"
    "golang-pro"
    "improve-skill"
    "python-pro"
    "react-expert"
    "remember"
    "review"
    "simple-english"
    "the-fool"
    "tra"
    "ui-implement"
)
for skill in "${SKILLS_ALLOW[@]}"; do
    FOLDERS+=("$SKILLS_SRC/$skill:$SKILLS_DEST/$skill")
done

SKILLS_DENY=()
[ -f "$ENV_FILE" ] && IFS="$DENY_SEP" read -ra SKILLS_DENY <<< "$(rg -N -o "^$DENY_KEY=(.*)$" -r '$1' "$ENV_FILE")"

# Rewrites the DENY_KEY line in the .env file with the full SKILLS_DENY list.
deny_skill() {
    local tmp
    tmp="$(mktemp)"
    SKILLS_DENY+=("$1")
    { [ -f "$ENV_FILE" ] && rg -v "^$DENY_KEY=" "$ENV_FILE"; echo "$DENY_KEY=$(IFS="$DENY_SEP"; echo "${SKILLS_DENY[*]}")"; } > "$tmp"
    cat "$tmp" > "$ENV_FILE"
    rm "$tmp"
}

# Perl -i swaps the file, so the running bash keeps reading the old copy.
if ! $STEP4_ONLY; then
    echo -e "\n>> Step 0: Skills in Source, not in SKILLS_ALLOW or SKILLS_DENY"
    for dir in "$SOURCE_DIR/$SKILLS_SRC"/*/; do
        [ -d "$dir" ] || continue
        skill="$(basename "$dir")"
        [[ " ${SKILLS_ALLOW[*]} ${SKILLS_DENY[*]} " == *" $skill "* ]] && continue
        echo "   Consider adding: $skill"
        [ -f "$dir/SKILL.md" ] && bat --paging=never --line-range=":$SKILL_PREVIEW_LINES" "$dir/SKILL.md"
        while true; do
            read -r -p "$SKILL_PROMPT" add </dev/tty
            case "$add" in
                y|Y)
                    SKILL="$skill" perl -i -pe 'if (/^SKILLS_ALLOW=\(/) { $in = 1 } elsif ($in && /^\)/) { print "    \"$ENV{SKILL}\"\n"; $in = 0 }' "$SCRIPT_PATH"
                    SKILLS_ALLOW+=("$skill")
                    FOLDERS+=("$SKILLS_SRC/$skill:$SKILLS_DEST/$skill")
                    break ;;
                n|N) deny_skill "$skill"; break ;;
            esac
        done
    done
fi

FOLDERS_IGNORE=(
    ".git"
    "cache"
    "marketplaces" # claude
    "synced" # claude
    "__pycache__"
)

# Can use .gitignore, but I want to omit at script level
IGNORE_FILES=(
    "kdev.fish"
    "kprod.fish"
    "mat.fish"
    "pat.fish"
    # claude
    ".last_inuse_sweep"
    ".last_update_check"
    "install-counts-cache.json"
    "installed_plugins.json"
    "project-memory.json"
    "blocklist.json"
    "plugin-directory-cache-v2.json"
    # peon
    ".sound.pid"
    ".state.json"
    "meeting-detect"
)


has_ignored_component() {
    local path="$1"
    for ignore in "${FOLDERS_IGNORE[@]}"; do
        [[ "$path" == *"/$ignore/"* ]] && return 0
    done
    return 1
}

is_ignored_file() {
    local filename
    filename=$(basename "$1")
    [[ " ${IGNORE_FILES[*]} " =~ " ${filename} " ]] && return 0
    return 1
}

# "label|source_path|dest_path|origin"  (origin: FILE or folder src_rel)
PAIRS=()

for entry in "${FILES[@]}"; do
    IFS=':' read -r src_rel dest_rel <<< "$entry"
    is_ignored_file "$src_rel" && continue
    PAIRS+=("$src_rel|$SOURCE_DIR/$src_rel|$DEST_DIR/$dest_rel|FILE")
done

for entry in "${FOLDERS[@]}"; do
    IFS=':' read -r src_rel dest_rel <<< "$entry"
    src_dir="$SOURCE_DIR/$src_rel"
    dest_dir="$DEST_DIR/$dest_rel"

    all_rels=()

    if [ -d "$src_dir" ]; then
        while IFS= read -r -d '' f; do
            has_ignored_component "$f" && continue
            is_ignored_file "$f" && continue
            all_rels+=("${f#$src_dir/}")
        done < <(find "$src_dir" -type f -print0)
    fi

    if [ -d "$dest_dir" ]; then
        while IFS= read -r -d '' f; do
            has_ignored_component "$f" && continue
            is_ignored_file "$f" && continue
            all_rels+=("${f#$dest_dir/}")
        done < <(find "$dest_dir" -type f -print0)
    fi

    while IFS= read -r rel; do
        [ -z "$rel" ] && continue
        PAIRS+=("$src_rel/$rel|$src_dir/$rel|$dest_dir/$rel|$src_rel")
    done < <(printf '%s\n' "${all_rels[@]}" | sort -u)
done

if $STEP4_ONLY; then
    echo -e "\n>> Skipping steps 1-3 (--step4 mode)"
fi

if ! $STEP4_ONLY; then

echo -e "\n>> Step 1: Synced: in Source, in Destination"
for entry in "${PAIRS[@]}"; do
    IFS='|' read -r label src dest origin <<< "$entry"
    [ "$origin" != "FILE" ] && continue
    [ -f "$src" ] && [ -f "$dest" ] && cmp -s "$src" "$dest" && echo "   [file] $label"
done
for folder_entry in "${FOLDERS[@]}"; do
    IFS=':' read -r folder_src_rel _ <<< "$folder_entry"
    all_synced=true
    any_file=false
    for entry in "${PAIRS[@]}"; do
        IFS='|' read -r label src dest origin <<< "$entry"
        [ "$origin" != "$folder_src_rel" ] && continue
        any_file=true
        if [ -f "$src" ] && [ -f "$dest" ] && cmp -s "$src" "$dest"; then
            :
        else
            all_synced=false
            break
        fi
    done
    $any_file && $all_synced && echo "   [dir]  $folder_src_rel"
done

echo -e "\n>> Step 2: in Source, not in Destination. Copying now"
for entry in "${PAIRS[@]}"; do
    IFS='|' read -r label src dest origin <<< "$entry"
    if [ -f "$src" ] && [ ! -f "$dest" ]; then
        echo "   Copying: $label"
        mkdir -p "$(dirname "$dest")"
        cp "$src" "$dest"
    fi
done

echo -e "\n>> Step 3: not in Source, in Destination"
for entry in "${PAIRS[@]}"; do
    IFS='|' read -r label src dest origin <<< "$entry"
    if [ ! -f "$src" ] && [ -f "$dest" ]; then
        echo "   Consider copying: $label"
        bat --paging=never "$dest"
        while true; do
            read -r -p "$STEP3_PROMPT" copy </dev/tty
            case "$copy" in
                y|Y) mkdir -p "$(dirname "$src")"; cp "$dest" "$src"; break ;;
                n|N) break ;;
            esac
        done
    fi
done

fi # end !STEP4_ONLY

if ! $STEP4_ONLY; then
    while true; do
        read -r -p "$STEP4_PROMPT" proceed </dev/tty
        case "$proceed" in
            y|Y) break ;;
            n|N) exit 0 ;;
        esac
    done
fi

echo -e "\n>> Step 4: Conflict: in Source, in Destination"
for entry in "${PAIRS[@]}"; do
    IFS='|' read -r label src dest origin <<< "$entry"
    if [ -f "$src" ] && [ -f "$dest" ] && ! cmp -s "$src" "$dest"; then
        printf '%b' "$CLEAR_SEQ"
        echo -e "\n   >> Different content: $label"
        diff -u "$dest" "$src" | grep -v -E "$BOSSMAN" | diff-so-fancy
        resolve_conflict "$src" "$dest"
    fi
done

echo -e "\n\n|> General sync script completed"
