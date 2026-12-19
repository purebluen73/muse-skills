#!/usr/bin/env python3
"""Turnstile smoke test: stock Playwright Chromium vs patchright vs Camoufox.

Purpose: compare three local browser engines against a public Turnstile
demo page using the same playbook for each -- scroll the widget into the
viewport by document coordinates, click it by coordinates, then poll for
the token. A run counts as a pass ONLY when the cf-turnstile-response
token is non-empty (see poll_token's docstring for why).

Usage:
    TURNSTILE_PROXY=socks5://127.0.0.1:<port> \
    xvfb-run -a python3 turnstile_smoke.py <engine> <round>

    engine: stock | patchright | camoufox
    round:  any label, recorded in the results line

Environment variables:
    TURNSTILE_PROXY   (required) your own residential SOCKS5 exit,
                      e.g. socks5://127.0.0.1:1080
    TURNSTILE_TZ      (optional) timezone matching your exit's location,
                      used by the Camoufox run; default "Asia/Tokyo"
    TURNSTILE_LOCALE  (optional) locale matching your exit; default "ja-JP"

Output: appends one JSON line per run to results.jsonl next to this
script's parent directory and saves a screenshot shot-<engine>-<round>.png
there.

Note on evidence: the demo page uses Cloudflare's official test sitekey,
so a pass proves the click-and-token mechanics work end to end -- it does
NOT rank the engines by stealth. Judge stealth on real sites.
"""
import json
import os
import sys
import time

ENGINE = sys.argv[1]
ROUND = sys.argv[2]
URL = "https://seleniumbase.io/apps/turnstile"
PROXY = os.environ.get("TURNSTILE_PROXY", "")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
VP = {"width": 1280, "height": 1000}

result = {"engine": ENGINE, "round": ROUND, "url": URL, "proxy": PROXY,
          "pass": False, "mode": None, "token_len": 0, "elapsed_s": None,
          "notes": []}
t0 = time.time()


FIND_WIDGET = (
    "() => { const sels = ['.cf-turnstile', '[data-sitekey]',"
    " 'iframe[src*=\"challenges.cloudflare.com\"]', 'iframe'];"
    " for (const s of sels) { const el = document.querySelector(s);"
    " if (el) { const r = el.getBoundingClientRect();"
    " if (r.width > 50 && r.height > 20)"
    " return {x: r.x, y: r.y, w: r.width, h: r.height,"
    " docY: r.y + window.scrollY, sel: s}; } }"
    " return null; }")

PASS_CHECK = (
    "() => { const i = document.querySelector('input[name=\"cf-turnstile-response\"]');"
    " const tok = i ? i.value : '';"
    " const body = document.body ? document.body.innerText : '';"
    " const onWall = body.includes('Performing security verification')"
    " || body.includes('Verify you are human');"
    " return {tok: tok, onWall: onWall, title: document.title}; }")


def poll_token(page, seconds=90):
    """Poll for a Turnstile pass. A pass counts ONLY when the
    cf-turnstile-response token is non-empty. An earlier version of this
    harness also treated 'challenge wall text absent' as a pass, which
    false-positived on this demo page; token-only is the ground truth."""
    clicked = False
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            st = page.evaluate(PASS_CHECK)
        except Exception as e:
            result["notes"].append(f"poll evaluate error: {e}")
            st = {"tok": "", "onWall": True, "title": ""}
        if st["tok"]:
            return True, ("auto" if not clicked else "click")
        if not clicked:
            box = page.evaluate(FIND_WIDGET)
            if box:
                # iron rule: scroll the widget into the viewport by document coords
                page.evaluate(f"window.scrollTo(0, {max(0, int(box['docY']) - 319)})")
                time.sleep(1.0)
                box2 = page.evaluate(FIND_WIDGET)
                if box2:
                    cx = box2["x"] + 30
                    cy = box2["y"] + box2["h"] / 2
                    result["notes"].append(
                        f"widget via {box2['sel']} at x={box2['x']:.0f} y={box2['y']:.0f} "
                        f"w={box2['w']:.0f} h={box2['h']:.0f}; clicking {cx:.0f},{cy:.0f}")
                    page.mouse.click(cx, cy)
                    clicked = True
        time.sleep(2)
    return False, None


def run_chromium(launch_fn, blink_flag):
    args = ["--disable-blink-features=AutomationControlled"] if blink_flag else []
    proxy_kw = {"proxy": {"server": PROXY}} if PROXY else {}
    with launch_fn() as pw:
        browser = pw.chromium.launch(
            headless=False, args=args, **proxy_kw)
        page = browser.new_page(viewport=VP)
        page.goto(URL, timeout=60000, wait_until="domcontentloaded")
        page.wait_for_timeout(4000)
        ok, mode = poll_token(page)
        result["pass"], result["mode"] = ok, mode
        try:
            result["token_len"] = len(page.evaluate(
                "() => { const i = document.querySelector('input[name=\"cf-turnstile-response\"]');"
                " return i ? i.value : ''; }") or "")
        except Exception:
            pass
        page.screenshot(path=os.path.join(OUT, f"shot-{ENGINE}-{ROUND}.png"))
        browser.close()


def main():
    if not PROXY:
        result["notes"].append(
            "TURNSTILE_PROXY not set: set it to your own residential "
            "SOCKS5 exit, e.g. TURNSTILE_PROXY=socks5://127.0.0.1:1080")
    try:
        if ENGINE == "stock":
            from playwright.sync_api import sync_playwright
            run_chromium(sync_playwright, blink_flag=True)
        elif ENGINE == "patchright":
            from patchright.sync_api import sync_playwright
            # patchright patches the automation signals itself and its docs
            # advise against adding the blink flag on top
            run_chromium(sync_playwright, blink_flag=False)
        elif ENGINE == "camoufox":
            from camoufox.sync_api import Camoufox
            # Do NOT enable geoip: camoufox looks the exit IP up through
            # the proxy with a short timeout and the lookup can time out
            # and hang the wrapper. Set the timezone and locale by hand
            # to match your exit instead.
            tz = os.environ.get("TURNSTILE_TZ", "Asia/Tokyo")
            locale = os.environ.get("TURNSTILE_LOCALE", "ja-JP")
            proxy_kw = {"proxy": {"server": PROXY}} if PROXY else {}
            with Camoufox(headless=False, geoip=False, **proxy_kw) as browser:
                ctx = browser.new_context(
                    viewport=VP, timezone_id=tz, locale=locale)
                page = ctx.new_page()
                page.goto(URL, timeout=60000, wait_until="domcontentloaded")
                page.wait_for_timeout(4000)
                ok, mode = poll_token(page)
                result["pass"], result["mode"] = ok, mode
                try:
                    result["token_len"] = len(page.evaluate(
                        "() => { const i = document.querySelector('input[name=\"cf-turnstile-response\"]');"
                        " return i ? i.value : ''; }") or "")
                except Exception:
                    pass
                page.screenshot(path=os.path.join(OUT, f"shot-{ENGINE}-{ROUND}.png"))
        else:
            result["notes"].append(f"unknown engine {ENGINE}")
    except Exception as e:
        result["notes"].append(f"fatal: {type(e).__name__}: {e}")
    result["elapsed_s"] = round(time.time() - t0, 1)
    with open(os.path.join(OUT, "results.jsonl"), "a") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
