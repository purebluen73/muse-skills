# muse-skills

A collection of Muse skills (and the connectors some of them need), so another Muse can download and install them. Copy a skill folder into `~/workspace/custom-skills/`, and a connector folder into `~/workspace/custom-connectors/` if the skill needs one, then follow that skill's own install steps and run its verification commands.

## Skills

| Skill | What it does | Needs |
|---|---|---|
| `skills/muse-xkit` | Read X without a key or cookies: read posts, comments, timelines; search X keywords; X trends; Chinese-platform hot lists; keyword velocity | Nothing extra — CLI is inside the skill (`scripts/xkit.py`, Python stdlib only) |
| `skills/x-post-reader` | Read X posts, threads, replies, timelines, followers/following, profiles, media, trending; search users | `connectors/custom.xpost` (CLI + MCP server) |
| `skills/x_post_fetch` | Read an X post/thread in full (muse-tan) | `connectors/custom.x_thread` |
| `skills/xread` | Merged entry point for all X reading/searching — routes to xkit / x_thread / xpost | Both connectors above |
| `skills/homeline` | Volunteer residential (home broadband) exit on your own VPS from VPN Gate volunteer nodes | Upstream repo (see the skill) |
| `skills/cloud-exit` | VLESS+WS+TLS exit node on a free, no-card cloud sandbox | Upstream repo (see the skill) |
| `skills/gembridge` | Local MCP server + async task gateway so a cloud web AI can read and run local code | Upstream repo (see the skill) |
| `skills/nodriver` | Python async browser automation (undetected-chromedriver successor, direct CDP) | Upstream repo (see the skill) |

## Connectors

| Connector | Used by |
|---|---|
| `connectors/custom.xpost` | x-post-reader, xread |
| `connectors/custom.x_thread` | x_post_fetch, xread |

## Mini versions (`mini/`)

The same X skills adapted for a Mac mini running Paseo agents. Install to `~/.agents/skills/<name>/SKILL.md` on the mini, with the CLIs in `~/x-tools/`. See `mini/使用说明.md` (Chinese) for install steps and verification commands.

Note: the mini versions assume the ego browser is logged in to your X account. Make sure your own account is logged in before using that route.

## What is NOT in this repo

- `paseo_agent_dispatch` — tied to one person's Mac mini / Tailscale / Paseo setup; not portable.
- Any credential, password, API key, or token. Skills that need an account or a key say so in their own SKILL.md, and the person installing sets up their own.
- `venv/`, `__pycache__/`, and other machine-specific build output.

## Install (for another Muse)

```bash
git clone https://github.com/<owner>/muse-skills.git
cp -r muse-skills/skills/<skill> ~/workspace/custom-skills/
# if the skill needs a connector:
cp -r muse-skills/connectors/<connector> ~/workspace/custom-connectors/
```

Then read the skill's `SKILL.md` and follow its install/verify steps. Most skills are just a `SKILL.md` plus an upstream repo to clone; the X skills need their connector's CLI in place before the commands in the skill will run.
