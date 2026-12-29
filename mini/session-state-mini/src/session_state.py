#!/usr/bin/env python3
"""Single-entrypoint engineering CLI for SESSION-STATE.md backed by a local-only git repo."""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import fcntl
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

sys.dont_write_bytecode = True


def _resolve_git_bin() -> str:
    env_git = os.environ.get("SESSION_STATE_GIT_BIN")
    if env_git is not None:
        if env_git and os.path.isfile(env_git) and os.access(env_git, os.X_OK):
            return env_git
        raise SessionStateError(
            "git_not_found",
            f"SESSION_STATE_GIT_BIN is not an executable file: {env_git}",
        )
    found = shutil.which("git")
    if found:
        return found
    for candidate in ("/opt/homebrew/bin/git", "/usr/local/bin/git", "/usr/bin/git"):
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    raise SessionStateError(
        "git_not_found",
        "No executable git binary found in PATH or standard locations; set SESSION_STATE_GIT_BIN.",
    )


def _default_agents_dir() -> str:
    return str(Path.home() / ".agents")


def _default_state_dir() -> str:
    return str(Path.home() / ".agents" / "state")


def _default_live_file() -> str:
    return str(Path.home() / ".agents" / "SESSION-STATE.md")
DEFAULT_MAX_LIVE_BYTES = 20480
DEFAULT_MAX_LIVE_LINES = 260
DEFAULT_MAX_PROJECT_SUMMARY_BYTES = 1800
DEFAULT_MAX_CONSTRAINTS = 8
DEFAULT_MAX_CONSTRAINT_CHARS = 200
DEFAULT_MAX_TITLE_CHARS = 120
DEFAULT_MAX_REF_CHARS = 120
DEFAULT_MAX_NEXT_STEP_CHARS = 300
SCHEMA_VERSION = 1

LOCAL_TZ = dt.timezone(dt.timedelta(hours=8))

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
ALLOWED_STATUSES = ("active", "paused", "blocked")
TOP_LEVEL_KEYS = frozenset({
    "schema_version",
    "max_live_bytes",
    "max_live_lines",
    "max_project_summary_bytes",
    "last_rendered_sha256",
    "projects",
})
PROJECT_KEYS = frozenset({
    "project",
    "title",
    "status",
    "current_ref",
    "summary",
    "constraints",
    "next_step",
    "evidence_path",
    "updated_at",
    "updated_by",
    "revision",
})
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

FORBIDDEN_TEMP_ROOTS = ("/tmp", "/private/tmp")

