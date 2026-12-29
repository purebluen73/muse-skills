# session-state-mini

Portable, local-git-backed single-entrypoint CLI for managing `~/.agents/SESSION-STATE.md` as a compact active-project index (`<= 20 KB`, `<= 260 lines`) without hand-editing or leaving stray `.bak` files.

## Portability & Defaults

- Uses `#!/usr/bin/env python3` with `sys.dont_write_bytecode = True` (no hardcoded Homebrew Python path, no `__pycache__` writes).
- Resolves `git` via `SESSION_STATE_GIT_BIN` (if set, fail-closed) → `PATH` → `/opt/homebrew/bin/git`, `/usr/local/bin/git`, `/usr/bin/git`.
- Resolves defaults dynamically from `Path.home()`:
  - `--state-dir`: `~/.agents/state`
  - `--live-file`: `~/.agents/SESSION-STATE.md`
  - `audit-backups --agents-dir`: `~/.agents`
- No private project names are compiled in. Legacy clustering rules for `migrate-legacy` can be supplied externally via `--cluster-rules <file.json>`, `SESSION_STATE_CLUSTER_RULES`, or `~/.agents/state-cluster-rules.json`.

Format of a cluster-rules JSON file:

```json
[
  {"slug": "alpha-core", "label": "Alpha Core", "keywords": ["alpha core", "alpha"]}
]
```

## Install & Verify

```bash
./install.sh
~/.local/bin/session-state init --json
~/.local/bin/session-state doctor --json
python3 -B -m unittest discover -s ./tests -v
```

`install.sh` defaults to `${HOME}/.local/bin` (override with `--target-bin <dir>` or preview with `--dry-run`) and is idempotent.

## Security Guarantees

- Local-only git repository (`0` remotes enforced; `0o700` dir, `0o600` files).
- Refuses symlinked `.git`, gitfiles, `commondir`, `core.worktree`, enclosing foreign git repos, and `/tmp` or `/private/tmp` paths.
- Advisory `flock` locking for concurrent updates, atomic writes, strict JSON schema validation, UTF-8 byte/line budget checks, sensitive-token redaction/blocking without echoing secrets, and `capture-external` drift preservation.
