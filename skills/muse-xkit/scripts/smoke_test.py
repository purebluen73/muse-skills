#!/usr/bin/env python3
"""xkit smoke test: one real request per core capability.

Run after any xkit change:
    python3 scripts/smoke_test.py
Exit code 0 only if read/comments/search/trends all return data.
Each check shells out to xkit.py exactly as a user would, so it
covers the full fallback chains, not internal functions.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
XKIT = os.path.join(HERE, "xkit.py")
# jack's first tweet: stable, public, has replies.
POST = "https://x.com/jack/status/20"

CHECKS = [
    ("read", ["read", POST], 120,
     lambda out: "just setting up" in out.lower()),
    ("comments", ["comments", POST, "--count", "3"], 120,
     lambda out: "channel=fxembed" in out or "channel=" in out),
    ("search", ["search", "bitcoin", "--count", "3"], 180,
     lambda out: "results via" in out),
    ("trends", ["trends", "--count", "5"], 120,
     lambda out: "channel=" in out and "channel=none" not in out),
]


def main():
    failures = []
    for name, argv, timeout, ok_fn in CHECKS:
        t0 = time.time()
        try:
            # XKIT_CACHE=0: smoke must exercise the real search legs,
            # never answer from the 5-minute cache.
            env = dict(os.environ, XKIT_CACHE="0")
            p = subprocess.run([sys.executable, XKIT] + argv,
                               capture_output=True, text=True,
                               timeout=timeout, env=env)
            out = p.stdout + p.stderr
            ok = p.returncode == 0 and ok_fn(out)
            detail = ""
            for line in out.splitlines():
                if line.startswith("[xkit] channel="):
                    detail = line.strip()
        except subprocess.TimeoutExpired:
            ok, detail = False, f"timeout after {timeout}s"
        print(f"{'PASS' if ok else 'FAIL'} {name:<9} "
              f"({time.time()-t0:.1f}s) {detail}")
        if not ok:
            failures.append(name)
    if failures:
        print(f"smoke test FAILED: {', '.join(failures)}")
        return 1
    print("smoke test OK: read/comments/search/trends all returned data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
