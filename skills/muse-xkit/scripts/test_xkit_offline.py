#!/usr/bin/env python3
"""Offline unit tests for xkit hardening (no external network).

Run: python3 scripts/test_xkit_offline.py
Covers link parsing, corrupt-state recovery, cache roundtrip + stale,
circuit-breaker logic, Tor handshake gate (fake-live loopback port),
input clamping, SSRF guards, curl stdin header config, VxTwitter
normalization, Exa classification, and ledger rotation.
"""
import importlib.util
import json
import os
import socket
import sys
import tempfile
import threading
import time
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("xkit", os.path.join(HERE, "xkit.py"))
xkit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(xkit)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="xkit-test-")
        os.environ["XKIT_DATA_DIR"] = self.tmp
        for k in ("XKIT_HARDENING", "XKIT_CACHE", "XKIT_PRIVATE",
                  "XKIT_TOR_GATE", "XKIT_LEDGER"):
            os.environ.pop(k, None)
        xkit._TOR_GATE_CACHE.clear()

    def tearDown(self):
        os.environ.pop("XKIT_DATA_DIR", None)


class TestParseAndGuards(Base):
    def test_parse_ref(self):
        self.assertEqual(xkit.parse_ref("https://x.com/jack/status/20"),
                         ("jack", "20"))
        self.assertEqual(xkit.parse_ref("1234567890123"), (None, "1234567890123"))
        self.assertEqual(xkit.parse_ref("nonsense"), (None, None))

    def test_nitter_host_suffix(self):
        self.assertEqual(xkit._valid_nitter_host("nitter.example.com"),
                         "nitter.example.com")
        for bad in ("foo.local", "foo.internal", "foo.lan", "foo.home",
                    "localhost", "127.0.0.1", "10.0.0.5", "x.onion"):
            self.assertEqual(xkit._valid_nitter_host(bad), "", bad)

    def test_ssrf(self):
        self.assertTrue(xkit._url_ssrf_ok("https://api.vxtwitter.com/x"))
        self.assertFalse(xkit._url_ssrf_ok("https://192.168.1.1/x"))
        self.assertFalse(xkit._url_ssrf_ok("https://169.254.169.254/latest"))
        self.assertFalse(xkit._url_ssrf_ok("http://example.com/x"))
        self.assertFalse(xkit._url_ssrf_ok("https://foo.internal/x"))
        self.assertFalse(xkit._url_ssrf_ok("https://127.0.0.1:8888/healthz"))
        self.assertTrue(xkit._url_ssrf_ok("http://127.0.0.1:8888/healthz",
                                          allow_loopback=True))

    def test_helper_cmd(self):
        self.assertTrue(xkit._valid_helper_cmd("/usr/bin/curl"))
        self.assertFalse(xkit._valid_helper_cmd("curl"))
        self.assertFalse(xkit._valid_helper_cmd("/usr/bin/python3"))  # symlink
        self.assertFalse(xkit._valid_helper_cmd("/nonexistent/x"))

    def test_clamp_inputs(self):
        a = types.SimpleNamespace(cmd="search", count=9999, query="x" * 500)
        xkit._clamp_inputs(a)
        self.assertEqual(a.count, 50)
        self.assertEqual(len(a.query), 200)
        a = types.SimpleNamespace(cmd="comments", count=0, pages=999)
        xkit._clamp_inputs(a)
        self.assertEqual((a.count, a.pages), (1, 20))

    def test_curl_header_config(self):
        cfg = xkit._curl_header_config(['Authorization: Bearer s3cr"et'])
        self.assertIn(b'header = "Authorization: Bearer s3cr\\"et"', cfg)

    def test_exa_classify(self):
        self.assertEqual(xkit._exa_classify(401, ""), "401")
        self.assertEqual(xkit._exa_classify(402, ""), "402")
        self.assertEqual(xkit._exa_classify(429, ""), "429")
        self.assertEqual(xkit._exa_classify(200, "rate limit exceeded"), "429")
        self.assertIsNone(xkit._exa_classify(200, "ok"))
        # Regression: a status id containing "402" is not payment-required.
        self.assertIsNone(xkit._exa_classify(200, "status/2132258514144026994"))


class TestStateRecovery(Base):
    def test_corrupt_state(self):
        p = os.path.join(self.tmp, "state.json")
        with open(p, "w") as f:
            f.write("{not json")
        self.assertEqual(xkit._load_state(p), {})
        d = xkit._load_json_file(p, {"a": 1})
        self.assertEqual(d, {"a": 1})

    def test_corrupt_breaker(self):
        os.makedirs(self.tmp, exist_ok=True)
        with open(xkit._breaker_path(), "w") as f:
            f.write("garbage{{{")
        allowed, _ = xkit._breaker_check("ddg")
        self.assertTrue(allowed)
        xkit._breaker_record("ddg", "403")
        self.assertEqual(xkit._breaker_load()["ddg"]["hard"], 1)


