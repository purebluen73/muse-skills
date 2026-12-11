---
name: gembridge
description: "Let a cloud web AI (Gemini Web, Claude Web, Meta Muse) read and run the user's local code through GemBridge, a local MCP server and async task gateway on the Mac mini or another machine, with OAuth 2.1, three security profiles, snapshots and rollback, token saving, and multi-device federation. Includes the Paseo handover flow: file-level, serial handover between a Paseo agent and a web client, never a live Paseo session takeover. Use when the user says gembridge, GemBridge, or wants the web AI to take over / review / continue local work."
---

# GemBridge — web AI working on local code

## Source of truth

- Upstream repo: https://github.com/mingzi206-gh/GemBridge
- Version read 2026-12-12: v0.11.2. Read the upstream `README.md`, `AGENTS.md`, `SECURITY.md` and `docs/PROVIDER-POLICY.md` fresh from that repo before you install or configure anything. This skill is a playbook and guardrail summary, not a copy of upstream code, scripts or configs. When you need a command, a config or a template, fetch it from upstream at that time and read it there. Do not paste upstream scripts or configs into chat, memory, or another repo.

## When to use

- The user wants Gemini Web, Claude Web or Meta Muse to read, review, edit or run code that lives on the Mac mini or another local machine.
- The user wants to use idle Gemini Web quota on a local project, with a human in the loop, on a task that belongs to that web surface.
- The user wants one web dialog to work across several machines, or to aggregate local and remote MCP servers in one place.
- The user asks for a handover between a Paseo agent and a web client. See the Paseo handover section below — it is file-level and serial, not a session takeover.

## When not to use

- The user wants the web client to take over a live Paseo agent, its in-memory context, its pending question, its model or its quota. GemBridge cannot do that. Say so plainly and offer the file-level handover instead.
- The user wants to route around a provider limit, quota or restriction by switching accounts, projects, keys, IPs or clients to continue the same workload. That is forbidden by the upstream provider policy and by this skill. Stop and say why.
- The user wants a fixed IP, guaranteed uptime, anonymity, or a shared / commercial service. Say so and stop.
- A step needs a fee, a card, or identity verification. Stop and hand the decision to the user.

## What it is, in one paragraph

GemBridge runs on the machine that holds the code. It exposes a remote MCP server and an async task gateway over HTTPS, with OAuth 2.1 and a read-only entry point, plus a local control console. A cloud web AI connects to it and can read files, search code, edit with verification and automatic rollback, run tests and commands within the chosen profile, call local stdio MCP servers and remote Streamable HTTP MCP servers, and use shared memory and a collaboration board. Every file change is snapshotted first. Only two Python dependencies are required for the core, with an optional office extension.

## Install and configure — ask first, always

Upstream's own agent contract is mandatory here: before you initialise or launch anything, ask the user for the two things, in one short question:

1. Which local code folder to expose as the workspace. Never guess. Never point it at the GemBridge repo itself, a filesystem root, the user's home directory, or Desktop.
2. Which security profile: power (full, default), standard (no arbitrary shell, no git push), or readonly (read-only audit, zero writes and zero shell).

Then install from PyPI first, launch, run the built-in diagnostics, and generate a two-minute one-time pairing code for OAuth web clients. Prefer pairing codes over pasting the master token into a browser form. For a persistent background service, use a persistent install, not an ephemeral runner cache.

## Profiles and least privilege

- Start readonly for review. Move to standard only when writes are needed. Reserve power for supervised work in a workspace the user can afford to have modified.
- The confirmation-prompt override is off by default. Leave it off for provider-connected clients unless the user fully accepts the prompt-injection and account-risk trade-off, and say that trade-off out loud first.
- Desktop handoff, clipboard read, broad whole-drive roots, MCP Hub bridging, and LAN console access are all opt-in and off by default. Never turn one on without the user's explicit consent.

## Token hygiene

- Never read, print or echo the master token into chat logs. Copy it to the clipboard only, never print it.
- Prefer two-minute pairing codes for web clients. If a token is ever exposed, tell the user to rotate it and revoke sessions in the console.
- Token saving is a real feature, not a trick: native tool schemas are slimmed without losing capability, optional toolsets can be hidden, code can be read by symbol instead of by whole file, and command output can be compacted after redaction. Report the upstream figures as upstream claims, not as a guarantee for the user's task.

## Tunnel and console access

- Default tunnel mode tries Tailscale Funnel first and silently falls back to a public cloudflared tunnel. That fallback publishes the endpoint to the public internet, so do not rely on the default when the user wants private access.
- Tailnet-only mode: turn Funnel off, expose the gateway only inside the private tailnet, and start with no tunnel. That works for clients inside the same tailnet, such as a local IDE or another GemBridge instance. Cloud web clients connect back from the public internet and cannot reach a private tailnet address — they still need Funnel.
- The console is loopback-only by default and returns 404 for any public proxy or tunnel header. On a headless Linux host, enable the LAN console explicitly, with private LAN / Tailscale CIDR allowlisting plus token login. Never expose the console on the public internet.

## Multi-device federation