# Do not rely on \b so underscore-prefixed strings (e.g. foo_sk-...) cannot bypass detection.
SENSITIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private_key", re.compile(r"-----BEGIN [A-Z0-9 _-]*PRIVATE KEY(?: BLOCK)?-----")),
    ("openai_key", re.compile(r"(?<![A-Za-z0-9])sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{12,}")),
    ("github_token", re.compile(r"(?<![A-Za-z0-9])(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("google_api_key", re.compile(r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{20,}")),
    ("aws_access_key", re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Za-z0-9])")),
    ("gitlab_token", re.compile(r"(?<![A-Za-z0-9])glpat-[A-Za-z0-9_-]{16,}")),
    ("slack_token", re.compile(r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{12,}")),
    ("bearer_token", re.compile(r"(?i)(?<![A-Za-z0-9])bearer\s+[A-Za-z0-9._~+/=-]{16,}")),
    ("jwt_token", re.compile(r"(?<![A-Za-z0-9])eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
)

DEFAULT_LEGACY_CLUSTER_RULES: tuple[tuple[str, str, tuple[str, ...]], ...] = ()

LEGACY_PATH_RE = re.compile(r"(/(?:Users|home)/[A-Za-z0-9._\-/\u4e00-\u9fff]+)")
LEGACY_DATE_RE = re.compile(r"(20\d{2})[-]?(\d{2})[-]?(\d{2})(?:[T ](\d{2}):?(\d{2})(?::?(\d{2}))?)?")
LEGACY_REF_RE = re.compile(r"`([0-9a-f]{7,40})`")


class SessionStateError(Exception):
    def __init__(self, code: str, message: str, exit_code: int = 1, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.exit_code = exit_code
        self.details = details or {}


def now_local() -> dt.datetime:
    return dt.datetime.now(LOCAL_TZ)


def iso_now() -> str:
    return now_local().isoformat(timespec="seconds")


def stamp_compact() -> str:
    return now_local().strftime("%Y%m%dT%H%M%S%z")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


# ---------- Unified security guards ----------


def _is_forbidden_temp_path(candidate: str) -> bool:
    norm = os.path.normcase(os.path.normpath(candidate)).lower()
    for root in FORBIDDEN_TEMP_ROOTS:
        if norm == root or norm.startswith(root + "/"):
            return True
    return False


def _assert_no_symlink_components(abs_path: str, label: str) -> None:
    parts = Path(abs_path).parts
    if not parts:
        raise SessionStateError("invalid_path", f"{label} is empty; pass an absolute path.")
    cur = parts[0]
    for part in parts[1:]:
        cur = os.path.join(cur, part)
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            # Remaining components do not exist yet; nothing further can be a symlink.
            break
        if stat.S_ISLNK(st.st_mode):
            raise SessionStateError(
                "symlink_path_forbidden",
                f"{label} traverses or ends at a symlink; pass a real non-symlink path.",
            )


def validate_safe_path(
    raw_path: str,
    *,
    allow_tilde: bool = True,
    check_write_target: bool = False,
    label: str = "path",
) -> Path:
    if not isinstance(raw_path, str) or not raw_path or not raw_path.strip():
        raise SessionStateError("invalid_path", f"{label} must be a non-empty string.")
    if "\x00" in raw_path or "\n" in raw_path or "\r" in raw_path:
        raise SessionStateError("invalid_path", f"{label} contains forbidden control characters.")
    if raw_path != raw_path.strip():
        raise SessionStateError("invalid_path", f"{label} must not have leading or trailing whitespace.")

    expanded = raw_path
    if raw_path.startswith("~"):
        if not allow_tilde or (raw_path != "~" and not raw_path.startswith("~/")):
            raise SessionStateError("invalid_path", f"{label} must be an absolute path or start with '~/'.")
        expanded = os.path.expanduser(raw_path)

    if not expanded.startswith("/"):
        raise SessionStateError("invalid_path", f"{label} must be an absolute path.")

    lexical_norm = os.path.normpath(expanded)
    if _is_forbidden_temp_path(expanded) or _is_forbidden_temp_path(lexical_norm):
        raise SessionStateError(
            "forbidden_temp_path",
            f"{label} must not point under /tmp or /private/tmp; use a persistent directory under home.",
        )

    # Check every existing prefix resolved through realpath to catch symlink escapes to /tmp.
    parts = Path(lexical_norm).parts
    cur = parts[0]
    for part in parts[1:]:
        cur = os.path.join(cur, part)
        if os.path.lexists(cur):
            real_cur = os.path.realpath(cur)
            if _is_forbidden_temp_path(real_cur):
                raise SessionStateError(
                    "forbidden_temp_path",
                    f"{label} resolves under /tmp or /private/tmp; use a persistent directory under home.",
                )

    real_full = os.path.realpath(lexical_norm)
    if _is_forbidden_temp_path(real_full):
        raise SessionStateError(
            "forbidden_temp_path",
            f"{label} resolves under /tmp or /private/tmp; use a persistent directory under home.",
        )

    if check_write_target:
        _assert_no_symlink_components(lexical_norm, label)

    return Path(lexical_norm)


def scan_sensitive_text(text: str) -> list[str]:
    hits: list[str] = []
    for name, pat in SENSITIVE_PATTERNS:
        if pat.search(text):
            hits.append(name)
    return hits


def assert_no_sensitive_text(text: str, field_name: str) -> None:
    hits = scan_sensitive_text(text)
    if hits:
        # Never echo input text or matched secret substrings.
        raise SessionStateError(
            f"sensitive_content_detected:{hits[0]}",
            f"Field '{field_name}' matched sensitive pattern '{hits[0]}'; remove credentials before running session-state.",
        )


def redact_sensitive_text(text: str) -> tuple[str, int]:
    total = 0
    out = text
    for name, pat in SENSITIVE_PATTERNS:
        out, n = pat.subn(f"[REDACTED:{name}]", out)
        total += n
    return out, total


def _no_duplicate_keys_hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise SessionStateError(
                "duplicate_json_key",
                "JSON payload contains duplicate object keys; fix the file before retrying.",
            )
        obj[k] = v
    return obj


def load_json_strict(path: Path) -> Any:
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        raise SessionStateError("json_read_failed", f"Failed to read JSON file ({exc.__class__.__name__}).") from exc
    try:
        raw_text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise SessionStateError("invalid_utf8", "State JSON file is not valid UTF-8.") from exc
    try:
        return json.loads(raw_text, object_pairs_hook=_no_duplicate_keys_hook)
    except json.JSONDecodeError as exc:
        raise SessionStateError("invalid_json", "State JSON file failed strict parsing.") from exc


def atomic_write_private(path: Path, content: bytes, mode: int = 0o600) -> None:
    validate_safe_path(str(path), allow_tilde=False, check_write_target=True, label="write_target")
    parent = path.parent
    if not parent.exists():
        parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        os.chmod(parent, 0o700)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.tmp.", dir=str(parent))
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, "wb") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_name, path)
        os.chmod(path, mode)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def ensure_private_dir(path: Path) -> None:
    validate_safe_path(str(path), allow_tilde=False, check_write_target=True, label="directory")
    if path.exists():
        if not path.is_dir():
            raise SessionStateError("not_a_directory", "Expected a directory at the configured path.")
        os.chmod(path, 0o700)
    else:
        path.mkdir(parents=True, mode=0o700, exist_ok=True)
        os.chmod(path, 0o700)


# ---------- Git wrapper (local-only) ----------


def _clean_git_env() -> dict[str, str]:
    env = dict(os.environ)
    for k in (
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_COMMON_DIR",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    ):
        env.pop(k, None)
    return env


def run_git(state_dir: Path, args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = [_resolve_git_bin(), "--no-optional-locks", "-C", str(state_dir), *args]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="strict",
        env=_clean_git_env(),
    )
    if check and proc.returncode != 0:
        raise SessionStateError(
            "git_command_failed",
            f"Local git command failed ({args[0]}); run 'session-state doctor' to inspect repository state.",
        )
    return proc


def _find_nearest_existing_dir(path: Path) -> Path:
    cur = path
    while not cur.exists():
        if cur.parent == cur:
            break
        cur = cur.parent
    return cur


def _assert_git_root_self(state_dir: Path) -> None:
    dot_git = state_dir / ".git"
    if not os.path.lexists(dot_git):
        raise SessionStateError(
            "state_repo_not_initialized",
            "State directory is not an initialized git repo; run 'session-state init' first.",
        )
    st = os.lstat(dot_git)
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        raise SessionStateError(
            "foreign_git_dir_forbidden",
            "State directory '.git' must be a real directory, not a symlink or gitfile.",
        )
    for internal in ("config", "commondir"):
        p = dot_git / internal
        if os.path.lexists(p):
            if stat.S_ISLNK(os.lstat(p).st_mode):
                raise SessionStateError(
                    "foreign_git_dir_forbidden",
                    f"State repository '.git/{internal}' must not be a symlink.",
                )
            if internal == "commondir":
                raise SessionStateError(
                    "foreign_git_dir_forbidden",
                    "State repository must not use a shared '.git/commondir' (linked worktree forbidden).",
                )
    proc = run_git(
        state_dir,
        ["rev-parse", "--path-format=absolute", "--show-toplevel", "--absolute-git-dir", "--git-common-dir"],
        check=False,
    )
    if proc.returncode != 0:
        raise SessionStateError(
            "state_repo_not_initialized",
            "State directory is not an initialized git repo; run 'session-state init' first.",
        )
    lines = [l.strip() for l in proc.stdout.splitlines() if l.strip()]
    if len(lines) != 3 or not all(os.path.isabs(x) for x in lines):
        raise SessionStateError(
            "foreign_git_dir_forbidden",
            "Unable to verify isolated git directory identity.",
        )
    toplevel = os.path.realpath(lines[0])
    abs_git_dir = os.path.realpath(lines[1])
    common_git_dir = os.path.realpath(lines[2])
    expected_root = os.path.realpath(str(state_dir))
    expected_git_dir = os.path.realpath(str(dot_git))
    if toplevel != expected_root or abs_git_dir != expected_git_dir or common_git_dir != expected_git_dir:
        raise SessionStateError(
            "foreign_git_dir_forbidden",
            "State directory git paths do not resolve strictly to this directory; refuse cross-repo access.",
        )
    wt_proc = run_git(state_dir, ["config", "--local", "--get", "core.worktree"], check=False)
    if wt_proc.returncode == 0:
        raise SessionStateError(
            "foreign_git_dir_forbidden",
            "State repository must not set core.worktree.",
        )


def _check_enclosing_git_repo_for_init(state_dir: Path, allow_nested_init: bool) -> None:
    if os.path.lexists(state_dir / ".git"):
        _assert_git_root_self(state_dir)
        assert_no_git_remotes(state_dir)
        if not (state_dir / "projects.json").exists():
            head_proc = run_git(state_dir, ["rev-parse", "--verify", "HEAD"], check=False)
            if head_proc.returncode == 0:
                raise SessionStateError(
                    "foreign_git_repo_detected",
                    "Refusing to initialize inside an existing git repository that already has commits and no projects.json.",
                )
        return
    nearest = _find_nearest_existing_dir(state_dir)
    proc = subprocess.run(
        [_resolve_git_bin(), "--no-optional-locks", "-C", str(nearest), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_clean_git_env(),
    )
    if proc.returncode == 0:
        outer = os.path.realpath(proc.stdout.strip())
        if outer != os.path.realpath(str(state_dir)) and not allow_nested_init:
            raise SessionStateError(
                "nested_inside_git_repo",
                "Refusing to initialize state repo inside an enclosing git repository; pass a standalone path (e.g. ~/.agents/state) or --allow-nested-init for isolated previews.",
            )


def assert_no_git_remotes(state_dir: Path) -> None:
    proc = run_git(state_dir, ["remote"], check=True)
    if proc.stdout.strip():
        raise SessionStateError(
            "git_remote_forbidden",
            "State repository must remain strictly local with zero remotes; remove configured git remotes before continuing.",
        )


# ---------- Locking ----------


@contextmanager
def state_lock(state_dir: Path) -> Iterator[None]:
    lock_path = state_dir / ".lock"
    validate_safe_path(str(lock_path), allow_tilde=False, check_write_target=True, label="lock_file")
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
    try:
        os.fchmod(fd, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


# ---------- Schema validation & rendering ----------


def _validate_single_line(val: Any, field: str, max_chars: int) -> str:
    if not isinstance(val, str):
        raise SessionStateError("schema_violation", f"Field '{field}' must be a string.")
    s = val.strip()
    if not s:
        raise SessionStateError("schema_violation", f"Field '{field}' must be non-empty.")
    if "\n" in s or "\r" in s or "\x00" in s:
        raise SessionStateError("schema_violation", f"Field '{field}' must be a single line.")
    if len(s) > max_chars:
        raise SessionStateError("schema_violation", f"Field '{field}' exceeds {max_chars} characters.")
    assert_no_sensitive_text(s, field)
    return s


def validate_project_record(slug: str, raw: Any, max_summary_bytes: int) -> dict[str, Any]:
    if not isinstance(slug, str) or not SLUG_RE.match(slug):
        raise SessionStateError(
            "invalid_project_slug",
            "Project slug must match ^[a-z0-9][a-z0-9._-]{0,63}$.",
        )
    if not isinstance(raw, dict):
        raise SessionStateError("schema_violation", f"Project '{slug}' entry must be an object.")
    unknown = set(raw.keys()) - PROJECT_KEYS
    missing = PROJECT_KEYS - set(raw.keys())
    if unknown:
        raise SessionStateError("schema_violation", f"Project '{slug}' has unexpected field(s).")
    if missing:
        raise SessionStateError("schema_violation", f"Project '{slug}' is missing required field(s).")
    if raw["project"] != slug:
        raise SessionStateError("schema_violation", f"Project '{slug}' key does not match record.project.")

    title = _validate_single_line(raw["title"], "title", DEFAULT_MAX_TITLE_CHARS)
    status = raw["status"]
    if not isinstance(status, str) or status not in ALLOWED_STATUSES:
        raise SessionStateError(
            "schema_violation",
            "Project status must be one of: active, paused, blocked (use 'archive' for completed projects).",
        )
    current_ref = _validate_single_line(raw["current_ref"], "current_ref", DEFAULT_MAX_REF_CHARS)

    summary = raw["summary"]
    if not isinstance(summary, str) or not summary.strip():
        raise SessionStateError("schema_violation", "Field 'summary' must be non-empty.")
    if "\x00" in summary:
        raise SessionStateError("schema_violation", "Field 'summary' contains NUL byte.")
    summary = summary.strip()
    if len(summary.encode("utf-8")) > max_summary_bytes:
        raise SessionStateError(
            "project_summary_too_large",
            f"Field 'summary' exceeds {max_summary_bytes} UTF-8 bytes; tighten the summary and move history to evidence.",
            exit_code=2,
        )
    assert_no_sensitive_text(summary, "summary")

    constraints_raw = raw["constraints"]
    if not isinstance(constraints_raw, list):
        raise SessionStateError("schema_violation", "Field 'constraints' must be a list of strings.")
    if len(constraints_raw) > DEFAULT_MAX_CONSTRAINTS:
        raise SessionStateError(
            "schema_violation",
            f"Field 'constraints' allows at most {DEFAULT_MAX_CONSTRAINTS} items.",
        )
    constraints = [_validate_single_line(c, "constraints", DEFAULT_MAX_CONSTRAINT_CHARS) for c in constraints_raw]

    next_step = _validate_single_line(raw["next_step"], "next_step", DEFAULT_MAX_NEXT_STEP_CHARS)
    ev_raw = raw["evidence_path"]
    if not isinstance(ev_raw, str):
        raise SessionStateError("schema_violation", "Field 'evidence_path' must be a string.")
    assert_no_sensitive_text(ev_raw, "evidence_path")
    ev_path = validate_safe_path(ev_raw, allow_tilde=True, check_write_target=False, label="evidence_path")

    updated_at = _validate_single_line(raw["updated_at"], "updated_at", 40)
    try:
        dt.datetime.fromisoformat(updated_at)
    except ValueError as exc:
        raise SessionStateError("schema_violation", "Field 'updated_at' must be valid ISO8601.") from exc
    updated_by = _validate_single_line(raw["updated_by"], "updated_by", 80)

    revision = raw["revision"]
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        raise SessionStateError("schema_violation", "Field 'revision' must be a positive integer.")

    return {
        "project": slug,
        "title": title,
        "status": status,
        "current_ref": current_ref,
        "summary": summary,
        "constraints": constraints,
        "next_step": next_step,
        "evidence_path": str(ev_path),
        "updated_at": updated_at,
        "updated_by": updated_by,
        "revision": revision,
    }


def validate_store(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise SessionStateError("schema_violation", "projects.json root must be a JSON object.")
    unknown = set(data.keys()) - TOP_LEVEL_KEYS
    missing = TOP_LEVEL_KEYS - set(data.keys())
    if unknown:
        raise SessionStateError("schema_violation", "projects.json contains unknown top-level field(s).")
    if missing:
        raise SessionStateError("schema_violation", "projects.json is missing required top-level field(s).")
    if data["schema_version"] != SCHEMA_VERSION:
        raise SessionStateError("schema_violation", f"Unsupported schema_version; expected {SCHEMA_VERSION}.")

    max_live_bytes = data["max_live_bytes"]
    max_live_lines = data["max_live_lines"]
    max_summary_bytes = data["max_project_summary_bytes"]
    for label, v, lo, hi in (
        ("max_live_bytes", max_live_bytes, 1024, 65536),
        ("max_live_lines", max_live_lines, 20, 1000),
        ("max_project_summary_bytes", max_summary_bytes, 100, 8192),
    ):
        if not isinstance(v, int) or isinstance(v, bool) or not (lo <= v <= hi):
            raise SessionStateError("schema_violation", f"Field '{label}' must be an int in [{lo}, {hi}].")

    last_sha = data["last_rendered_sha256"]
    if last_sha is not None and (not isinstance(last_sha, str) or not SHA256_RE.match(last_sha)):
        raise SessionStateError("schema_violation", "Field 'last_rendered_sha256' must be null or a 64-char hex sha256.")

    projects_raw = data["projects"]
    if not isinstance(projects_raw, dict):
        raise SessionStateError("schema_violation", "Field 'projects' must be a JSON object.")
    projects = {
        slug: validate_project_record(slug, rec, max_summary_bytes)
        for slug, rec in projects_raw.items()
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "max_live_bytes": max_live_bytes,
        "max_live_lines": max_live_lines,
        "max_project_summary_bytes": max_summary_bytes,
        "last_rendered_sha256": last_sha,
        "projects": projects,
    }


def _md_escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _render_project_block(rec: dict[str, Any]) -> str:
    lines = [
        f"## {rec['title']} (`{rec['project']}`)",
        f"- 状态：`{rec['status']}` | 修订：`r{rec['revision']}` | 更新：`{rec['updated_at']}` by `{rec['updated_by']}`",
        f"- 当前基线：`{rec['current_ref']}`",
        f"- 摘要：{rec['summary'].replace(chr(10), ' ')}",
    ]
    if rec["constraints"]:
        joined = "；".join(rec["constraints"])
        lines.append(f"- 生效约束：{joined}")
    lines.append(f"- 下一步：{rec['next_step']}")
    lines.append(f"- 证据：`{rec['evidence_path']}`")
    return "\n".join(lines)


def render_live_markdown(store: dict[str, Any]) -> bytes:
    """Deterministic rendering depending only on projects and budgets, never on last_rendered_sha256."""
    projects_sorted = sorted(
        store["projects"].values(),
        key=lambda r: (r["updated_at"], r["project"]),
        reverse=True,
    )
    count = len(projects_sorted)
    header = [
        "# SESSION-STATE（活跃项目索引）",
        "",
        "> 机器生成视图：禁止直接手改本文件，禁止手工复制 `.bak` 备份。所有更新走 `session-state` CLI（独立本地 git 留痕）。",
        f"> 预算上限：`{store['max_live_bytes']}` B / `{store['max_live_lines']}` 行 | 当前活跃项目：`{count}` | 历史归档：`history/YYYY-MM.md`",
        "",
        "| 项目 | 状态 | 基线 | 更新时间 | 下一步 |",
        "| --- | --- | --- | --- | --- |",
    ]
    if projects_sorted:
        for rec in projects_sorted:
            ns = rec["next_step"]
            if len(ns) > 64:
                ns = ns[:61] + "..."
            header.append(
                f"| `{rec['project']}` | `{rec['status']}` | `{_md_escape_cell(rec['current_ref'])}` | `{rec['updated_at']}` | {_md_escape_cell(ns)} |"
            )
    else:
        header.append("| （暂无活跃项目） | - | - | - | - |")

    sections = ["\n".join(header)]
    for rec in projects_sorted:
        sections.append(_render_project_block(rec))

    sections.append(
        "---\n历史已取代/结项记录与迁移前原文均保存在 `~/.agents/state/history/`（只追加），需要查旧账时按项目名 grep 归档目录。"
    )
    text = "\n\n".join(sections) + "\n"
    return text.encode("utf-8")


def enforce_live_budget(rendered: bytes, store: dict[str, Any]) -> tuple[int, int]:
    byte_count = len(rendered)
    line_count = len(rendered.decode("utf-8").splitlines())
    if byte_count > store["max_live_bytes"] or line_count > store["max_live_lines"]:
        biggest = None
        if store["projects"]:
            biggest_rec = max(
                store["projects"].values(),
                key=lambda r: len(_render_project_block(r).encode("utf-8")),
            )
            biggest = f"{biggest_rec['project']} ({len(_render_project_block(biggest_rec).encode('utf-8'))} B)"
        raise SessionStateError(
            "live_budget_exceeded",
            (
                f"Rendered SESSION-STATE.md ({byte_count} B / {line_count} lines) exceeds budget "
                f"({store['max_live_bytes']} B / {store['max_live_lines']} lines). "
                f"Largest project: {biggest or 'none'}. Archive completed projects or tighten summaries."
            ),
            exit_code=2,
            details={
                "bytes": byte_count,
                "lines": line_count,
                "max_bytes": store["max_live_bytes"],
                "max_lines": store["max_live_lines"],
                "largest_project": biggest,
            },
        )
    return byte_count, line_count


def serialize_store(store: dict[str, Any]) -> bytes:
    return (json.dumps(store, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def append_history_entry(state_dir: Path, entry_kind: str, slug: str, body: str) -> Path:
    history_dir = state_dir / "history"
    ensure_private_dir(history_dir)
    month_file = history_dir / f"{now_local().strftime('%Y-%m')}.md"
    validate_safe_path(str(month_file), allow_tilde=False, check_write_target=True, label="history_file")
    existing = month_file.read_bytes() if month_file.exists() else b""
    block = (
        f"\n---\n### [{iso_now()}] `{entry_kind}` · `{slug}`\n\n"
        f"{body.rstrip()}\n"
    ).encode("utf-8")
    if not existing:
        header = f"# SESSION-STATE History Archive ({now_local().strftime('%Y-%m')})\n".encode("utf-8")
        atomic_write_private(month_file, header + block, mode=0o600)
    else:
        atomic_write_private(month_file, existing + block, mode=0o600)
    return month_file


def format_record_for_history(rec: dict[str, Any], extra: str = "") -> str:
    lines = [
        f"- title: {rec['title']}",
        f"- status: {rec['status']} | revision: r{rec['revision']} | updated_at: {rec['updated_at']} | updated_by: {rec['updated_by']}",
        f"- current_ref: {rec['current_ref']}",
        f"- summary: {rec['summary']}",
    ]
    if rec["constraints"]:
        lines.append(f"- constraints: {' ; '.join(rec['constraints'])}")
    lines.append(f"- next_step: {rec['next_step']}")
    lines.append(f"- evidence_path: {rec['evidence_path']}")
    if extra:
        lines.append(f"- note: {extra}")
    return "\n".join(lines)


def check_live_drift(live_file: Path, store: dict[str, Any]) -> tuple[bool, str | None, str | None]:
    expected = store["last_rendered_sha256"]
    if not live_file.exists():
        return False, None, expected
    actual = sha256_file(live_file)
    if expected is None:
        return True, actual, expected
    return actual != expected, actual, expected


def _capture_external_locked(state_dir: Path, live_file: Path, store: dict[str, Any]) -> dict[str, Any]:
    drifted, actual_sha, expected_sha = check_live_drift(live_file, store)
    if not drifted:
        return {"captured": False, "status": "no_drift", "actual_sha256": actual_sha, "expected_sha256": expected_sha}

    inbox_dir = state_dir / "external-inbox"
    ensure_private_dir(inbox_dir)
    ts = stamp_compact()
    snap_path = inbox_dir / f"external-{ts}.md"
    diff_path = inbox_dir / f"external-{ts}.diff"

    live_bytes = live_file.read_bytes()
    atomic_write_private(snap_path, live_bytes, mode=0o600)

    rendered_prev_path = state_dir / "SESSION-STATE.md"
    prev_text = rendered_prev_path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True) if rendered_prev_path.exists() else []
    live_text = live_bytes.decode("utf-8", errors="replace").splitlines(keepends=True)
    diff_text = "".join(
        difflib.unified_diff(prev_text, live_text, fromfile="rendered/SESSION-STATE.md", tofile="external/SESSION-STATE.md")
    )
    atomic_write_private(diff_path, diff_text.encode("utf-8"), mode=0o600)

    hist_body = "\n".join([
        f"- external_sha256: `{actual_sha}`",
        f"- expected_sha256: `{expected_sha}`",
        f"- snapshot: `{snap_path}`",
        f"- diff: `{diff_path}`",
    ])
    hist_path = append_history_entry(state_dir, "external_capture", "_external", hist_body)

    run_git(state_dir, ["add", str(snap_path.relative_to(state_dir)), str(diff_path.relative_to(state_dir)), str(hist_path.relative_to(state_dir))])
    run_git(state_dir, ["commit", "-m", f"capture: preserve external SESSION-STATE edit {ts}"])

    return {
        "captured": True,
        "status": "captured",
        "actual_sha256": actual_sha,
        "expected_sha256": expected_sha,
        "snapshot_path": str(snap_path),
        "diff_path": str(diff_path),
        "history_path": str(hist_path),
    }


def _load_and_verify_repo(state_dir: Path) -> dict[str, Any]:
    if not state_dir.exists():
        raise SessionStateError(
            "state_repo_not_initialized",
            "State directory does not exist; run 'session-state init' first.",
        )
    _assert_git_root_self(state_dir)
    assert_no_git_remotes(state_dir)
    projects_path = state_dir / "projects.json"
    if not projects_path.exists():
        raise SessionStateError(
            "missing_projects_json",
            "projects.json is missing; run 'session-state init' or inspect repository.",
        )
    return validate_store(load_json_strict(projects_path))


def _ensure_not_drifted_or_capture(state_dir: Path, live_file: Path, store: dict[str, Any], accept_external: bool) -> dict[str, Any] | None:
    drifted, actual_sha, expected_sha = check_live_drift(live_file, store)
    if not drifted:
        return None
    if not accept_external:
        raise SessionStateError(
            "external_drift_detected",
            "Live SESSION-STATE.md was modified outside session-state CLI; run 'session-state capture-external' first or pass --accept-external to archive the external edit before overwriting.",
            exit_code=3,
            details={"actual_sha256": actual_sha, "expected_sha256": expected_sha},
        )
    return _capture_external_locked(state_dir, live_file, store)


def _commit_and_publish(
    state_dir: Path,
    live_file: Path,
    store: dict[str, Any],
    commit_message: str,
    *,
    publish: bool = True,
    extra_paths: list[Path] | None = None,
) -> dict[str, Any]:
    rendered = render_live_markdown(store)
    byte_count, line_count = enforce_live_budget(rendered, store)
    rendered_sha = sha256_bytes(rendered)
    next_store = dict(store)
    if publish:
        next_store["last_rendered_sha256"] = rendered_sha

    atomic_write_private(state_dir / "projects.json", serialize_store(next_store), mode=0o600)
    atomic_write_private(state_dir / "SESSION-STATE.md", rendered, mode=0o600)

    to_add = ["projects.json", "SESSION-STATE.md"]
    if extra_paths:
        for p in extra_paths:
            to_add.append(str(p.relative_to(state_dir)))
    run_git(state_dir, ["add", "--", *to_add])
    status_out = run_git(state_dir, ["status", "--porcelain"]).stdout.strip()
    commit_sha = None
    if status_out:
        run_git(state_dir, ["commit", "-m", commit_message])
        commit_sha = run_git(state_dir, ["rev-parse", "HEAD"]).stdout.strip()

    if publish:
        atomic_write_private(live_file, rendered, mode=0o600)

    return {
        "rendered_sha256": rendered_sha,
        "live_bytes": byte_count,
        "live_lines": line_count,
        "commit": commit_sha,
        "published": publish,
    }


# ---------- Subcommands ----------


def cmd_init(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=True, label="state_dir")
    live_file = validate_safe_path(args.live_file, check_write_target=True, label="live_file")

    if args.max_live_bytes < 1024 or args.max_live_bytes > 65536:
        raise SessionStateError("invalid_budget", "max_live_bytes must be between 1024 and 65536.")
    if args.max_live_lines < 20 or args.max_live_lines > 1000:
        raise SessionStateError("invalid_budget", "max_live_lines must be between 20 and 1000.")

    _check_enclosing_git_repo_for_init(state_dir, allow_nested_init=args.allow_nested_init)

    if os.path.lexists(state_dir / ".git") and (state_dir / "projects.json").exists():
        store = _load_and_verify_repo(state_dir)
        return {
            "ok": True,
            "status": "already_initialized",
            "state_dir": str(state_dir),
            "live_file": str(live_file),
            "project_count": len(store["projects"]),
        }

    store = {
        "schema_version": SCHEMA_VERSION,
        "max_live_bytes": args.max_live_bytes,
        "max_live_lines": args.max_live_lines,
        "max_project_summary_bytes": DEFAULT_MAX_PROJECT_SUMMARY_BYTES,
        "last_rendered_sha256": None,
        "projects": {},
    }
    rendered = render_live_markdown(store)
    byte_count, line_count = enforce_live_budget(rendered, store)

    if args.dry_run:
        return {
            "ok": True,
            "status": "dry_run",
            "action": "init",
            "state_dir": str(state_dir),
            "live_file": str(live_file),
            "live_bytes": byte_count,
            "live_lines": line_count,
        }

    ensure_private_dir(state_dir)
    ensure_private_dir(state_dir / "history")
    ensure_private_dir(state_dir / "external-inbox")

    with state_lock(state_dir):
        if not os.path.lexists(state_dir / ".git"):
            run_git(state_dir, ["init", "-b", "main"])
        _assert_git_root_self(state_dir)
        run_git(state_dir, ["config", "user.name", "session-state-cli"])
        run_git(state_dir, ["config", "user.email", "session-state-cli@local"])
        assert_no_git_remotes(state_dir)

        gitignore_path = state_dir / ".gitignore"
        atomic_write_private(gitignore_path, b".lock\n.DS_Store\n", mode=0o600)
        atomic_write_private(state_dir / "projects.json", serialize_store(store), mode=0o600)
        atomic_write_private(state_dir / "SESSION-STATE.md", rendered, mode=0o600)
        run_git(state_dir, ["add", "--", ".gitignore", "projects.json", "SESSION-STATE.md"])
        run_git(state_dir, ["commit", "-m", "chore: initialize session-state repository"])
        commit_sha = run_git(state_dir, ["rev-parse", "HEAD"]).stdout.strip()

    return {
        "ok": True,
        "status": "initialized",
        "state_dir": str(state_dir),
        "live_file": str(live_file),
        "commit": commit_sha,
        "live_bytes": byte_count,
        "live_lines": line_count,
        "note": "Live file was not modified on init; use 'update' or 'migrate-legacy --publish' to publish.",
    }


def cmd_doctor(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=False, label="state_dir")
    live_file = validate_safe_path(args.live_file, check_write_target=False, label="live_file")

    issues: list[dict[str, str]] = []
    checks: dict[str, Any] = {}

    if not state_dir.exists():
        raise SessionStateError(
            "state_repo_not_initialized",
            "State directory does not exist; run 'session-state init' first.",
        )

    state_mode = stat.S_IMODE(os.lstat(state_dir).st_mode)
    checks["state_dir_mode"] = oct(state_mode)
    if state_mode != 0o700:
        issues.append({"code": "state_dir_permissions", "next_step": f"chmod 700 {state_dir}"})

    _assert_git_root_self(state_dir)
    assert_no_git_remotes(state_dir)
    checks["git_remotes"] = 0

    porcelain = run_git(state_dir, ["status", "--porcelain"]).stdout.strip()
    checks["git_clean"] = not bool(porcelain)
    if porcelain:
        issues.append({"code": "git_dirty", "next_step": f"Inspect local changes in {state_dir} with git status"})

    store = validate_store(load_json_strict(state_dir / "projects.json"))
    for fname in ("projects.json", "SESSION-STATE.md"):
        p = state_dir / fname
        if not p.exists():
            issues.append({"code": f"missing_{fname}", "next_step": "Run 'session-state init' or restore from git"})
        else:
            fm = stat.S_IMODE(os.lstat(p).st_mode)
            checks[f"{fname}_mode"] = oct(fm)
            if fm != 0o600:
                issues.append({"code": f"bad_mode_{fname}", "next_step": f"chmod 600 {p}"})

    rendered = render_live_markdown(store)
    byte_count = len(rendered)
    line_count = len(rendered.decode("utf-8").splitlines())
    checks["live_bytes"] = byte_count
    checks["live_lines"] = line_count
    checks["max_live_bytes"] = store["max_live_bytes"]
    checks["max_live_lines"] = store["max_live_lines"]
    checks["project_count"] = len(store["projects"])
    if byte_count > store["max_live_bytes"] or line_count > store["max_live_lines"]:
        issues.append({"code": "live_budget_exceeded", "next_step": "Archive completed projects or tighten summaries"})

    if live_file.exists():
        lm = stat.S_IMODE(os.lstat(live_file).st_mode)
        checks["live_file_mode"] = oct(lm)
        if lm != 0o600:
            issues.append({"code": "bad_mode_live_file", "next_step": f"chmod 600 {live_file}"})
    drifted, actual_sha, expected_sha = check_live_drift(live_file, store)
    checks["external_drift"] = drifted
    checks["live_exists"] = live_file.exists()
    checks["live_sha256"] = actual_sha
    checks["expected_sha256"] = expected_sha
    if drifted:
        issues.append({
            "code": "external_drift_detected",
            "next_step": "Run 'session-state capture-external' to preserve external edits in git history",
        })

    if issues:
        return {
            "ok": False,
            "status": "issues_found",
            "checks": checks,
            "issues": issues,
        }
    return {"ok": True, "status": "healthy", "checks": checks, "issues": []}


def cmd_show(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=False, label="state_dir")
    store = _load_and_verify_repo(state_dir)
    if args.project:
        rec = store["projects"].get(args.project)
        if rec is None:
            raise SessionStateError("project_not_found", f"Project '{args.project}' is not in the active index.")
        return {"ok": True, "project": rec, "markdown": _render_project_block(rec)}
    return {
        "ok": True,
        "project_count": len(store["projects"]),
        "projects": store["projects"],
        "markdown": render_live_markdown(store).decode("utf-8"),
    }


def cmd_update(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=True, label="state_dir")
    live_file = validate_safe_path(args.live_file, check_write_target=True, label="live_file")

    # Pre-validate arguments before touching filesystem or lock.
    constraints = args.constraint or []
    candidate_raw = {
        "project": args.project,
        "title": args.title,
        "status": args.status,
        "current_ref": args.current_ref,
        "summary": args.summary,
        "constraints": constraints,
        "next_step": args.next_step,
        "evidence_path": args.evidence_path,
        "updated_at": iso_now(),
        "updated_by": args.updated_by,
        "revision": 1,
    }

    if args.dry_run:
        store = _load_and_verify_repo(state_dir)
        drifted, actual_sha, expected_sha = check_live_drift(live_file, store)
        if drifted and not args.accept_external:
            raise SessionStateError(
                "external_drift_detected",
                "Live SESSION-STATE.md was modified outside session-state CLI; run 'session-state capture-external' first or pass --accept-external.",
                exit_code=3,
                details={"actual_sha256": actual_sha, "expected_sha256": expected_sha},
            )
        prev = store["projects"].get(args.project)
        candidate_raw["revision"] = (prev["revision"] + 1) if prev else 1
        rec = validate_project_record(args.project, candidate_raw, store["max_project_summary_bytes"])
        next_store = json.loads(json.dumps(store))
        next_store["projects"][args.project] = rec
        rendered = render_live_markdown(next_store)
        byte_count, line_count = enforce_live_budget(rendered, next_store)
        return {
            "ok": True,
            "status": "dry_run",
            "action": "update",
            "project": args.project,
            "revision": rec["revision"],
            "would_capture_external": drifted,
            "live_bytes": byte_count,
            "live_lines": line_count,
        }

    with state_lock(state_dir):
        store = _load_and_verify_repo(state_dir)
        prev = store["projects"].get(args.project)
        candidate_raw["revision"] = (prev["revision"] + 1) if prev else 1
        rec = validate_project_record(args.project, candidate_raw, store["max_project_summary_bytes"])

        # Validate budget before capturing external or appending history so failed updates leave zero side effects.
        staged_store = json.loads(json.dumps(store))
        staged_store["projects"][args.project] = rec
        enforce_live_budget(render_live_markdown(staged_store), staged_store)

        capture_info = _ensure_not_drifted_or_capture(state_dir, live_file, store, args.accept_external)
        extra_paths: list[Path] = []
        if prev is not None:
            hist_path = append_history_entry(
                state_dir,
                "superseded",
                args.project,
                format_record_for_history(prev, f"superseded by r{rec['revision']} ({rec['current_ref']})"),
            )
            extra_paths.append(hist_path)

        pub = _commit_and_publish(
            state_dir,
            live_file,
            staged_store,
            f"update({args.project}): r{rec['revision']} {rec['status']} {rec['current_ref']}",
            publish=True,
            extra_paths=extra_paths,
        )

    return {
        "ok": True,
        "status": "updated",
        "project": args.project,
        "revision": rec["revision"],
        "captured_external": bool(capture_info and capture_info.get("captured")),
        **pub,
    }


def cmd_archive(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=True, label="state_dir")
    live_file = validate_safe_path(args.live_file, check_write_target=True, label="live_file")
    reason = _validate_single_line(args.reason, "reason", 300)
    updated_by = _validate_single_line(args.updated_by, "updated_by", 80)

    if args.dry_run:
        store = _load_and_verify_repo(state_dir)
        if args.project not in store["projects"]:
            raise SessionStateError("project_not_found", f"Project '{args.project}' is not in the active index.")
        drifted, actual_sha, expected_sha = check_live_drift(live_file, store)
        if drifted and not args.accept_external:
            raise SessionStateError(
                "external_drift_detected",
                "Live SESSION-STATE.md was modified outside session-state CLI; run 'session-state capture-external' first or pass --accept-external.",
                exit_code=3,
                details={"actual_sha256": actual_sha, "expected_sha256": expected_sha},
            )
        next_store = json.loads(json.dumps(store))
        next_store["projects"].pop(args.project)
        rendered = render_live_markdown(next_store)
        byte_count, line_count = enforce_live_budget(rendered, next_store)
        return {
            "ok": True,
            "status": "dry_run",
            "action": "archive",
            "project": args.project,
            "live_bytes": byte_count,
            "live_lines": line_count,
        }

    with state_lock(state_dir):
        store = _load_and_verify_repo(state_dir)
        rec = store["projects"].get(args.project)
        if rec is None:
            raise SessionStateError("project_not_found", f"Project '{args.project}' is not in the active index.")
        capture_info = _ensure_not_drifted_or_capture(state_dir, live_file, store, args.accept_external)
        hist_path = append_history_entry(
            state_dir,
            "archived",
            args.project,
            format_record_for_history(rec, f"archived by {updated_by}: {reason}"),
        )
        next_store = json.loads(json.dumps(store))
        next_store["projects"].pop(args.project)
        pub = _commit_and_publish(
            state_dir,
            live_file,
            next_store,
            f"archive({args.project}): {reason[:60]}",
            publish=True,
            extra_paths=[hist_path],
        )

    return {
        "ok": True,
        "status": "archived",
        "project": args.project,
        "history_path": str(hist_path),
        "captured_external": bool(capture_info and capture_info.get("captured")),
        **pub,
    }


def cmd_capture_external(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=True, label="state_dir")
    live_file = validate_safe_path(args.live_file, check_write_target=True, label="live_file")

    if args.dry_run:
        store = _load_and_verify_repo(state_dir)
        drifted, actual_sha, expected_sha = check_live_drift(live_file, store)
        return {
            "ok": True,
            "status": "dry_run",
            "action": "capture-external",
            "would_capture": drifted,
            "actual_sha256": actual_sha,
            "expected_sha256": expected_sha,
        }

    with state_lock(state_dir):
        store = _load_and_verify_repo(state_dir)
        info = _capture_external_locked(state_dir, live_file, store)
        if info["captured"]:
            pub = _commit_and_publish(
                state_dir,
                live_file,
                store,
                "sync: republish canonical SESSION-STATE after external capture",
                publish=True,
            )
            info.update(pub)
    return {"ok": True, **info}


def cmd_history(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=False, label="state_dir")
    _load_and_verify_repo(state_dir)
    limit = max(1, min(args.limit, 200))
    git_args = ["log", f"-n{limit}", "--pretty=format:%H\t%aI\t%s"]
    if args.project:
        git_args.extend(["--grep", args.project])
    proc = run_git(state_dir, git_args, check=True)
    commits = []
    for line in proc.stdout.splitlines():
        parts = line.split("\t", 2)
        if len(parts) == 3:
            commits.append({"commit": parts[0], "date": parts[1], "subject": parts[2]})
    history_dir = state_dir / "history"
    archives = sorted(str(p) for p in history_dir.glob("*.md")) if history_dir.exists() else []
    return {"ok": True, "commits": commits, "archives": archives}


# ---------- Legacy migration & read-only backup audit ----------


def _parse_legacy_sections(text: str) -> list[dict[str, Any]]:
    lines = text.splitlines()
    sections: list[dict[str, Any]] = []
    cur_start = 0
    cur_heading = ""
    cur_level = 1
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,2})\s+", line)
        if m:
            if cur_heading:
                body = "\n".join(lines[cur_start:i]).strip()
                sections.append({
                    "heading": cur_heading,
                    "level": cur_level,
                    "body": body,
                    "start_line": cur_start + 1,
                    "end_line": i,
                })
            cur_start = i
            cur_level = len(m.group(1))
            cur_heading = line.lstrip("#").strip()
    if cur_heading:
        body = "\n".join(lines[cur_start:]).strip()
        sections.append({
            "heading": cur_heading,
            "level": cur_level,
            "body": body,
            "start_line": cur_start + 1,
            "end_line": len(lines),
        })
    return sections


def _extract_sort_ts(sec: dict[str, Any]) -> str:
    probe = sec["heading"] + "\n" + "\n".join(sec["body"].splitlines()[:6])
    m = LEGACY_DATE_RE.search(probe)
    if not m:
        return "0000-00-00T00:00:00+08:00"
    y, mo, d = m.group(1), m.group(2), m.group(3)
    hh = m.group(4) or "00"
    mm = m.group(5) or "00"
    ss = m.group(6) or "00"
    return f"{y}-{mo}-{d}T{hh}:{mm}:{ss}+08:00"


def _load_cluster_rules(explicit_path: str | None) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    target: Path | None = None
    strict = False
    if explicit_path is not None:
        target = Path(explicit_path).expanduser()
        strict = True
    else:
        env_path = os.environ.get("SESSION_STATE_CLUSTER_RULES")
        if env_path is not None:
            if not env_path.strip():
                raise SessionStateError(
                    "invalid_cluster_rules",
                    "SESSION_STATE_CLUSTER_RULES is set but empty.",
                )
            target = Path(env_path).expanduser()
            strict = True
        else:
            auto_path = Path.home() / ".agents" / "state-cluster-rules.json"
            if auto_path.exists():
                target = auto_path
                strict = True
    if target is None:
        return DEFAULT_LEGACY_CLUSTER_RULES
    if not target.exists() or not target.is_file():
        if strict:
            raise SessionStateError(
                "invalid_cluster_rules",
                f"Cluster rules file does not exist or is not a regular file: {target}",
            )
        return DEFAULT_LEGACY_CLUSTER_RULES
    try:
        raw = json.loads(target.read_text(encoding="utf-8"))
    except Exception as exc:
        raise SessionStateError(
            "invalid_cluster_rules",
            f"Failed to parse cluster rules JSON ({target}): {exc}",
        ) from exc
    if not isinstance(raw, list):
        raise SessionStateError("invalid_cluster_rules", "Cluster rules JSON must be a list of objects.")
    parsed: list[tuple[str, str, tuple[str, ...]]] = []
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            raise SessionStateError("invalid_cluster_rules", f"Cluster rule [{idx}] must be an object.")
        slug = item.get("slug")
        label = item.get("label")
        keywords = item.get("keywords")
        if not isinstance(slug, str) or not SLUG_RE.match(slug):
            raise SessionStateError("invalid_cluster_rules", f"Cluster rule [{idx}] has invalid slug.")
        if not isinstance(label, str) or not label.strip():
            raise SessionStateError("invalid_cluster_rules", f"Cluster rule [{idx}] has invalid label.")
        if not isinstance(keywords, list) or not keywords or not all(isinstance(kw, str) and kw.strip() for kw in keywords):
            raise SessionStateError("invalid_cluster_rules", f"Cluster rule [{idx}] must have non-empty string keywords.")
        parsed.append((slug, label.strip(), tuple(kw.strip().lower() for kw in keywords)))
    return tuple(parsed)


def _classify_legacy_section(
    sec: dict[str, Any],
    cluster_rules: tuple[tuple[str, str, tuple[str, ...]], ...] = DEFAULT_LEGACY_CLUSTER_RULES,
) -> tuple[str, str]:
    hay = (sec["heading"] + "\n" + "\n".join(sec["body"].splitlines()[:8])).lower()
    for slug, label, keywords in cluster_rules:
        if any(kw in hay for kw in keywords):
            return slug, label
    return "general-ops", "通用状态"


def _extract_safe_evidence_path(body: str, fallback: str) -> str:
    for m in LEGACY_PATH_RE.finditer(body):
        cand = m.group(1).rstrip(".,;:)`'\"】」>")
        if "SESSION-STATE.md." in os.path.basename(cand):
            continue
        try:
            p = validate_safe_path(cand, allow_tilde=False, check_write_target=False, label="evidence_path")
            if not scan_sensitive_text(str(p)):
                return str(p)
        except SessionStateError:
            continue
    return fallback


def _trim_utf8(text: str, max_bytes: int) -> str:
    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text
    return encoded[: max(0, max_bytes - 3)].decode("utf-8", errors="ignore").rstrip() + "..."


def _build_legacy_projects(
    source_text: str,
    archive_path: str,
    max_summary_bytes: int,
    cluster_rules: tuple[tuple[str, str, tuple[str, ...]], ...] = DEFAULT_LEGACY_CLUSTER_RULES,
) -> tuple[dict[str, dict[str, Any]], int, int]:
    sections = _parse_legacy_sections(source_text)
    clusters: dict[str, tuple[str, str, dict[str, Any]]] = {}
    for sec in sections:
        slug, label = _classify_legacy_section(sec, cluster_rules)
        ts = _extract_sort_ts(sec)
        cur = clusters.get(slug)
        take = False
        if cur is None or ts > cur[0]:
            take = True
        elif ts == cur[0]:
            prev_sec = cur[2]
            if sec["level"] == prev_sec["level"] == 1:
                take = sec["start_line"] < prev_sec["start_line"]
            elif sec["level"] == prev_sec["level"] == 2:
                take = sec["start_line"] > prev_sec["start_line"]
            else:
                take = sec["level"] < prev_sec["level"]
        if take:
            clusters[slug] = (ts, label, sec)

    projects: dict[str, dict[str, Any]] = {}
    redaction_hits = 0
    for slug, (ts, label, sec) in sorted(clusters.items()):
        raw_title = f"{label}"
        raw_heading, n1 = redact_sensitive_text(sec["heading"])
        redaction_hits += n1
        body_lines = [
            re.sub(r"^[-*]\s+", "", l.strip()).replace("**", "").strip()
            for l in sec["body"].splitlines()[1:]
            if l.strip()
        ]
        snippet_raw = "；".join(body_lines[:3]) if body_lines else raw_heading
        snippet, n2 = redact_sensitive_text(snippet_raw)
        redaction_hits += n2
        summary = _trim_utf8(f"{raw_heading}。{snippet}", min(max_summary_bytes, 600))
        ref_m = LEGACY_REF_RE.search(sec["heading"] + " " + " ".join(body_lines[:4]))
        current_ref = ref_m.group(1) if ref_m else "legacy-migrated"
        current_ref, n3 = redact_sensitive_text(current_ref)
        redaction_hits += n3
        ev_path = _extract_safe_evidence_path(sec["body"], archive_path)
        updated_at = ts if ts != "0000-00-00T00:00:00+08:00" else iso_now()
        try:
            dt.datetime.fromisoformat(updated_at)
        except ValueError:
            updated_at = iso_now()
        projects[slug] = validate_project_record(
            slug,
            {
                "project": slug,
                "title": raw_title[:DEFAULT_MAX_TITLE_CHARS],
                "status": "active",
                "current_ref": current_ref[:DEFAULT_MAX_REF_CHARS],
                "summary": summary,
                "constraints": [f"历史全文已归档至 legacy-pre-migration 快照（原 L{sec['start_line']}-L{sec['end_line']}）"],
                "next_step": "按需通过 session-state update 补齐现行下一步，或用 archive 结项",
                "evidence_path": ev_path,
                "updated_at": updated_at,
                "updated_by": "migrate-legacy",
                "revision": 1,
            },
            max_summary_bytes,
        )
    return projects, len(sections), redaction_hits


def cmd_migrate_legacy(args: argparse.Namespace) -> dict[str, Any]:
    state_dir = validate_safe_path(args.state_dir, check_write_target=True, label="state_dir")
    live_file = validate_safe_path(args.live_file, check_write_target=True, label="live_file")
    source_path = validate_safe_path(args.source, allow_tilde=True, check_write_target=False, label="source")
    cluster_rules = _load_cluster_rules(args.cluster_rules)

    if not source_path.exists() or not source_path.is_file():
        raise SessionStateError("source_not_found", "Legacy source file does not exist or is not a regular file.")

    source_bytes = source_path.read_bytes()
    source_sha = sha256_bytes(source_bytes)
    source_text = source_bytes.decode("utf-8", errors="replace")
    ts = stamp_compact()
    archive_name = f"legacy-pre-migration-{ts}.md"
    archive_path = state_dir / "history" / archive_name

    if args.dry_run:
        store = _load_and_verify_repo(state_dir)
        projects, section_count, redaction_hits = _build_legacy_projects(
            source_text, str(archive_path), store["max_project_summary_bytes"], cluster_rules
        )
        staged = json.loads(json.dumps(store))
        staged["projects"] = projects
        rendered = render_live_markdown(staged)
        byte_count, line_count = enforce_live_budget(rendered, staged)
        return {
            "ok": True,
            "status": "dry_run",
            "action": "migrate-legacy",
            "source_bytes": len(source_bytes),
            "source_sha256": source_sha,
            "section_count": section_count,
            "project_slugs": sorted(projects.keys()),
            "redaction_hits": redaction_hits,
            "live_bytes": byte_count,
            "live_lines": line_count,
            "would_publish": bool(args.publish),
        }

    with state_lock(state_dir):
        store = _load_and_verify_repo(state_dir)
        if args.publish:
            _ensure_not_drifted_or_capture(state_dir, live_file, store, args.accept_external)
        ensure_private_dir(state_dir / "history")
        atomic_write_private(archive_path, source_bytes, mode=0o600)
        copied_sha = sha256_file(archive_path)
        if copied_sha != source_sha:
            raise SessionStateError("archive_integrity_mismatch", "Copied legacy archive SHA256 does not match source.")

        projects, section_count, redaction_hits = _build_legacy_projects(
            source_text, str(archive_path), store["max_project_summary_bytes"], cluster_rules
        )
        staged = json.loads(json.dumps(store))
        staged["projects"] = projects
        pub = _commit_and_publish(
            state_dir,
            live_file,
            staged,
            f"migrate: archive legacy SESSION-STATE ({len(source_bytes)} B) and index {len(projects)} projects",
            publish=bool(args.publish),
            extra_paths=[archive_path],
        )

    return {
        "ok": True,
        "status": "migrated",
        "source_bytes": len(source_bytes),
        "source_sha256": source_sha,
        "archive_path": str(archive_path),
        "archive_sha256": copied_sha,
        "section_count": section_count,
        "project_count": len(projects),
        "project_slugs": sorted(projects.keys()),
        "redaction_hits": redaction_hits,
        **pub,
    }


def cmd_audit_backups(args: argparse.Namespace) -> dict[str, Any]:
    agents_dir = validate_safe_path(args.agents_dir, allow_tilde=True, check_write_target=False, label="agents_dir")
    if not agents_dir.exists() or not agents_dir.is_dir():
        raise SessionStateError("invalid_agents_dir", "agents_dir does not exist or is not a directory.")

    files: list[dict[str, Any]] = []
    by_pattern: dict[str, int] = {}
    by_date: dict[str, int] = {}
    total_bytes = 0

    for entry in sorted(agents_dir.iterdir(), key=lambda p: p.name):
        if entry.name == "SESSION-STATE.md":
            continue
        if not entry.name.startswith("SESSION-STATE.md."):
            continue
        st = os.lstat(entry)
        if not stat.S_ISREG(st.st_mode):
            continue
        size = st.st_size
        total_bytes += size
        suffix = entry.name[len("SESSION-STATE.md."):]
        prefix = suffix.split("-", 1)[0].split(".", 1)[0]
        if prefix.startswith("20") and len(prefix) >= 8:
            bucket = "timestamp-only"
        else:
            bucket = prefix
        by_pattern[bucket] = by_pattern.get(bucket, 0) + 1
        dm = re.search(r"(20\d{2})(\d{2})(\d{2})", suffix)
        dkey = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}" if dm else "unknown"
        by_date[dkey] = by_date.get(dkey, 0) + 1
        files.append({
            "path": str(entry),
            "bytes": size,
            "mtime": dt.datetime.fromtimestamp(st.st_mtime, tz=LOCAL_TZ).isoformat(timespec="seconds"),
            "bucket": bucket,
            "date": dkey,
        })

    return {
        "ok": True,
        "read_only": True,
        "agents_dir": str(agents_dir),
        "count": len(files),
        "total_bytes": total_bytes,
        "total_mb": round(total_bytes / (1024 * 1024), 2),
        "by_pattern": dict(sorted(by_pattern.items())),
        "by_date": dict(sorted(by_date.items())),
        "files": files,
    }


# ---------- CLI wiring ----------


def _add_common_repo_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--state-dir", default=_default_state_dir(), help="Local state git repository directory")
    p.add_argument("--live-file", default=_default_live_file(), help="Live rendered SESSION-STATE.md path")
    p.add_argument("--json", action="store_true", help="Emit JSON output")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="session-state",
        description="Structured, local-git-backed SESSION-STATE.md manager (zero stray .bak files).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Idempotently initialize the local-only state git repository")
    _add_common_repo_args(p_init)
    p_init.add_argument("--max-live-bytes", type=int, default=DEFAULT_MAX_LIVE_BYTES)
    p_init.add_argument("--max-live-lines", type=int, default=DEFAULT_MAX_LIVE_LINES)
    p_init.add_argument("--allow-nested-init", action="store_true", help="Allow initializing inside an outer git repo (for isolated previews/tests only)")
    p_init.add_argument("--dry-run", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_doc = sub.add_parser("doctor", help="Read-only health check for permissions, git integrity, budget, and drift")
    _add_common_repo_args(p_doc)
    p_doc.set_defaults(func=cmd_doctor)

    p_show = sub.add_parser("show", help="Read active index or a single project entry")
    p_show.add_argument("--state-dir", default=_default_state_dir())
    p_show.add_argument("--project")
    p_show.add_argument("--json", action="store_true")
    p_show.set_defaults(func=cmd_show)

    p_upd = sub.add_parser("update", help="Upsert one project record, archive previous revision, commit, and publish")
    _add_common_repo_args(p_upd)
    p_upd.add_argument("--project", required=True)
    p_upd.add_argument("--title", required=True)
    p_upd.add_argument("--status", required=True, choices=ALLOWED_STATUSES)
    p_upd.add_argument("--current-ref", required=True)
    p_upd.add_argument("--summary", required=True)
    p_upd.add_argument("--constraint", action="append", default=[])
    p_upd.add_argument("--next-step", required=True)
    p_upd.add_argument("--evidence-path", required=True)
    p_upd.add_argument("--updated-by", required=True)
    p_upd.add_argument("--accept-external", action="store_true")
    p_upd.add_argument("--dry-run", action="store_true")
    p_upd.set_defaults(func=cmd_update)

    p_arc = sub.add_parser("archive", help="Move a completed project out of the active index into monthly archive")
    _add_common_repo_args(p_arc)
    p_arc.add_argument("--project", required=True)
    p_arc.add_argument("--reason", required=True)
    p_arc.add_argument("--updated-by", required=True)
    p_arc.add_argument("--accept-external", action="store_true")
    p_arc.add_argument("--dry-run", action="store_true")
    p_arc.set_defaults(func=cmd_archive)

    p_cap = sub.add_parser("capture-external", help="Preserve out-of-band edits to live SESSION-STATE.md in external-inbox and git")
    _add_common_repo_args(p_cap)
    p_cap.add_argument("--dry-run", action="store_true")
    p_cap.set_defaults(func=cmd_capture_external)

    p_hist = sub.add_parser("history", help="List recent git commits and monthly archive files")
    p_hist.add_argument("--state-dir", default=_default_state_dir())
    p_hist.add_argument("--project")
    p_hist.add_argument("--limit", type=int, default=20)
    p_hist.add_argument("--json", action="store_true")
    p_hist.set_defaults(func=cmd_history)

    p_mig = sub.add_parser("migrate-legacy", help="Archive legacy SESSION-STATE.md verbatim and extract active project index")
    _add_common_repo_args(p_mig)
    p_mig.add_argument("--source", required=True)
    p_mig.add_argument("--cluster-rules", default=None, help="Optional JSON file defining legacy section clustering rules")
    p_mig.add_argument("--publish", action="store_true", help="Publish rendered index to --live-file (off by default)")
    p_mig.add_argument("--accept-external", action="store_true")
    p_mig.add_argument("--dry-run", action="store_true")
    p_mig.set_defaults(func=cmd_migrate_legacy)

    p_aud = sub.add_parser("audit-backups", help="Read-only inventory of legacy SESSION-STATE.md.* backup files")
    p_aud.add_argument("--agents-dir", default=_default_agents_dir())
    p_aud.add_argument("--json", action="store_true")
    p_aud.set_defaults(func=cmd_audit_backups)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    want_json = bool(getattr(args, "json", False))
    try:
        result = args.func(args)
    except SessionStateError as exc:
        payload = {"ok": False, "error": exc.code, "message": exc.message, **exc.details}
        if want_json:
            sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        else:
            sys.stderr.write(f"error[{exc.code}]: {exc.message}\n")
        return exc.exit_code

    if want_json:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    elif args.command == "show":
        sys.stdout.write(result["markdown"])
    else:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return 0 if result.get("ok", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
