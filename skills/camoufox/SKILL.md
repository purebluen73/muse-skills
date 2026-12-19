---
name: camoufox
description: "Anti-detect Firefox fork (now renamed Camoucat upstream) with engine-level C++ fingerprint spoofing, driven via Playwright API from Python/Node. Verified 2026-12-19 as the ONLY working anti-bot browser route in the Muse cloud VM (patchright/nodriver are blocked there by Chromium download policy + sandbox network isolation); pair with a residential exit for Turnstile/fingerprint walls. Heavy download (~2.5 GB); not a replacement for Muse's own browser."
---

# Camoufox (now Camoucat) — engine-level anti-detect Firefox

## Source of truth

- Upstream: https://github.com/daijro/camoufox (redirects to daijro/camoucat; MPL-2.0, LICENSE in this folder). Docs: https://camoubrowser.com
- Evaluated 2026-12-19: ~14.9k stars, very active (1000+ commits, frequent releases). Old `camoufox` PyPI/npm packages still work and install the renamed `camoucat` launcher.
- Read upstream README/docs fresh before installing; this skill is an original playbook, not upstream code. Identity generation is built in (BrowserForge lineage) — no separate BrowserForge install needed for this route.

## When to use

- First (and only verified) rung in the Muse cloud VM: patchright/nodriver cannot run there (Chromium download policy-blocked, sandbox Chromium network-isolated, nodriver DevTools port sealed — tested 2026-12-19). On local machines it is the strong fallback when Chromium routes fail.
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