- A primary GemBridge can mount another machine's GemBridge through MCP Hub using standard Streamable HTTP MCP, in catalog mode so remote tools are folded behind a search and call pair instead of duplicating every remote schema on every turn.
- Authentication is per device: the remote machine generates its own two-minute pairing code, optionally capped to readonly or standard, and the primary exchanges it for rotating tokens. A static bearer header is the faster option for headless and LAN peers.
- Loop protection stamps each hop and rejects cycles and hops beyond the documented limit. Use the read-only remote entry point when the remote side must not be written to.
- For this user, the natural shape is: a primary instance on the workstation or the mini, mounting the other machine as a federated peer, each with its own workspace and profile. Do not mount the same machine to itself, and do not create a cycle.

## Paseo handover — file-level, serial, never live

This is the part the user asked for explicitly. Get it right.

### What it is not

- GemBridge does not talk to the Paseo daemon. It cannot list Paseo agents, read a Paseo agent's session, answer its pending question, switch its model or provider, or resume it.
- A Paseo UI switch starts a new agent and converts the old session over. GemBridge has no equivalent conversion for Paseo.
- GemBridge's own one-round handover is between a web client and a local CLI or IDE through its memory and collaboration board. Paseo agents do not write to GemBridge memory by default, so that handover does not happen automatically for Paseo work.

### What it is

- The web client works on the same files the Paseo agent worked on, in the same git worktree, from a handoff the Paseo side left on disk. The handoff is the bridge. Without it, the web client is guessing.
- The handover is serial: one side stops completely before the other side starts. Never run a Paseo agent and a web client on the same files at the same time. GemBridge's write gate only guards writes inside GemBridge; it cannot guard a Paseo agent writing the same files from outside.

### Handoff file — required, both directions

Before either side hands over, it must leave a handoff file in the task directory, in plain language, with at least:

- What the task is and what "done" means for this step.
- What is finished, with file paths and test or verification results.
- What is next, in order, and what is blocked and why.
- What changed since the last handoff, as a diff the other side can check.
- Any pending decision the user must make, and what happens if it is not made.

The receiving side must read the handoff and the code before it writes anything, and must say what it understood before it starts.

### Steps

1. Paseo side stops. The agent writes its handoff, commits or leaves the worktree in a clean, describable state, and sleeps or finishes. Do not leave it running in the background while the web side works.
2. Web side starts readonly. Connect through GemBridge to the same worktree, read the handoff, review the diff, and report back what it will do. Only then move to standard or power, supervised, for the agreed step.
3. Web side finishes its step and writes its own handoff: what changed, what was tested, what the result was, what is next.
4. Back to Paseo: do not assume the old agent sees external changes. Resume manually in the Paseo UI, or dispatch a new agent with the handoff and the断点, in the same workspace, on the same branch. The new agent must read the handoff and the diff before it continues.
5. If either side finds the handoff is missing, stale, or contradicts the files, stop and ask the user. Do not invent the missing context.

### Worked limitation — AoYing Round 4

Round 4 reached 6 of 45 valid subjects when its Codex agent died on the weekly limit, in its Paseo workspace. A web client through GemBridge can read that workspace, verify the subjects already done, and review the Judge packets. It cannot resume the agent's internal runner, continue the next subject in the same agent session, or recover the seventh subject's unknown outcome from the agent's memory. Continuing the experiment still needs a manual resume or a new dispatch in Paseo when the quota returns. Use that as the test of whether a handover claim is honest: if it needs the agent's live state, it is not a GemBridge handover.

### Workspace rules for Paseo work

- Point GemBridge at the task's git worktree directory only.
- Never point it at the Paseo home or config directory, a filesystem root, the home directory, Desktop, or the GemBridge repo itself. Those contain daemon config, credentials, or everything at once.
- Keep the Paseo rule that coding work lives in an isolated worktree on its own branch, never main, never auto-merge, push or publish without the user's confirmation. GemBridge does not override that rule.

## Provider policy — read it, follow it

- Different provider surfaces have different terms and limits. Do not treat Gemini Apps, the Gemini API, Antigravity, and scheduled tasks as interchangeable.
- Use the provider's documented connection path. Do not automate a provider's consumer web UI, scrape it, or extract cookies or session credentials.
- Keep a human in the loop. Treat scheduled or unattended runs as higher risk: keep them rare, short, readonly where possible, and easy to stop.
- On a limit, quota, 429 or Retry-After signal, stop or back off, wait for the stated reset, and reduce concurrency and context size. Do not rotate accounts, projects, keys, IPs or clients to combine allowances or continue a workload a provider has just limited.
- Do not run several provider clients, scheduled tasks and federation peers against the same account at once just because the gateway can accept the connections. Finish one self-contained task before starting the next.
- Do not share or resell access. A pairing code or token is local developer access to the user's machine.

## Safety red lines

- Default isolation covers secrets, private keys, system core directories, local high-risk control ports, and the gateway's own home directory. Do not weaken it to make a task easier.
- Snapshots and rollback stay on. Never disable them to save time.
- Power mode shell runs with the local OS user's privileges. A public endpoint in power mode is a high-risk combination — say so before you enable it.
- If a token, pairing code, or tunnel URL is ever exposed, rotate and revoke immediately and tell the user.

## Related skills

- `paseo_agent_dispatch` — dispatch and supervise Paseo agents on the Mac mini. GemBridge does not replace it; the two meet only through the file-level handover above.
- `homeline` — volunteer residential exit on the user's own VPS. `cloud-exit` — a VLESS node on a free cloud platform. Do not mix them with GemBridge's tunnel choice.
