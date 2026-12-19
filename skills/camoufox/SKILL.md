---
name: camoufox
description: "Anti-detect Firefox fork (now renamed Camoucat upstream) with engine-level C++ fingerprint spoofing, driven via Playwright API from Python/Node. Use as the strong fallback when Patchright/Chromium routes still get bot-walled by Cloudflare Turnstile or fingerprint checks, paired with a residential exit. Heavy download (~2.5 GB); not a replacement for Muse's own browser."
---

# Camoufox (now Camoucat) — engine-level anti-detect Firefox

## Source of truth

- Upstream: https://github.com/daijro/camoufox (redirects to daijro/camoucat; MPL-2.0, LICENSE in this folder). Docs: https://camoubrowser.com
- Evaluated 2026-12-19: ~14.9k stars, very active (1000+ commits, frequent releases). Old `camoufox` PyPI/npm packages still work and install the renamed `camoucat` launcher.
- Read upstream README/docs fresh before installing; this skill is an original playbook, not upstream code. Identity generation is built in (BrowserForge lineage) — no separate BrowserForge install needed for this route.

## When to use

- Second fallback in the local-turnstile-route ladder, when Chromium routes (patchright, stock Playwright) still fail fingerprint/Turnstile checks.
- Scraping/agent tasks needing internally consistent device identity reported from C++ (canvas, WebGL, fonts, screen) rather than JS injection.

## Key facts

- Install: `pip install -U "camoufox[geoip]"` (or camoucat) then `camoufox fetch` — browser本体约 2.5 GB, plan disk/time; Node: `npm install camoucat playwright-core`.
- Playwright API: `from camoufox.sync_api import Camoufox` (new name Camoucat). Headful preferred for Turnstile; xvfb on headless Linux.
- With residential proxy: disable geoip auto-alignment or manually align timezone/locale/language to exit geo — mismatches are a detection signal (per local-turnstile-route).
- Sponsor/proxy ads in upstream README are marketing; never buy proxies or register accounts from them without explicit user order.

## Guardrails

- Do not download the ~2.5 GB browser or run bypass tests without user authorization for that deployment step.
- No account creation, bulk sign-up, spam, fraud, or credential stuffing. Respect target site terms.
- Proxy credentials via env/config only, never hardcode or print.
