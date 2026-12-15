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
| `skills/home-egress` | Verify residential exit IPs (purity, drift ledger), audit OpenVPN configs, manage URnetwork hosted proxies and VPN Gate deployment modes | Nothing extra — CLI is inside the skill (`scripts/egress.py`, Python stdlib only); URnetwork features need your own URnetwork account. Upstream: 0xkaka/home-egress-skill (MIT, LICENSE included) |
| `skills/no-vps` | Volunteer home-broadband exit with no VPS and no subscription: decode a VPN Gate volunteer's OpenVPN profile from the official list, import it into the phone/computer OpenVPN client, connect directly, measure the exit, swap backups on mismatch | Nothing extra — no account, no server; upstream repo (see the skill). Upstream author states the no-VPS path is untested end to end |

## Connectors

| Connector | Used by |
|---|---|
| `connectors/custom.xpost` | x-post-reader, xread |
| `connectors/custom.x_thread` | x_post_fetch, xread |

## Mini versions (`mini/`)

The same skills adapted for a Mac mini running Paseo agents (or any local agent that reads `~/.agents/skills/`). Install to `~/.agents/skills/<name>/SKILL.md` on the mini (copy the whole folder for `home-egress-mini`, which carries its CLI), with the X CLIs in `~/x-tools/`. See `mini/使用说明.md` (Chinese) for install steps and verification commands.

| Mini version | Skill |
|---|---|
| `mini/x-post-reader-mini` | x-post-reader |
| `mini/muse-tan-mini` | x_post_fetch (functional equivalent) |
| `mini/muse-xkit-mini` | muse-xkit |
| `mini/xread-mini` | xread |
| `mini/homeline-mini` | homeline |
| `mini/cloud-exit-mini` | cloud-exit |
| `mini/gembridge-mini` | gembridge |
| `mini/nodriver-mini` | nodriver |
| `mini/home-egress-mini` | home-egress (whole skill folder, CLI included) |
| `mini/no-vps-mini` | no-vps |

Note: the X mini versions assume the ego browser is logged in to your X account. Make sure your own account is logged in before using that route.

## Accounts: what needs registration

This is the original author's actual registration status, so you can see which skills run on a registered account and which run without one.

Registered and in use:

- **URnetwork** (ur.io), free account — the URnetwork exits in `home-egress` run on this; the free plan has 1 hosted-proxy slot.
- **Exa** (exa.ai), free account — connected via OAuth, which lifts the anonymous rate limit on the Exa search leg of `muse-xkit`.
- **GitHub** account — this repository.
- **tunnelbroker.net** (Hurricane Electric) account — one IPv6 tunnel in use; unrelated to the skills in this repo, listed for reference only.

Works without registering anything:

- All X skills (`muse-xkit`, `xread`, `x-post-reader`, `x_post_fetch`) — no login, no cookies. Without an Exa account the Exa search leg is anonymously rate-limited; the other search legs work normally.
- `homeline` — your own VPS plus VPN Gate volunteer nodes, no account anywhere; the author runs four residential-exit lines this way.
- `no-vps` — VPN Gate volunteer OpenVPN profiles imported straight into the device's OpenVPN client; no VPS, no account. Note the author's field-tested corrections inside the skill: a URnetwork export QR does not work directly in a phone proxy client, and a cloud computer cannot serve as the homeline ingress.
- `home-egress` local features — `check-ip`, `ledger`, `ovpn-audit`, `vpngate decide` need no account.
- `nodriver` and `gembridge` — local tools, no registration.

Not registered, not deployed:

- **Unikraft Cloud** and **E2B** — `cloud-exit` is a skill document only; the author never registered or deployed on either platform. These platforms may not accept muse.ai email addresses for registration; that is unverified.
- **Grok** and **Weir** — the optional `muse-xkit` channels stay off by rule; never registered or enabled.

Whether to register URnetwork or Exa accounts is up to whoever installs this. Red lines either way: X access stays read-only with no login and no cookie export; do not enable the Grok/Weir channels; do not enable the `.mcp.json` in `home-egress`.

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
