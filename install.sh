#!/bin/sh
# Install the Harness Slim skill into always-on rule files. POSIX sh, no dependencies.
#
# In a project (run from the project folder):
#   sh install.sh              auto-detect the tools used in this folder, or ask
#   sh install.sh --claude     append to CLAUDE.md (always on)
#   sh install.sh --codex      append to AGENTS.md (always on)
#   sh install.sh --cursor     .cursor/rules/harness-slim.mdc
#   sh install.sh --gemini     append to GEMINI.md
#   sh install.sh --agents     AGENTS.md (create it, or append if it exists)
#   sh install.sh --copilot    append to .github/copilot-instructions.md
#   sh install.sh --windsurf   .windsurf/rules/harness-slim.md
#   sh install.sh --cline      .clinerules/harness-slim.md
#   sh install.sh --roo        .roo/rules/harness-slim.md
#
# For every project and session (user-level):
#   sh install.sh --global            all tools, in your home folder
#   sh install.sh --global --claude   append to ~/.claude/CLAUDE.md
#   sh install.sh --global --codex    append to ~/.codex/AGENTS.md
#   sh install.sh --global --gemini   ~/.gemini/GEMINI.md
#   sh install.sh --global --agents   ~/.codex/AGENTS.md
#   sh install.sh --global --opencode append to ~/.config/opencode/AGENTS.md
#
# Chat apps (ChatGPT, Claude, Gemini and others): paste the Short version
# from SKILL.md into the app's custom instructions.
#
#   --all       every tool      --dry-run   show what would change, write nothing
#
# Files are copied from this checkout when the script sits inside the
# repository, otherwise downloaded from GitHub.

set -eu

RAW="https://raw.githubusercontent.com/Moaz-Khur/harness-slim/main"
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DRY=0
GLOBAL=0
TARGETS=""

usage() {
  sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'
}

add() {
  case " $TARGETS " in *" $1 "*) ;; *) TARGETS="$TARGETS $1" ;; esac
}

for arg in "$@"; do
  case "$arg" in
    --claude) add claude ;;
    --codex) add codex ;;
    --cursor) add cursor ;;
    --gemini) add gemini ;;
    --agents) add agents ;;
    --copilot) add copilot ;;
    --windsurf) add windsurf ;;
    --cline) add cline ;;
    --roo) add roo ;;
    --opencode) add opencode ;;
    --all) add claude; add codex; add cursor; add gemini; add agents; add copilot; add windsurf; add cline; add roo ;;
    --global) GLOBAL=1 ;;
    --dry-run) DRY=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; usage >&2; exit 2 ;;
  esac
done

if [ "$GLOBAL" -eq 1 ]; then
  [ -z "$TARGETS" ] && { add claude; add codex; add cursor; add gemini; add agents; add opencode; }
  BASE="$HOME"
else
  BASE="."
fi

if [ -z "$TARGETS" ]; then
  [ -d .claude ] && add claude
  { [ -d .agents ] || [ -d .codex ]; } && add codex
  { [ -d .cursor ] || [ -f .cursorrules ]; } && add cursor
  { [ -d .gemini ] || [ -f GEMINI.md ]; } && add gemini
  [ -f AGENTS.md ] && add agents
  { [ -d .github ] || [ -f .github/copilot-instructions.md ]; } && add copilot
  { [ -d .windsurf ] || [ -f .windsurfrules ]; } && add windsurf
  { [ -d .clinerules ] || [ -f .clinerules ]; } && add cline
  { [ -d .roo ] || [ -d .roorules ]; } && add roo
  [ -d .opencode ] && add agents
  if [ -z "$TARGETS" ]; then
    if [ -t 0 ]; then
      echo "No tool detected in this folder."
      printf "Install for which? (claude codex cursor gemini agents copilot windsurf cline roo, or all) [agents]: "
      read -r answer || answer=""
      [ -z "$answer" ] && answer=agents
      for t in $answer; do
        case "$t" in
          claude|codex|cursor|gemini|agents|copilot|windsurf|cline|roo|opencode) add "$t" ;;
          all) add claude; add codex; add cursor; add gemini; add agents; add copilot; add windsurf; add cline; add roo ;;
          *) echo "Unknown choice: $t" >&2; exit 2 ;;
        esac
      done
    else
      add agents
    fi
  fi
