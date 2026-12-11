---
name: cloud-exit
description: "Deploy a lightweight VLESS+WS+TLS exit node on a free, no-card cloud sandbox or container platform, with platform evaluation, login and API credential automation, binary upload and process keep-alive, end-to-end acceptance, and subscription plus QR delivery. Use when the user asks for cloud-exit, 云出口, a free cloud node, or to deploy / verify a node on a free cloud platform. Do not use for a VPS homeline line — that is homeline."
---

# Cloud-exit — a VLESS exit node on a free cloud platform

## Source of truth

- Upstream repo: https://github.com/free-dam-man/cloud-exit-node-deploy
- Read the upstream `SKILL.md` and its `references/` fresh from that repo before you build anything. This skill is a playbook and guardrail summary, not a copy of the upstream templates or scripts. Do not paste upstream scripts or configs into chat, memory, or another repo. When you need a template or a script, fetch it from upstream at build time and read it there.

## When to use

- The user wants a self-run exit node but has no VPS to use, or wants a temporary node, and accepts a platform time limit.
- The user asks to deploy on a specific free cloud platform, to automate a platform's login and API credential, or to verify a deployed node end to end.
- The user says "cloud-exit", "云出口", or names the upstream repo.

## When not to use

- The platform forces card verification, puts a hard human challenge on registration or login that cannot be passed, only accepts git deployment or a fixed runtime and cannot run a static binary, or its terms plainly forbid proxy / tunnel use. Any of those is a reason to change platform, not to work around it.
- The user wants a fixed IP, a guaranteed uptime, anonymity, or a shared / commercial service. Say so plainly and stop.
- A step needs a fee, a card, or identity verification. Stop and hand the decision to the user.

## Delivery standard — all four, or it is not done

A usable node must have, together: a share link the client can import, a QR code the phone can scan, a measured exit (public IP plus country, city and ASN, measured through the real proxy chain), and a limit statement (time limit, traffic and concurrency limits, what happens at expiry, how to recover). "The process is up" or "the port is listening" is not delivery.

## Five-step flow (conceptual — details live upstream)

1. Platform evaluation, first. Check in order: card required, human challenge, whether you can upload and run your own static binary, how public access works, whether the process survives after the command returns, the single-instance time limit, and the platform's acceptable-use terms for proxy, VPN and tunnel use. Reject early — the earlier the rejection, the less time is wasted. The upstream platform matrix is a starting point only; platform policy changes, so re-check the key items before you build.
2. Credential automation. Get an API credential without manual clicks: prefer a public API-key page, then a directly callable login API, and only then browser UI automation as a fallback. Verify the header name with a light read-only call first, because the same concept differs across platforms and a wrong header gives a misleading auth error.
3. Deploy. Create the instance with every create-only network switch set in one go — public access and port allowlists cannot be changed after creation, so a miss means rebuilding. Upload the binary and config, listen on all interfaces inside the instance as upstream documents, start it detached from the session, then confirm the port is listening and take the public domain.
4. End-to-end acceptance, through the real proxy chain. Never count a server-side localhost curl as a pass. First check the public domain directly from outside, then run a local client through the node and request a connectivity check and an IP lookup through it. Both must pass.
5. Deliver the four items above, with the limit stated up front. If the platform only lives for a short time, say so explicitly: it is a temporary node, and give the user the choice of accepting timed rebuilds (domain, subscription and QR change with each rebuild) or using a platform without a time limit as the main node.

## Platform conclusions, from upstream field work

- Usable, as documented upstream: E2B, a Firecracker sandbox, no card, but a single session lasts at most one hour and needs public traffic enabled at creation — a temporary supplement that must be rebuilt on a timer. Unikraft Cloud, a unikernel instance, no card and no time limit, with scale-to-zero sleep and an automatically assigned domain — the documented long-term main-node candidate. Quotas there are per metro, so read the upstream matrix before you promise capacity.
- Rejected, as documented upstream, for varied reasons: forced card verification, human challenges, unreachable domains, terms forbidding forwarding use, Discord-only OAuth, git-only deployment, or GitHub authorisation / card requirements. Do not re-litigate a rejection without fresh evidence that the platform changed.
- For a new platform, run the upstream evaluation checklist in order and stop at the first hard rejection.

## Common pitfalls, in brief

- Public access returning a forbidden response that mentions a traffic token usually means public access was off at creation — a create-only setting, so rebuild with it on.
- A process that vanishes after the command returns was run in the foreground and reaped with the session — start it detached and check listening state in the same command.
- A client that connects but gets nothing further usually means the upstream WebSocket handshake failed — check the public domain directly first, then suspect the public-access switch or TLS / host handling.
- Browser automation that cannot fill a React input, or a page fetch that fails CSRF, usually means the flow and cookie are not in the same session — follow the upstream browser-automation notes instead of inventing a workaround.
- Never use a process-kill pattern that can match your own shell command.

## Safety and boundaries

- Only the user's own registered account. Never accept a paid term for them, never bind a payment method, never store their credentials in a skill file, a log, or a reply.
- A platform whose terms plainly forbid this use is abandoned, not bypassed.
- Record the credential scope and ask for the minimum permission the task needs.
- Report the platform limit honestly at delivery, especially the time limit.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.
- The sibling skill `homeline` covers a volunteer residential exit on the user's own VPS instead of a free cloud platform. Do not mix the two: cloud-exit needs a free cloud platform, homeline needs the user's VPS.
