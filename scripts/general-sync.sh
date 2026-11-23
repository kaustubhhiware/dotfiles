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
DEST_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# "src_rel:dest_rel"
FILES=(
    ".claude/CLAUDE.md:claude/CLAUDE.md"
    ".claude/colored-usage.sh:claude/colored-usage.sh"
    ".claude/keybindings.json:claude/keybindings.json"
    ".claude/settings.json:claude/settings.json"
    ".claude/statusline.sh:claude/statusline.sh"
    ".config/ccstatusline/settings.json:ccstatusline/settings.json"
    ".gitconfig:gitconfig"
    "Library/Application Support/Code/User/settings.json:vscode/settings.json"
)

FOLDERS=(
    ".claude/hooks:claude/hooks"
    ".claude/plugins:claude/plugins"
    ".claude/skills:claude/skills"
    ".config/bat:bat"
    ".config/fastfetch:fastfetch"
    ".config/fish:fish"
    ".config/ghostty:ghostty"
    ".config/cmux:cmux"
    ".config/raycast/scripts:raycast/scripts"
)

FOLDERS_IGNORE=(
    ".git"
    "cache"
    "marketplaces" # claude
    "synced" # claude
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
