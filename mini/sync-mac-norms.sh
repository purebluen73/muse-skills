#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_HOME="${HOME}"
SCOPE="norms"
DRY_RUN=0
SKIP_AGENTS_MD=0
SKIP_SESSION_STATE=0
VERIFY_ONLY=0
TS="$(date '+%Y%m%d_%H%M%S')"

CORE_SKILLS=(
  agent-norms
  orchestration-v8
  personal-agent-norms
  architect
  benchmark-checklist
  blast-radius
  correct
  formal-verification
  how
  no-comments
  principles
  recall
  show-me-your-work
  statechart
  teach
  verify-skill-builder
  why
)

usage() {
  cat <<'EOF'
usage: sync-mac-norms.sh [options]

Options:
  --home <dir>            Target home directory (default: $HOME)
  --scope norms|all-mini  Sync 16 core norms+pstack skills or all *-mini skills (default: norms)
  --dry-run               Preview actions without writing anything
  --skip-agents-md        Do not sync ~/.codex/AGENTS.md and ~/.gemini/GEMINI.md
  --skip-session-state    Do not install mini/session-state-mini CLI
  --verify-only           Skip syncing and run verification checks only
  -h, --help              Show this help
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --home)
      shift
      [ "$#" -gt 0 ] || { echo "error: --home requires a directory" >&2; exit 1; }
      TARGET_HOME="$1"
      ;;
    --scope)
      shift
      [ "$#" -gt 0 ] || { echo "error: --scope requires norms or all-mini" >&2; exit 1; }
      SCOPE="$1"
      ;;
    --dry-run) DRY_RUN=1 ;;
    --skip-agents-md) SKIP_AGENTS_MD=1 ;;
    --skip-session-state) SKIP_SESSION_STATE=1 ;;
    --verify-only) VERIFY_ONLY=1 ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown option: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
  shift
done

case "$SCOPE" in
  norms|all-mini) ;;
  *) echo "error: invalid --scope '$SCOPE' (expected norms or all-mini)" >&2; exit 1 ;;
esac

if [ ! -d "$TARGET_HOME" ]; then
  echo "error: target home directory does not exist: $TARGET_HOME" >&2
  exit 1
fi

log_isolated() {
  echo "isolated_untouched: $TARGET_HOME/.paseo/config.json"
  echo "isolated_untouched: $TARGET_HOME/.ssh/"
  echo "isolated_untouched: $TARGET_HOME/.agents/BOOTSTRAP.md"
  echo "isolated_untouched: $TARGET_HOME/.agents/SESSION-STATE.md"
  echo "isolated_untouched: $TARGET_HOME/.agents/state/"
}

sync_file() {
  local src_file="$1"
  local dst_file="$2"
  local mode="$3"
  if [ -f "$dst_file" ] && cmp -s "$src_file" "$dst_file"; then
    echo "unchanged_file: $dst_file"
    return 0
  fi
  if [ "$DRY_RUN" -eq 1 ]; then
    if [ -e "$dst_file" ] || [ -L "$dst_file" ]; then
      echo "dry-run: would_backup_and_copy $dst_file"
    else
      echo "dry-run: would_copy $dst_file"
    fi
    return 0
  fi
  mkdir -p "$(dirname "$dst_file")"
  if [ -e "$dst_file" ] || [ -L "$dst_file" ]; then
    local backup_file="${dst_file}.bak.${TS}"
    cp -pR "$dst_file" "$backup_file"
    echo "backed_up: $backup_file"
  fi
  cp "$src_file" "$dst_file"
  chmod "$mode" "$dst_file"
  echo "synced_file: $dst_file"
}

sync_dir() {
  local src_dir="$1"
  local dst_dir="$2"
  if [ -d "$dst_dir" ] && [ ! -L "$dst_dir" ] && diff -rq -x '*.bak' -x '*.bak.*' -x '*.bak-*' -x '*.prev-*' -x '*.backup-*' -x '.DS_Store' -x '__pycache__' "$src_dir" "$dst_dir" >/dev/null 2>&1; then
    echo "unchanged_dir: $dst_dir"
    return 0
  fi
  if [ "$DRY_RUN" -eq 1 ]; then
    if [ -e "$dst_dir" ] || [ -L "$dst_dir" ]; then
      echo "dry-run: would_backup_and_sync_dir $dst_dir"
    else
      echo "dry-run: would_sync_dir $dst_dir"
    fi
    return 0
  fi
  mkdir -p "$(dirname "$dst_dir")"
  if [ -e "$dst_dir" ] || [ -L "$dst_dir" ]; then
    local backup_dir="${dst_dir}.bak.${TS}"
    mv "$dst_dir" "$backup_dir"
    echo "backed_up: $backup_dir"
  fi
  mkdir -p "$dst_dir"
  (
    cd "$src_dir"
    COPYFILE_DISABLE=1 tar --exclude='.DS_Store' --exclude='__pycache__' --exclude='*.pyc' --exclude='*.bak' --exclude='*.bak.*' --exclude='*.bak-*' --exclude='*.prev-*' --exclude='*.backup-*' -cf - .
  ) | (
    cd "$dst_dir"
    tar -xf -
  )
  echo "synced_dir: $dst_dir"
}

