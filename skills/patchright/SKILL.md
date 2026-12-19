---
name: patchright
description: "Stealth Playwright drop-in replacement (Chromium only) that patches CDP Runtime.enable/Console.enable leaks, command-flag leaks and closed shadow roots. Use when a Python/Node script or local agent needs Playwright automation/scraping on sites with Cloudflare Turnstile or other anti-bot walls, NOTE: blocked in the Muse cloud VM (tested 2026-12-19 — Chromium download policy-blocked, sandbox Chromium network-isolated; not verified working there, camoufox is the only verified route in that environment). Local machines only. Not a replacement for Muse's own browser."
---

# Patchright — stealth Playwright (Chromium)

## Source of truth

- Upstream: https://github.com/Kaliiiiiiiiii-Vinyzu/patchright (Apache-2.0, LICENSE in this folder)
- Python package: `patchright` on PyPI; Node package likewise. Read upstream README fresh before installing or writing code; this skill is an original playbook, not upstream code.
- Evaluated 2026-12-19: ~5.5k stars, actively maintained, releases track Playwright.

## When to use

- Local-machine browser choice for the local-turnstile-route playbook. In the Muse cloud VM this route is BLOCKED (2026-12-19 test): Chromium download policy-blocked + sandbox Chromium network-isolated; use camoufox there.
- Any Playwright script that gets bot-walled: drop-in replacement, same API (`from patchright.sync_api import sync_playwright`).
- Closed shadow root interaction (Turnstile widget) via normal locators.

## Key facts

- Chromium only — Firefox/WebKit unsupported.
- Patches: avoids Runtime.enable (isolated execution contexts), disables Console API (console won't work — known trade-off), fixes command flags (`--disable-blink-features=AutomationControlled`, drops `--enable-automation` etc.), general leak fixes.
- Install: `pip install patchright` then `patchright install chromium` (downloads its Chromium build, a few hundred MB). Node: `npm install patchright`.
- Stealth depends on setup: headful (or xvfb), residential exit, consistent locale/timezone with exit geo. No guarantee against any anti-bot.

## Guardrails

- Do not download the browser or run bypass tests without user authorization for that deployment step.
- No account creation, bulk sign-up, spam, fraud, or credential stuffing. Respect target site terms; surface conflicts once.
- Proxy credentials via env/config only, never hardcode or print.
- If patchright fails on a site, escalate per local-turnstile-route ladder (stock Playwright + blink flag, then Camoufox) instead of retry loops.
