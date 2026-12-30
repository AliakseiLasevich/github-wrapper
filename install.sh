#!/usr/bin/env bash
# Install ghw to ~/.local/bin (or $GHW_INSTALL_DIR). Requires git + gh.
set -euo pipefail

DEST="${GHW_INSTALL_DIR:-$HOME/.local/bin}"
SRC="$(cd "$(dirname "$0")" && pwd)/ghw"

command -v git >/dev/null || { echo "git not found - install git first" >&2; exit 1; }
command -v gh  >/dev/null || { echo "gh not found - install GitHub CLI first" >&2; exit 1; }
python3 -c 'import yaml' 2>/dev/null || echo "note: PyYAML not found - ghw falls back to its own YAML parser (pip install pyyaml for niceness)"

mkdir -p "$DEST"
install -m 0755 "$SRC" "$DEST/ghw"
echo "installed: $DEST/ghw"

case ":$PATH:" in
  *":$DEST:"*) ;;
  *) echo "note: $DEST is not in PATH. Add to ~/.bashrc / ~/.zshrc:"; echo "  export PATH=\"$DEST:\$PATH\"" ;;
esac

# Auto-discover gh accounts (no prompts).
"$DEST/ghw" list >/dev/null 2>&1 || true
echo "next: ghw add <login>   (or just run 'ghw pull' - accounts are auto-discovered from gh)"