SELECTED_SKILL_NAMES=()
if [ "$SCOPE" = "norms" ]; then
  for skill_name in "${CORE_SKILLS[@]}"; do
    SELECTED_SKILL_NAMES+=("$skill_name")
  done
else
  for candidate_dir in "$SCRIPT_DIR"/*-mini; do
    [ -d "$candidate_dir" ] || continue
    [ -f "$candidate_dir/SKILL.md" ] || continue
    base_name="$(basename "$candidate_dir")"
    SELECTED_SKILL_NAMES+=("${base_name%-mini}")
  done
fi

if [ "$VERIFY_ONLY" -eq 0 ]; then
  log_isolated
  for skill_name in "${SELECTED_SKILL_NAMES[@]}"; do
    src_skill_dir="$SCRIPT_DIR/${skill_name}-mini"
    if [ ! -f "$src_skill_dir/SKILL.md" ]; then
      echo "error: missing skill source: $src_skill_dir/SKILL.md" >&2
      exit 1
    fi
    sync_dir "$src_skill_dir" "$TARGET_HOME/.agents/skills/${skill_name}"
  done

  if [ "$SKIP_AGENTS_MD" -eq 0 ]; then
    template_file="$SCRIPT_DIR/AGENTS.template.md"
    if [ ! -f "$template_file" ]; then
      echo "error: missing AGENTS template: $template_file" >&2
      exit 1
    fi
    sync_file "$template_file" "$TARGET_HOME/.codex/AGENTS.md" 0644
    sync_file "$template_file" "$TARGET_HOME/.gemini/GEMINI.md" 0644
  fi

  if [ "$SKIP_SESSION_STATE" -eq 0 ]; then
    installer="$SCRIPT_DIR/session-state-mini/install.sh"
    if [ ! -f "$installer" ]; then
      echo "error: missing session-state installer: $installer" >&2
      exit 1
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
      sh "$installer" --target-bin "$TARGET_HOME/.local/bin" --dry-run
    else
      sh "$installer" --target-bin "$TARGET_HOME/.local/bin"
    fi
  fi
fi

if [ "$DRY_RUN" -eq 1 ]; then
  echo "verify_skipped: dry-run mode"
  exit 0
fi

echo "=== VERIFY ==="
if [ "$SKIP_AGENTS_MD" -eq 0 ]; then
  agents_file="$TARGET_HOME/.codex/AGENTS.md"
  gemini_file="$TARGET_HOME/.gemini/GEMINI.md"
  sha_agents="$(shasum -a 256 "$agents_file" | awk '{print $1}')"
  sha_gemini="$(shasum -a 256 "$gemini_file" | awk '{print $1}')"
  if [ "$sha_agents" != "$sha_gemini" ]; then
    echo "error: AGENTS.md and GEMINI.md SHA256 mismatch" >&2
    exit 1
  fi
  echo "verify_ok: AGENTS.md == GEMINI.md ($sha_agents)"
fi

python3 -B - "$TARGET_HOME" "${SELECTED_SKILL_NAMES[@]}" <<'PY'
import pathlib, re, sys
target_home = pathlib.Path(sys.argv[1])
names = sys.argv[2:]
for name in names:
    skill_md = target_home / ".agents" / "skills" / name / "SKILL.md"
    if not skill_md.is_file():
        raise SystemExit(f"error: missing synced skill: {skill_md}")
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m or not re.search(r"^name:\s*\S+", m.group(1), re.M) or not re.search(r"^description:\s*\S+", m.group(1), re.M):
        raise SystemExit(f"error: invalid YAML frontmatter: {skill_md}")
print(f"verify_ok: skill_frontmatter={len(names)}/{len(names)}")
PY

if [ "$SKIP_SESSION_STATE" -eq 0 ]; then
  ss_bin="$TARGET_HOME/.local/bin/session-state"
  if [ ! -x "$ss_bin" ]; then
    echo "error: session-state binary not executable: $ss_bin" >&2
    exit 1
  fi
  HOME="$TARGET_HOME" "$ss_bin" --help >/dev/null
  echo "verify_ok: session-state --help"
  if [ -d "$TARGET_HOME/.agents/state/.git" ]; then
    HOME="$TARGET_HOME" "$ss_bin" doctor --json
  else
    echo "verify_note: state repo not initialized yet; run: HOME=\"$TARGET_HOME\" \"$ss_bin\" init --json"
  fi
fi

echo "done: sync-mac-norms complete"
