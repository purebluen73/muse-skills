---
name: nodriver
description: "Drive a real Chromium browser from Python without WebDriver or Selenium, using nodriver — the official successor to undetected-chromedriver — for async browser automation and web scraping on sites with Cloudflare, captcha and other anti-bot checks. Use when the user says nodriver, or wants a Python script or local agent to open a real browser, keep a login, click through a challenge, or scrape a JS-heavy page. Do not use as a replacement for Muse's own browser; that browser is separate."
---

# nodriver — real-browser automation without WebDriver

## Source of truth

- Upstream repo: https://github.com/ultrafunkamsterdam/nodriver
- Docs: https://ultrafunkamsterdam.github.io/nodriver
- Version read 2026-12-12: 0.50.99. Read the upstream `README.md` and docs fresh from that repo before you write or run anything. This skill is a playbook and guardrail summary, not a copy of upstream code. When you need an API, an example or a config, fetch it from upstream at that time and read it there. Do not paste upstream code into chat, memory, or another repo.
- License: AGPL-3.0, not MIT. If the user wants to distribute or commercialise work built on it, flag the AGPL terms first and do not promise MIT-style freedom.

## When to use

- A Python script or a local agent needs to open a real browser, load a JS-heavy page, keep a login, fill a form, click, scroll, screenshot, or read page content that a plain HTTP fetch cannot see.
- A site shows a Cloudflare or captcha challenge and a plain fetch or a headless HTTP client is blocked.
- The user explicitly asks for nodriver, or for a successor to undetected-chromedriver.

## When not to use

- The user only wants Muse to visit a website in Muse's own browser. That browser is separate and has its own challenge handling. nodriver does not plug into it.
- The user expects a guarantee of passing Cloudflare, captcha or any anti-bot check. There is none. Upstream says results vary and gives no guarantees. A bad IP or a datacenter IP can still trigger a challenge.
- The user wants to automate account creation, bulk sign-ups, spam, fraud, or any abusive use. Stop and say why.
- The target site's terms forbid automation. Surface it once and do not proceed on "just do it anyway".

## What it is, in one paragraph

nodriver is a full rewrite and the official successor to undetected-chromedriver. It drops Selenium and the chromedriver binary entirely and talks directly to the browser over the Chrome DevTools Protocol, fully asynchronously. That gives better resistance to web application firewalls and a large performance gain, with best-practice defaults built in so a short script is up and running quickly. It works with Chromium, Chrome, Edge and Brave, and exposes the full CDP domains, methods and events for full customisation.

## Requirements

- Python 3.9 or newer.
- A Chromium-based browser installed on the machine where the script runs, preferably in the default location.
- On a headless machine with no display, use a virtual screen tool or headless mode, as upstream documents.
- Only three runtime dependencies, as listed upstream. Do not add a Selenium or chromedriver dependency — the point is that there is none.

## Core capabilities

- Start in one line, with best-practice config by default. Each run uses a fresh profile and cleans it up on exit, unless the user explicitly supplies an existing profile directory.
- Save and load cookies to a file, so a tedious login does not have to be repeated. This is the login-state feature from the original post. Ask the user before you reuse a saved login, and never copy a profile or cookie file into chat, a repo, or a screenshot.
- Smart element lookup by text or selector, including iframe content. Lookup retries for the timeout duration, so waiting for an element to appear is a lookup, not a fixed sleep. Text matching prefers the closest matching text length, so a cookie button is found instead of a script in the header.
- Connect to a running Chrome debug session, and convert a running undetected-chromedriver instance to a nodriver browser and continue from there.
- Read and write local storage, add event handlers, open an external debugger without breaking the connection, and bypass an insecure-connection warning where upstream documents it.

## Cloudflare handling — what it does and does not do

- Flat-mode connection, since 0.50.1: iframes are included in most operations, with a method to list inspectable frames. Find also includes iframes, so a "verify you are human" checkbox can be found and clicked.
- A dedicated Cloudflare verify helper finds the checkbox and clicks it. It only works when not in expert mode, is currently English-only, and needs an extra image-processing package. Do not present it as a universal bypass.
- Expert mode disables web security and related protections for experienced users. It makes the browser more detectable. Never enable it by default, and say the trade-off out loud before you use it.
- The comment that matters most, from the original post's replies: Cloudflare now mainly looks at TLS fingerprinting and request rhythm. Removing WebDriver traces helps, but long background work still needs a residential proxy and random delays to hold up. That is where the sibling skill `homeline` fits — a residential exit plus random delays, not nodriver alone. Do not promise that nodriver alone will hold a long session.

## Working pattern

1. Confirm the goal, the site, and whether a login is needed. If a login is needed, ask how the user wants it handled and never ask for a password in chat.
2. Write a short async script in a worktree or a scratch directory, never on main, and read the upstream quickstart and API docs for the exact calls at that time.
3. Run it, watch the first page load, and check whether the challenge appeared, whether the login persisted, and whether the target element was found. Report what actually happened, including a challenge that still appeared.
4. If it fails, report the failure class — no browser found, profile problem, challenge still shown, element not found, network blocked — instead of retrying blindly or escalating to expert mode.
5. Clean up the fresh profile on exit, as upstream does by default. Keep a supplied existing profile only when the user explicitly asked for it.

## Safety red lines

- Never use a saved login or profile to act as the user without the user's explicit instruction for that site and that action.
- Never automate account creation at scale, credential stuffing, scraping of personal data, or evasion of a site's rate limits.
- Treat a login session as a secret. Do not copy, upload, or share a profile directory, cookie file, or local-storage dump.
- If a site shows a captcha that requires a human, hand it back to the user. Do not look for a way around a human check.

## Related skills

- `homeline` — volunteer residential exit on the user's own VPS. Pair it with nodriver when long background browser work needs a residential IP and random delays.
- `cloud-exit` — a VLESS node on a free cloud platform. Do not mix it with a browser profile or a login session.
- `gembridge` — let a web AI work on local code. nodriver is for a Python script driving a browser, not for a web AI taking over a Paseo session.
