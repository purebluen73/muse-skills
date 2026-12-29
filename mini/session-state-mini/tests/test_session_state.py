#!/usr/bin/env python3
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_BIN = str(REPO_ROOT / "bin" / "session-state")
INSTALL_SH = str(REPO_ROOT / "install.sh")
RUNTIME_BASE = REPO_ROOT / "test-runtime"


def _git_bin() -> str:
    return shutil.which("git") or "/usr/bin/git"


def run_cli(args: list[str], env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run([CLI_BIN, *args], capture_output=True, text=True, encoding="utf-8", env=env)


def run_git(repo: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [_git_bin(), "--no-optional-locks", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def snapshot_tree(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not root.exists():
        return out
    for p in sorted(root.rglob("*")):
        rel = str(p.relative_to(root))
        if p.is_symlink():
            out[rel] = f"symlink:{os.readlink(p)}"
        elif p.is_file():
            out[rel] = "file:" + hashlib.sha256(p.read_bytes()).hexdigest()
        elif p.is_dir():
            out[rel] = "dir"
    return out


class SessionStateTestBase(unittest.TestCase):
    def setUp(self) -> None:
        RUNTIME_BASE.mkdir(parents=True, exist_ok=True)
        self.case_dir = RUNTIME_BASE / self._testMethodName
        if self.case_dir.exists():
            shutil.rmtree(self.case_dir)
        self.case_dir.mkdir(parents=True)
        self.state_dir = self.case_dir / "state"
        self.live_dir = self.case_dir / "live"
        self.live_dir.mkdir()
        self.live_file = self.live_dir / "SESSION-STATE.md"
        self.evidence_dir = self.case_dir / "evidence"
        self.evidence_dir.mkdir()

    def tearDown(self) -> None:
        if self.case_dir.exists():
            shutil.rmtree(self.case_dir)
        if RUNTIME_BASE.exists() and not any(RUNTIME_BASE.iterdir()):
            RUNTIME_BASE.rmdir()

    def init_repo(self, max_bytes: int = 20480, max_lines: int = 260) -> None:
        proc = run_cli([
            "init",
            "--state-dir", str(self.state_dir),
            "--live-file", str(self.live_file),
            "--max-live-bytes", str(max_bytes),
            "--max-live-lines", str(max_lines),
            "--allow-nested-init",
            "--json",
        ])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def update_project(self, slug: str = "demo", **overrides: object) -> subprocess.CompletedProcess[str]:
        opts = {
            "title": "Demo Project",
            "status": "active",
            "current-ref": "feat/demo@abc1234",
            "summary": "Initial clean status summary.",
            "next-step": "Run independent verification.",
            "evidence-path": str(self.evidence_dir),
            "updated-by": "chief/test",
        }
        opts.update(overrides)
        cmd = [
            "update",
            "--state-dir", str(self.state_dir),
            "--live-file", str(self.live_file),
            "--project", slug,
        ]
        for k, v in opts.items():
            if k == "constraint":
                for c in v:  # type: ignore[union-attr]
                    cmd.extend(["--constraint", str(c)])
            elif v is True:
                cmd.append(f"--{k}")
            elif v is not False and v is not None:
                cmd.extend([f"--{k}", str(v)])
        cmd.append("--json")
        return run_cli(cmd)


class TestSessionStateBoundaries(SessionStateTestBase):
    def test_01_path_and_symlink_guards(self) -> None:
        self.init_repo()
        # Forbidden temp roots (including case variants on macOS)
        for bad in ("/tmp/ss-test", "/private/tmp/ss-test", "/Private/Tmp/ss-test", "/TMP/ss-test"):
            p = run_cli([
                "init",
                "--state-dir", bad,
                "--live-file", str(self.live_file),
                "--json",
            ])
            self.assertNotEqual(p.returncode, 0, bad)
            self.assertEqual(json.loads(p.stdout)["error"], "forbidden_temp_path")

        # Symlink pointing to /tmp via evidence_path
        tmp_link = self.case_dir / "link-to-tmp"
        os.symlink("/tmp", tmp_link)
        p = self.update_project(**{"evidence-path": str(tmp_link / "foo")})
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "forbidden_temp_path")

        # Parent directory symlink on live_file
        outside = self.case_dir / "outside"
        outside.mkdir()
        parent_link = self.case_dir / "parent-link"
        os.symlink(outside, parent_link)
        p = run_cli([
            "update",
            "--state-dir", str(self.state_dir),
            "--live-file", str(parent_link / "SESSION-STATE.md"),
            "--project", "demo",
            "--title", "Demo",
            "--status", "active",
            "--current-ref", "r1",
            "--summary", "safe",
            "--next-step", "none",
            "--evidence-path", str(self.evidence_dir),
            "--updated-by", "tester",
            "--json",
        ])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "symlink_path_forbidden")
        self.assertEqual(list(outside.iterdir()), [])

        # Leaf symlink on live_file
        real_target = outside / "target.md"
        real_target.write_text("do-not-touch", encoding="utf-8")
        leaf_link = self.live_dir / "leaf-link.md"
        os.symlink(real_target, leaf_link)
        p = run_cli([
            "update",
            "--state-dir", str(self.state_dir),
            "--live-file", str(leaf_link),
            "--project", "demo",
            "--title", "Demo",
            "--status", "active",
            "--current-ref", "r1",
            "--summary", "safe",
            "--next-step", "none",
            "--evidence-path", str(self.evidence_dir),
            "--updated-by", "tester",
            "--json",
        ])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "symlink_path_forbidden")
        self.assertEqual(real_target.read_text(encoding="utf-8"), "do-not-touch")

        # Nested init refused without explicit --allow-nested-init
        nested = self.case_dir / "nested-no-flag"
        p = run_cli(["init", "--state-dir", str(nested), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "nested_inside_git_repo")
        self.assertFalse(nested.exists())

    def test_02_concurrent_flock_updates(self) -> None:
        self.init_repo()
        tasks = [
            ("proj-a", "rev-a1"),
            ("proj-b", "rev-b1"),
            ("proj-c", "rev-c1"),
            ("proj-d", "rev-d1"),
            ("proj-a", "rev-a2"),
            ("proj-b", "rev-b2"),
            ("proj-e", "rev-e1"),
            ("proj-a", "rev-a3"),
        ]

        def worker(item: tuple[str, str]) -> subprocess.CompletedProcess[str]:
            slug, ref = item
            return self.update_project(slug, **{"current-ref": ref, "summary": f"Update {ref}"})

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            results = list(ex.map(worker, tasks))

        for proc in results:
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(json.loads(proc.stdout)["ok"])

        show_proc = run_cli(["show", "--state-dir", str(self.state_dir), "--json"])
        self.assertEqual(show_proc.returncode, 0)
        projects = json.loads(show_proc.stdout)["projects"]
        self.assertEqual(set(projects.keys()), {"proj-a", "proj-b", "proj-c", "proj-d", "proj-e"})
        self.assertEqual(projects["proj-a"]["revision"], 3)
        self.assertEqual(projects["proj-b"]["revision"], 2)
        self.assertEqual(projects["proj-c"]["revision"], 1)

        doc = json.loads(run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"]).stdout)
        self.assertTrue(doc["ok"], doc)
        self.assertTrue(doc["checks"]["git_clean"])

    def test_03_external_drift_protection_and_capture(self) -> None:
        self.init_repo()
        self.assertEqual(self.update_project("alpha").returncode, 0)
        manual_note = "\nMANUAL_EXTERNAL_EDIT_MUST_NOT_BE_LOST\n"
        self.live_file.write_text(self.live_file.read_text(encoding="utf-8") + manual_note, encoding="utf-8")

        blocked = self.update_project("alpha", **{"current-ref": "r2"})
        self.assertEqual(blocked.returncode, 3, blocked.stdout + blocked.stderr)
        self.assertEqual(json.loads(blocked.stdout)["error"], "external_drift_detected")
        self.assertIn("MANUAL_EXTERNAL_EDIT_MUST_NOT_BE_LOST", self.live_file.read_text(encoding="utf-8"))

        doc_drift = run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(doc_drift.returncode, 0)
        self.assertIn("external_drift_detected", [i["code"] for i in json.loads(doc_drift.stdout)["issues"]])

        cap = run_cli(["capture-external", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertEqual(cap.returncode, 0, cap.stdout + cap.stderr)
        cap_json = json.loads(cap.stdout)
        self.assertTrue(cap_json["captured"])
        self.assertIn("MANUAL_EXTERNAL_EDIT_MUST_NOT_BE_LOST", Path(cap_json["snapshot_path"]).read_text(encoding="utf-8"))
        self.assertIn("MANUAL_EXTERNAL_EDIT_MUST_NOT_BE_LOST", Path(cap_json["diff_path"]).read_text(encoding="utf-8"))

        # Subsequent normal update succeeds cleanly and git keeps the captured edit.
        ok = self.update_project("alpha", **{"current-ref": "r2"})
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

        # Test --accept-external path as well
        self.live_file.write_text(self.live_file.read_text(encoding="utf-8") + "\nSECOND_EXTERNAL_EDIT\n", encoding="utf-8")
        acc = self.update_project("alpha", **{"current-ref": "r3", "accept-external": True})
        self.assertEqual(acc.returncode, 0, acc.stdout + acc.stderr)
        acc_json = json.loads(acc.stdout)
        self.assertTrue(acc_json["captured_external"])
        inbox_all = "\n".join(p.read_text(encoding="utf-8") for p in (self.state_dir / "external-inbox").glob("*.md"))
        self.assertIn("SECOND_EXTERNAL_EDIT", inbox_all)

    def test_04_multibyte_utf8_exact_budget(self) -> None:
        self.init_repo(max_bytes=1200, max_lines=200)
        # Probe baseline rendered byte size with 1 ASCII summary char, then tune exact UTF-8 byte boundary using 3-byte Chinese chars.
        base_proc = self.update_project("mb", title="多字节边界", summary="基线")
        self.assertEqual(base_proc.returncode, 0, base_proc.stdout + base_proc.stderr)
        base_bytes = json.loads(base_proc.stdout)["live_bytes"]
        remaining = 1200 - base_bytes
        self.assertGreater(remaining, 10)
        # Each '中' is 3 bytes in UTF-8; fill exact remaining bytes with '中' and 'a'.
        pad = ("中" * (remaining // 3)) + ("a" * (remaining % 3))
        exact_summary = "基线" + pad
        head_before = run_git(self.state_dir, ["rev-parse", "HEAD"]).stdout.strip()
        live_before = self.live_file.read_bytes()

        exact = self.update_project("mb", title="多字节边界", summary=exact_summary)
        self.assertEqual(exact.returncode, 0, exact.stdout + exact.stderr)
        self.assertEqual(json.loads(exact.stdout)["live_bytes"], 1200)

        head_exact = run_git(self.state_dir, ["rev-parse", "HEAD"]).stdout.strip()
        live_exact = self.live_file.read_bytes()
        self.assertNotEqual(head_exact, head_before)
        self.assertNotEqual(live_exact, live_before)

        over = self.update_project("mb", title="多字节边界", summary=exact_summary + "x")
        self.assertEqual(over.returncode, 2, over.stdout + over.stderr)
        self.assertEqual(json.loads(over.stdout)["error"], "live_budget_exceeded")
        self.assertEqual(run_git(self.state_dir, ["rev-parse", "HEAD"]).stdout.strip(), head_exact)
        self.assertEqual(self.live_file.read_bytes(), live_exact)
        self.assertEqual(run_git(self.state_dir, ["status", "--porcelain"]).stdout.strip(), "")

    def test_05_sensitive_content_blocked_zero_echo(self) -> None:
        self.init_repo()
        # Synthetic fixtures only
        secrets = [
            "-----BEGIN " + "RSA PRIVATE KEY-----\nMIIEfake\n-----END " + "RSA PRIVATE KEY-----",
            "sk-" + "SyntheticKeyValue123456",
            "foo_" + "sk-" + "SyntheticUnderscore123456",
            "ghp" + "_SyntheticTokenValue1234567890",
            "AIza" + "SyntheticGoogleKey1234567890",
            "AKIA" + "FAKEKEY123456789",
        ]
        fields = ["title", "summary", "next-step", "constraint", "evidence-path"]
        for sec in secrets:
            for field in fields:
                if field == "title" and "\n" in sec:
                    continue
                if field == "next-step" and "\n" in sec:
                    continue
                if field == "constraint" and "\n" in sec:
                    continue
                if field == "evidence-path" and "\n" in sec:
                    continue
                kwargs: dict[str, object]
                if field == "constraint":
                    kwargs = {"constraint": [f"keep {sec}"]}
                elif field == "evidence-path":
                    kwargs = {"evidence-path": f"{self.evidence_dir}/{sec}"}
                else:
                    kwargs = {field: f"val {sec}"}
                p = self.update_project("sec-test", **kwargs)
                self.assertNotEqual(p.returncode, 0, f"should block {field}")
                combined = p.stdout + p.stderr
                self.assertNotIn(sec, combined, f"secret echoed for {field}")
                self.assertNotIn("Synthetic", combined)
                self.assertNotIn("AKIAFAKEKEY", combined)
                self.assertNotIn("MIIEfake", combined)
                self.assertTrue(json.loads(p.stdout)["error"].startswith("sensitive_content_detected:"))

    def test_06_permissions_and_zero_remote(self) -> None:
        self.init_repo()
        self.assertEqual(self.update_project("perm").returncode, 0)
        self.assertEqual(stat.S_IMODE(os.lstat(self.state_dir).st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(os.lstat(self.state_dir / "projects.json").st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.lstat(self.state_dir / "SESSION-STATE.md").st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.lstat(self.live_file).st_mode), 0o600)

        self.assertEqual(run_git(self.state_dir, ["remote", "add", "origin", "https://example.invalid/repo.git"]).returncode, 0)
        doc = run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(doc.returncode, 0)
        self.assertEqual(json.loads(doc.stdout)["error"], "git_remote_forbidden")

        upd = self.update_project("perm", **{"current-ref": "r2"})
        self.assertNotEqual(upd.returncode, 0)
        self.assertEqual(json.loads(upd.stdout)["error"], "git_remote_forbidden")

    def test_07_strict_json_guards(self) -> None:
        self.init_repo()
        pj = self.state_dir / "projects.json"
        orig = pj.read_bytes()

        # Duplicate key
        pj.write_text('{"schema_version": 1, "schema_version": 1, "projects": {}}', encoding="utf-8")
        p = run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "duplicate_json_key")

        # Invalid UTF-8
        pj.write_bytes(b'{"bad": "\xff\xfe"}')
        p = run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "invalid_utf8")

        # Unknown field
        bad_obj = json.loads(orig.decode("utf-8"))
        bad_obj["rogue_field"] = "nope"
        pj.write_text(json.dumps(bad_obj), encoding="utf-8")
        p = run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "schema_violation")

        pj.write_bytes(orig)

    def test_08_dry_run_zero_side_effects(self) -> None:
        # dry-run init
        before = snapshot_tree(self.case_dir)
        p = run_cli(["init", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--allow-nested-init", "--dry-run", "--json"])
        self.assertEqual(p.returncode, 0)
        self.assertEqual(snapshot_tree(self.case_dir), before)

        # Initialize and seed one project
        self.init_repo()
        self.assertEqual(self.update_project("dr").returncode, 0)

        # dry-run update
        before = snapshot_tree(self.case_dir)
        head = run_git(self.state_dir, ["rev-parse", "HEAD"]).stdout.strip()
        p = self.update_project("dr", **{"current-ref": "r2", "dry-run": True})
        self.assertEqual(p.returncode, 0)
        self.assertEqual(snapshot_tree(self.case_dir), before)
        self.assertEqual(run_git(self.state_dir, ["rev-parse", "HEAD"]).stdout.strip(), head)

        # dry-run archive
        p = run_cli(["archive", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--project", "dr", "--reason", "done", "--updated-by", "t", "--dry-run", "--json"])
        self.assertEqual(p.returncode, 0)
        self.assertEqual(snapshot_tree(self.case_dir), before)

        # dry-run capture-external
        self.live_file.write_text(self.live_file.read_text(encoding="utf-8") + "\nDRIFT\n", encoding="utf-8")
        before = snapshot_tree(self.case_dir)
        p = run_cli(["capture-external", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--dry-run", "--json"])
        self.assertEqual(p.returncode, 0)
        self.assertTrue(json.loads(p.stdout)["would_capture"])
        self.assertEqual(snapshot_tree(self.case_dir), before)

        # dry-run migrate-legacy
        legacy = self.case_dir / "legacy.md"
        legacy.write_text("# Project-Alpha test\n- 2026-12-29 summary\n", encoding="utf-8")
        before = snapshot_tree(self.case_dir)
        p = run_cli(["migrate-legacy", "--source", str(legacy), "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--dry-run", "--json"])
        self.assertEqual(p.returncode, 0)
        self.assertEqual(snapshot_tree(self.case_dir), before)

    def test_09_install_idempotent_and_conflict_backup(self) -> None:
        target_bin = self.case_dir / "bin"
        # Clean install 3 times -> 0 backups
        for _ in range(3):
            p = subprocess.run(["/bin/sh", INSTALL_SH, "--target-bin", str(target_bin)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        entries = sorted(e.name for e in target_bin.iterdir())
        self.assertEqual(entries, ["session-state"])
        self.assertTrue((target_bin / "session-state").is_symlink())

        # Conflict file install 3 times -> exactly 1 backup created once
        target_bin2 = self.case_dir / "bin2"
        target_bin2.mkdir()
        (target_bin2 / "session-state").write_text("#!/bin/sh\necho old\n", encoding="utf-8")
        for _ in range(3):
            p = subprocess.run(["/bin/sh", INSTALL_SH, "--target-bin", str(target_bin2)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        baks = list(target_bin2.glob("session-state.bak.*"))
        self.assertEqual(len(baks), 1, [e.name for e in target_bin2.iterdir()])
        self.assertTrue((target_bin2 / "session-state").is_symlink())

    def test_10_archive_and_migrate_redaction(self) -> None:
        self.init_repo()
        self.assertEqual(self.update_project("fin").returncode, 0)
        arc = run_cli([
            "archive",
            "--state-dir", str(self.state_dir),
            "--live-file", str(self.live_file),
            "--project", "fin",
            "--reason", "merged",
            "--updated-by", "chief",
            "--json",
        ])
        self.assertEqual(arc.returncode, 0, arc.stdout + arc.stderr)
        show = json.loads(run_cli(["show", "--state-dir", str(self.state_dir), "--json"]).stdout)
        self.assertEqual(show["project_count"], 0)
        hist_text = Path(json.loads(arc.stdout)["history_path"]).read_text(encoding="utf-8")
        self.assertIn("archived", hist_text)

        legacy = self.case_dir / "legacy.md"
        legacy.write_text(
            "# Project-Alpha old\n- 2026-12-20 key foo_" + "sk-" + "LegacyFakeKey987654321\n"
            "# project-beta phase 3\n- 2026-12-29 deployed `abc1234`\n",
            encoding="utf-8",
        )
        rules_10 = self.case_dir / "rules-10.json"
        rules_10.write_text(
            json.dumps([
                {"slug": "project-alpha", "label": "Project-Alpha", "keywords": ["project-alpha"]},
                {"slug": "project-beta", "label": "project-beta", "keywords": ["project-beta"]},
            ]),
            encoding="utf-8",
        )
        mig = run_cli([
            "migrate-legacy",
            "--source", str(legacy),
            "--cluster-rules", str(rules_10),
            "--state-dir", str(self.state_dir),
            "--live-file", str(self.live_file),
            "--json",
        ])
        self.assertEqual(mig.returncode, 0, mig.stdout + mig.stderr)
        mj = json.loads(mig.stdout)
        self.assertEqual(mj["archive_sha256"], hashlib.sha256(legacy.read_bytes()).hexdigest())
        self.assertGreaterEqual(mj["redaction_hits"], 1)
        self.assertNotIn("LegacyFakeKey", (self.state_dir / "SESSION-STATE.md").read_text(encoding="utf-8"))

    def _make_outer_repo(self, name: str) -> Path:
        outer = self.case_dir / name
        outer.mkdir(parents=True)
        self.assertEqual(run_git(outer, ["init", "-b", "main"]).returncode, 0)
        self.assertEqual(run_git(outer, ["config", "user.name", "tester"]).returncode, 0)
        self.assertEqual(run_git(outer, ["config", "user.email", "tester@local"]).returncode, 0)
        (outer / "anchor").write_text("anchor\n", encoding="utf-8")
        self.assertEqual(run_git(outer, ["add", "anchor"]).returncode, 0)
        self.assertEqual(run_git(outer, ["commit", "-m", "anchor"]).returncode, 0)
        return outer

    def test_11_git_dir_isolation_variants(self) -> None:
        # 1. R1 repro: shadow/.git symlink pointing to outer/.git
        outer = self._make_outer_repo("outer-symlink")
        outer_log_before = run_git(outer, ["log", "--oneline"]).stdout
        shadow = self.case_dir / "shadow-symlink"
        shadow.mkdir()
        (shadow / ".git").symlink_to(outer / ".git", target_is_directory=True)
        for cmd in (
            ["init", "--state-dir", str(shadow), "--live-file", str(self.live_file), "--json"],
            ["init", "--state-dir", str(shadow), "--live-file", str(self.live_file), "--dry-run", "--json"],
            ["doctor", "--state-dir", str(shadow), "--live-file", str(self.live_file), "--json"],
            [
                "update", "--state-dir", str(shadow), "--live-file", str(self.live_file),
                "--project", "x", "--title", "X", "--status", "active", "--current-ref", "r1",
                "--summary", "s", "--next-step", "n", "--evidence-path", str(self.evidence_dir),
                "--updated-by", "t", "--json",
            ],
        ):
            p = run_cli(cmd)
            self.assertNotEqual(p.returncode, 0, cmd)
            self.assertEqual(json.loads(p.stdout)["error"], "foreign_git_dir_forbidden", cmd)
        self.assertEqual(run_git(outer, ["status", "--short"]).stdout, "")
        self.assertEqual(run_git(outer, ["log", "--oneline"]).stdout, outer_log_before)

        # 2. Variant A: shadow/.git gitfile ("gitdir: <outer>/.git")
        outer_gf = self._make_outer_repo("outer-gitfile")
        outer_gf_log = run_git(outer_gf, ["log", "--oneline"]).stdout
        shadow_gf = self.case_dir / "shadow-gitfile"
        shadow_gf.mkdir()
        (shadow_gf / ".git").write_text(f"gitdir: {outer_gf / '.git'}\n", encoding="utf-8")
        for cmd in (
            ["init", "--state-dir", str(shadow_gf), "--live-file", str(self.live_file), "--json"],
            ["init", "--state-dir", str(shadow_gf), "--live-file", str(self.live_file), "--dry-run", "--json"],
            ["doctor", "--state-dir", str(shadow_gf), "--live-file", str(self.live_file), "--json"],
        ):
            p = run_cli(cmd)
            self.assertNotEqual(p.returncode, 0, cmd)
            self.assertEqual(json.loads(p.stdout)["error"], "foreign_git_dir_forbidden", cmd)
        self.assertEqual(run_git(outer_gf, ["status", "--short"]).stdout, "")
        self.assertEqual(run_git(outer_gf, ["log", "--oneline"]).stdout, outer_gf_log)

        # 3. Variant B: dangling .git symlink
        shadow_dangling = self.case_dir / "shadow-dangling"
        shadow_dangling.mkdir()
        (shadow_dangling / ".git").symlink_to(self.case_dir / "nonexistent-git-dir", target_is_directory=True)
        for dry in ([], ["--dry-run"]):
            p = run_cli(["init", "--state-dir", str(shadow_dangling), "--live-file", str(self.live_file), *dry, "--json"])
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(json.loads(p.stdout)["error"], "foreign_git_dir_forbidden")
        self.assertTrue((shadow_dangling / ".git").is_symlink())

        # 4. Variant C: core.worktree redirect inside a real .git directory
        self.init_repo()
        outer_wt = self._make_outer_repo("outer-worktree")
        self.assertEqual(run_git(self.state_dir, ["config", "--local", "core.worktree", str(outer_wt)]).returncode, 0)
        for cmd in (
            ["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"],
            [
                "update", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file),
                "--project", "wt", "--title", "WT", "--status", "active", "--current-ref", "r1",
                "--summary", "s", "--next-step", "n", "--evidence-path", str(self.evidence_dir),
                "--updated-by", "t", "--json",
            ],
        ):
            p = run_cli(cmd)
            self.assertNotEqual(p.returncode, 0, cmd)
            self.assertEqual(json.loads(p.stdout)["error"], "foreign_git_dir_forbidden", cmd)
        self.assertEqual(run_git(outer_wt, ["status", "--short"]).stdout, "")

        # 5. Variant D: foreign existing git repo with commits and no projects.json
        foreign = self._make_outer_repo("foreign-repo")
        foreign_log = run_git(foreign, ["log", "--oneline"]).stdout
        for dry in ([], ["--dry-run"]):
            p = run_cli(["init", "--state-dir", str(foreign), "--live-file", str(self.live_file), *dry, "--json"])
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(json.loads(p.stdout)["error"], "foreign_git_repo_detected")
        self.assertEqual(run_git(foreign, ["status", "--short"]).stdout, "")
        self.assertEqual(run_git(foreign, ["log", "--oneline"]).stdout, foreign_log)

        # 6. Variant E: .git/commondir and .git/config symlink
        self.assertEqual(run_git(self.state_dir, ["config", "--local", "--unset", "core.worktree"]).returncode, 0)
        (self.state_dir / ".git" / "commondir").write_text(f"{outer_wt / '.git'}\n", encoding="utf-8")
        p = run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "foreign_git_dir_forbidden")
        (self.state_dir / ".git" / "commondir").unlink()

        cfg_orig = self.state_dir / ".git" / "config"
        cfg_ext = self.case_dir / "external-git-config"
        cfg_ext.write_bytes(cfg_orig.read_bytes())
        cfg_orig.unlink()
        cfg_orig.symlink_to(cfg_ext)
        p = run_cli(["doctor", "--state-dir", str(self.state_dir), "--live-file", str(self.live_file), "--json"])
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["error"], "foreign_git_dir_forbidden")

    def test_12_portability_and_cluster_rules(self) -> None:
        fake_home = self.case_dir / "fake-home"
        fake_home.mkdir()
        env = os.environ.copy()
        env["HOME"] = str(fake_home)
        env.pop("SESSION_STATE_CLUSTER_RULES", None)
        env.pop("SESSION_STATE_GIT_BIN", None)

        # 1. Default paths follow HOME without hardcoded user paths
        p_init = run_cli(["init", "--allow-nested-init", "--json"], env=env)
        self.assertEqual(p_init.returncode, 0, p_init.stdout + p_init.stderr)
        init_obj = json.loads(p_init.stdout)
        self.assertEqual(init_obj["state_dir"], str(fake_home / ".agents" / "state"))
        self.assertEqual(init_obj["live_file"], str(fake_home / ".agents" / "SESSION-STATE.md"))
        self.assertTrue((fake_home / ".agents" / "state" / "projects.json").is_file())
        self.assertTrue((fake_home / ".agents" / "state" / "SESSION-STATE.md").is_file())
        self.assertFalse((fake_home / ".agents" / "SESSION-STATE.md").exists())

        p_upd = run_cli([
            "update",
            "--project", "portable-check",
            "--title", "Portable Check",
            "--status", "active",
            "--current-ref", "v1",
            "--summary", "home override works",
            "--next-step", "none",
            "--evidence-path", str(self.evidence_dir),
            "--updated-by", "tester",
            "--json",
        ], env=env)
        self.assertEqual(p_upd.returncode, 0, p_upd.stdout + p_upd.stderr)
        self.assertTrue((fake_home / ".agents" / "SESSION-STATE.md").is_file())

        p_aud = run_cli(["audit-backups", "--json"], env=env)
        self.assertEqual(p_aud.returncode, 0, p_aud.stdout + p_aud.stderr)
        self.assertEqual(json.loads(p_aud.stdout)["agents_dir"], str(fake_home / ".agents"))

        # 2. install.sh honors HOME when --target-bin is omitted
        p_inst = subprocess.run(["/bin/sh", INSTALL_SH], capture_output=True, text=True, env=env)
        self.assertEqual(p_inst.returncode, 0, p_inst.stdout + p_inst.stderr)
        self.assertTrue((fake_home / ".local" / "bin" / "session-state").is_symlink())

        # 3. No __pycache__ created under src/ or bin/ during CLI invocation
        cli_pycache = [
            p for p in REPO_ROOT.rglob("__pycache__")
            if p.parent != REPO_ROOT / "tests"
        ]
        self.assertEqual(cli_pycache, [])

        # 4. Invalid SESSION_STATE_GIT_BIN fails closed with structured error
        bad_git_env = env.copy()
        bad_git_env["SESSION_STATE_GIT_BIN"] = str(self.case_dir / "missing-git")
        p_bad_git = run_cli(["init", "--state-dir", str(self.case_dir / "bad-git-state"), "--live-file", str(self.case_dir / "bad-live.md"), "--json"], env=bad_git_env)
        self.assertNotEqual(p_bad_git.returncode, 0)
        self.assertEqual(json.loads(p_bad_git.stdout)["error"], "git_not_found")

        # 5. External --cluster-rules JSON classifies sections; malformed JSON fails closed
        legacy = self.case_dir / "portable-legacy.md"
        legacy.write_text(
            "# Alpha Core Status\n- 2026-12-28 alpha update\n"
            "# Unmatched Misc\n- 2026-12-29 misc note\n",
            encoding="utf-8",
        )
        rules = self.case_dir / "rules.json"
        rules.write_text(
            json.dumps([{"slug": "alpha-core", "label": "Alpha Core", "keywords": ["alpha core"]}]),
            encoding="utf-8",
        )
        p_mig = run_cli(["migrate-legacy", "--source", str(legacy), "--cluster-rules", str(rules), "--dry-run", "--json"], env=env)
        self.assertEqual(p_mig.returncode, 0, p_mig.stdout + p_mig.stderr)
        self.assertEqual(json.loads(p_mig.stdout)["project_slugs"], ["alpha-core", "general-ops"])

        bad_rules = self.case_dir / "bad-rules.json"
        bad_rules.write_text('[{"slug": "INVALID SLUG", "label": "x", "keywords": ["k"]}]', encoding="utf-8")
        p_bad_rules = run_cli(["migrate-legacy", "--source", str(legacy), "--cluster-rules", str(bad_rules), "--dry-run", "--json"], env=env)
        self.assertNotEqual(p_bad_rules.returncode, 0)
        self.assertEqual(json.loads(p_bad_rules.stdout)["error"], "invalid_cluster_rules")


if __name__ == "__main__":
    unittest.main(verbosity=2)
