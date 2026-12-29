#!/bin/sh
set -eu

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
SOURCE_BIN="$REPO_DIR/bin/session-state"
TARGET_BIN_DIR="${HOME}/.local/bin"
DRY_RUN=0

while [ "$#" -gt 0 ]; do
  case "$1" in
    --target-bin)
      shift
      if [ "$#" -eq 0 ]; then
        echo "error: --target-bin requires a directory argument" >&2
        exit 1
      fi
      TARGET_BIN_DIR="$1"
      ;;
    --dry-run)
      DRY_RUN=1
      ;;
    -h|--help)
      echo "usage: install.sh [--target-bin <dir>] [--dry-run]"
      exit 0
      ;;
    *)
      echo "error: unknown option: $1" >&2
      exit 1
      ;;
  esac
  shift
done

if [ ! -f "$SOURCE_BIN" ]; then
  echo "error: source binary not found at $SOURCE_BIN" >&2
  exit 1
fi

TARGET_LINK="$TARGET_BIN_DIR/session-state"

if [ "$DRY_RUN" -eq 1 ]; then
  if [ -L "$TARGET_LINK" ] && [ "$(/usr/bin/readlink "$TARGET_LINK")" = "$SOURCE_BIN" ]; then
    echo "dry-run: already_installed $TARGET_LINK -> $SOURCE_BIN"
  elif [ -e "$TARGET_LINK" ] || [ -L "$TARGET_LINK" ]; then
    echo "dry-run: would_backup_and_link $TARGET_LINK -> $SOURCE_BIN"
  else
    echo "dry-run: would_link $TARGET_LINK -> $SOURCE_BIN"
  fi
  exit 0
fi

/bin/mkdir -p "$TARGET_BIN_DIR"
/bin/chmod 0755 "$SOURCE_BIN"

if [ -L "$TARGET_LINK" ] && [ "$(/usr/bin/readlink "$TARGET_LINK")" = "$SOURCE_BIN" ]; then
  echo "already_installed: $TARGET_LINK -> $SOURCE_BIN"
  exit 0
fi

if [ -e "$TARGET_LINK" ] || [ -L "$TARGET_LINK" ]; then
  TS="$(/bin/date '+%Y%m%dT%H%M%S%z')"
  BACKUP="${TARGET_LINK}.bak.${TS}"
  /bin/mv "$TARGET_LINK" "$BACKUP"
  echo "backed_up: $BACKUP"
fi

/bin/ln -s "$SOURCE_BIN" "$TARGET_LINK"
echo "installed: $TARGET_LINK -> $SOURCE_BIN"