fi

fetch() {
  # fetch <path in repo> <destination>
  if [ -f "$HERE/$1" ]; then
    cp "$HERE/$1" "$2"
  elif command -v curl >/dev/null 2>&1; then
    curl -fsSL "$RAW/$1" -o "$2"
  elif command -v wget >/dev/null 2>&1; then
    wget -q "$RAW/$1" -O "$2"
  else
    echo "Need curl or wget to download $1." >&2
    exit 1
  fi
}

TMP=$(mktemp -d 2>/dev/null || mktemp -d -t harnessslim)
trap 'rm -rf "$TMP"' EXIT

place() {
  # place <repo file> <destination file>
  if [ -f "$2" ] && grep -q '^# Harness Slim$' "$2"; then
    echo "$2 already contains Harness Slim; left unchanged"
    return
  fi
  if [ "$DRY" -eq 1 ]; then
    echo "would write $2"
    return
  fi
  mkdir -p "$(dirname -- "$2")"
  fetch "$1" "$2"
  echo "wrote $2"
}

append() {
  # append <repo file> <destination file>
  if [ -f "$2" ] && grep -q '^# Harness Slim$' "$2"; then
    echo "$2 already contains Harness Slim; left unchanged"
    return
  fi
  if [ "$DRY" -eq 1 ]; then
    if [ -f "$2" ]; then echo "would append to $2"; else echo "would write $2"; fi
    return
  fi
  mkdir -p "$(dirname -- "$2")"
  fetch "$1" "$TMP/src"
  if [ -f "$2" ]; then
    printf '\n' >> "$2"
    cat "$TMP/src" >> "$2"
    echo "appended to $2"
  else
    cp "$TMP/src" "$2"
    echo "wrote $2"
  fi
}

for t in $TARGETS; do
  if [ "$GLOBAL" -eq 1 ]; then
    case "$t" in
      claude) append SKILL.md "$BASE/.claude/CLAUDE.md" ;;
      codex) append AGENTS.md "$BASE/.codex/AGENTS.md" ;;
      gemini) append SKILL.md "$BASE/.gemini/GEMINI.md" ;;
      agents) append AGENTS.md "$BASE/.codex/AGENTS.md" ;;
      cursor) echo "Cursor keeps global rules in its settings: paste the Short version from SKILL.md into Cursor Settings > Rules (User Rules)." ;;
      opencode) append AGENTS.md "$BASE/.config/opencode/AGENTS.md" ;;
      copilot|windsurf|cline|roo) echo "$t: no standard user-level file is written; install it in each project (run without --global), or paste the Short version from SKILL.md into the tool's global rules setting." ;;
    esac
  else
    case "$t" in
      claude) append SKILL.md CLAUDE.md ;;
      codex) append AGENTS.md AGENTS.md ;;
      cursor) place .cursor/rules/harness-slim.mdc .cursor/rules/harness-slim.mdc ;;
      gemini) append SKILL.md GEMINI.md ;;
      agents) append AGENTS.md AGENTS.md ;;
      opencode) append AGENTS.md AGENTS.md ;;
      copilot) append AGENTS.md .github/copilot-instructions.md ;;
      windsurf) place AGENTS.md .windsurf/rules/harness-slim.md ;;
      cline) if [ -f .clinerules ]; then append AGENTS.md .clinerules; else place AGENTS.md .clinerules/harness-slim.md; fi ;;
      roo) place AGENTS.md .roo/rules/harness-slim.md ;;
    esac
  fi
done

[ "$DRY" -eq 1 ] && echo "Dry run: nothing was written."
exit 0
