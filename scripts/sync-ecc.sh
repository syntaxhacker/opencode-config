#!/bin/bash
# sync-ecc.sh — Update ECC files from npm package (no config overwrite)
set -euo pipefail

PKG="$HOME/.opencode/node_modules/ecc-universal"
SILENT=false
DRY_RUN=false

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=true ;;
    --silent)  SILENT=true ;;
    --help)    echo "Usage: $0 [--dry-run] [--silent]"; exit 0 ;;
  esac
done

if [ ! -d "$PKG" ]; then
  echo "❌ ecc-universal not found. Run: npm install ecc-universal"
  exit 1
fi

log() { [ "$SILENT" = false ] && echo "$@"; }

sync_dir() {
  local src="$1" dst="$2" label="$3"
  if [ ! -d "$src" ]; then
    log "  ⚠ source missing: $src (skipping $label)"
    return
  fi
  if [ "$DRY_RUN" = true ]; then
    log "  [dry-run] would sync: $label"
    log "    source: $src"
    log "    dest:   $dst"
  else
    mkdir -p "$dst"
    rsync -a --delete "$src"/ "$dst"/
    log "  ✅ synced $label ($(find "$dst" -type f | wc -l) files)"
  fi
}

# Detect agent prompt files in agents/*.md and extract body to prompts/agents/
sync_agent_prompts() {
  local src_agents="$PKG/agents" dst_prompts="$HOME/.opencode/prompts/agents"
  local count=0
  if [ ! -d "$src_agents" ]; then
    log "  ⚠ source missing: $src_agents (skipping agent prompts)"
    return
  fi
  mkdir -p "$dst_prompts"
  for md in "$src_agents"/*.md; do
    local name
    name=$(basename "$md" .md)
    local target="$dst_prompts/$name.txt"
    if [ "$DRY_RUN" = true ]; then
      log "  [dry-run] would extract prompt: $name -> $target"
    else
      # Strip YAML frontmatter (--- ... ---) and write body
      awk 'BEGIN{c=0} /^---$/{c++; next} c>=2{print}' "$md" > "$target"
      ((count++))
    fi
  done
  [ "$DRY_RUN" = false ] && log "  ✅ synced $count agent prompt files"
}

log "=== ECC Sync ==="
log ""

# 1. Update npm package
if [ "$DRY_RUN" = true ]; then
  log "  [dry-run] would run: npm update ecc-universal"
else
  log "  Updating ecc-universal package..."
  cd "$HOME/.opencode"
  npm update ecc-universal 2>&1 | tail -3
  log ""
fi

# 2. Sync directories
sync_dir "$PKG/.opencode/commands" "$HOME/.opencode/commands" "commands"
sync_dir "$PKG/.opencode/prompts" "$HOME/.opencode/prompts" "prompts"
sync_dir "$PKG/.opencode/instructions" "$HOME/.opencode/instructions" "instructions"
sync_dir "$PKG/skills" "$HOME/.opencode/skills" "skills"
sync_agent_prompts

# 3. Always maintain AGENTS.md
if [ -f "$PKG/AGENTS.md" ]; then
  if [ "$DRY_RUN" = true ]; then
    log "  [dry-run] would update: AGENTS.md"
  else
    cp "$PKG/AGENTS.md" "$HOME/.opencode/AGENTS.md"
    log "  ✅ updated AGENTS.md"
  fi
fi

log ""
if [ "$DRY_RUN" = true ]; then
  log "=== Dry-run complete. Run without --dry-run to apply ==="
else
  log "=== Sync complete ==="
  log ""
  log "⚠  Note: Your opencode.json was NOT touched."
  log "   If ECC added new agents/commands, merge them manually from:"
  log "   $PKG/.opencode/opencode.json"
fi