class TestBreaker(Base):
    def test_hard_cooldown_escalation(self):
        now = 1_000_000.0
        for _ in range(3):
            xkit._breaker_record("ddg", "403", now=now)
        allowed, remaining = xkit._breaker_check("ddg", now=now + 1)
        self.assertFalse(allowed)
        self.assertGreater(remaining, 4 * 60)
        self.assertLessEqual(remaining, 5 * 60)
        # Cooldown expiry allows a trial; one more hard failure
        # escalates to the 15-minute level.
        allowed, _ = xkit._breaker_check("ddg", now=now + 5 * 60 + 1)
        self.assertTrue(allowed)
        xkit._breaker_record("ddg", "403", now=now + 5 * 60 + 1)
        allowed, remaining = xkit._breaker_check("ddg", now=now + 5 * 60 + 2)
        self.assertFalse(allowed)
        self.assertGreater(remaining, 14 * 60)

    def test_empty_cooldown_and_success_clear(self):
        now = 2_000_000.0
        for _ in range(3):
            xkit._breaker_record("exa", "empty", now=now)
        allowed, remaining = xkit._breaker_check("exa", now=now + 1)
        self.assertFalse(allowed)
        self.assertLessEqual(remaining, 5 * 60)
        xkit._breaker_record("exa", "ok", now=now + 10)
        allowed, _ = xkit._breaker_check("exa", now=now + 11)
        self.assertTrue(allowed)
        self.assertEqual(xkit._breaker_load()["exa"]["empty"], 0)

    def test_tor_down_never_counts(self):
        for _ in range(5):
            xkit._breaker_record("you", "tor-down")
        allowed, _ = xkit._breaker_check("you")
        self.assertTrue(allowed)

    def test_hardening_off(self):
        os.environ["XKIT_HARDENING"] = "0"
        for _ in range(5):
            xkit._breaker_record("ddg", "403")
        allowed, _ = xkit._breaker_check("ddg")
        self.assertTrue(allowed)
        self.assertFalse(xkit._cache_enabled())


class TestCache(Base):
    POSTS = [{"handle": "jack", "id": "20", "date": "", "text": "hi",
              "stats": {}, "url": "https://x.com/jack/status/20"}]

    def test_roundtrip_and_stale(self):
        xkit._cache_save("bitcoin  price", 5, False, self.POSTS,
                         ["ddg=1", "tavily(403)"])
        entry, age = xkit._cache_load_fresh("bitcoin price", 5, False)
        self.assertIsNotNone(entry)
        self.assertEqual(entry["posts"][0]["id"], "20")
        self.assertIn("tavily(403)", entry["leg_notes"])
        # Different count: no fresh hit, but stale lookup finds it.
        entry2, _ = xkit._cache_load_fresh("bitcoin price", 10, False)
        self.assertIsNone(entry2)
        stale, _ = xkit._cache_find_stale("bitcoin price", False)
        self.assertIsNotNone(stale)
        # Private cache is separate.
        stale_p, _ = xkit._cache_find_stale("bitcoin price", True)
        self.assertIsNone(stale_p)

    def test_corrupt_cache(self):
        xkit._cache_save("q", 5, False, self.POSTS, [])
        path = os.path.join(xkit._cache_dir(),
                            xkit._cache_key("q", 5, False) + ".json")
        with open(path, "w") as f:
            f.write("{broken")
        entry, _ = xkit._cache_load_fresh("q", 5, False)
        self.assertIsNone(entry)


class TestTorGate(Base):
    def _serve(self, handler):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(5)
        port = srv.getsockname()[1]

        def loop():
            srv.settimeout(5)
            try:
                while True:
                    conn, _ = srv.accept()
                    threading.Thread(target=handler, args=(conn,),
                                     daemon=True).start()
            except Exception:
                pass
        threading.Thread(target=loop, daemon=True).start()
        self.addCleanup(srv.close)
        return f"127.0.0.1:{port}"

    def test_fake_live_port_fails_fast(self):
        # Accepts but never answers: the classic fake-live Tor.
        addr = self._serve(lambda c: time.sleep(4))
        t0 = time.time()
        self.assertFalse(xkit._tor_handshake(addr, timeout=1.0,
                                             use_cache=False))
        self.assertLess(time.time() - t0, 2.5)

    def test_real_socks_greeting_passes(self):
        def handler(c):
            c.recv(10)
            c.sendall(b"\x05\x00")
            c.close()
        addr = self._serve(handler)
        self.assertTrue(xkit._tor_handshake(addr, timeout=2.0,
                                            use_cache=False))

    def test_dead_port(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        self.assertFalse(xkit._tor_handshake(f"127.0.0.1:{port}",
                                             timeout=1.0, use_cache=False))


class TestVxAndLedger(Base):
    def test_vx_normalize(self):
        d = {"tweetID": "20", "text": "just setting up my twttr",
             "user_screen_name": "jack", "likes": 1, "retweets": 2,
             "replies": 3, "date": "Tue Mar 21 20:50:14 +0000 2006",
             "media_extended": [
                 {"type": "image", "url": "https://pbs.twimg.com/a.jpg"},
                 {"type": "video", "url": "https://video.twimg.com/b.mp4"}],
             "qrt": {"tweetID": "21", "text": "quoted",
                     "user_screen_name": "nasa", "likes": 0,
                     "retweets": 0, "replies": 0, "date": ""}}
        s = xkit._vx_normalize(d, "jack", "20")
        self.assertEqual(s["author"]["screen_name"], "jack")
        self.assertEqual(s["reposts"], 2)
        self.assertEqual(len(s["media"]["photos"]), 1)
        self.assertEqual(len(s["media"]["videos"]), 1)
        self.assertEqual(s["quote"]["id"], "21")
        self.assertIsNone(xkit._vx_normalize({"text": ""}))

    def test_ledger_rotation(self):
        for i in range(50):
            xkit._ledger_append("search",
                                [{"leg": "ddg", "status": "ok", "ms": i,
                                  "count": 1}], max_bytes=2000)
        path = os.path.join(self.tmp, "xkit-health-ledger.jsonl")
        self.assertLessEqual(os.path.getsize(path), 2600)
        with open(path) as f:
            lines = [json.loads(l) for l in f if l.strip()]
        self.assertTrue(lines)
        self.assertEqual(lines[-1]["legs"][0]["ms"], 49)


if __name__ == "__main__":
    unittest.main(verbosity=2)
