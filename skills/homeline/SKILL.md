---
name: homeline
description: "Build a volunteer residential (home broadband) exit on the user's own VPS from VPN Gate volunteer nodes: one existing ingress, one public port, one multi-country subscription, with per-country Docker sticky primary plus Mihomo OpenVPN hot-standby, post-connect geo verification, and measured delivery. Use when the user asks for homeline, 家宽, 志愿者家宽, residential exit, or to deploy / fix / verify a homeline line. Do not use for a free cloud sandbox node — that is cloud-exit."
---

# Homeline — volunteer residential exit on your own VPS

## Source of truth

- Upstream repo: https://github.com/free-dam-man/homeline-residential-exit-skill
- Read the upstream `SKILL.md` and `docs/MAIN-PATH-HUB.md` fresh from that repo before you build anything. This skill is a playbook and guardrail summary, not a copy of the upstream templates. Do not paste upstream scripts or configs into chat, memory, or another repo. When you need a template, fetch it from upstream at build time and read it there.
- Upstream status, recorded 2026-12-11: the recommended main path is documented, the refresh-pool template is a scrubbed rewrite that was not reproduced end-to-end in a clean environment. Always dry-run it first and report what the dry run actually showed before you enable it.

## When to use

- The user wants a residential-looking exit in a named country, on a VPS they already own, and accepts that the exit IP will change and nodes will die.
- The user asks to add a country, fix a line whose exit country is wrong, check why a line leaks the VPS IP, or verify a homeline line end to end.
- The user says "homeline", "家宽", or names the upstream repo.

## When not to use

- No VPS, or the user wants a fixed IP, a guaranteed uptime, anonymity, or a shared / commercial service. Say so plainly and stop.
- The target VPS has no usable TUN device. That is a hard stop: report it and do not try to work around it.
- A platform's terms plainly forbid this use, or the user's stated use is abusive. Surface it once and do not proceed on "just do it anyway".

## What it is, in one paragraph

The phone or computer connects to one ingress the user already runs, on one public port. That ingress routes by per-country user to a loopback channel for that country. Each country has a sticky Docker gateway as its primary line and a Mihomo OpenVPN hot-standby pool behind it, with faster drop detection than the old layout. Those channels connect out through VPN Gate volunteer nodes, so the site sees the volunteer node's IP in that country. One subscription holds all countries, with display names in the form of the country's home-broadband label. The old layout — one public port and one standalone ingress per country — is legacy, kept in upstream for reference and for the sticky-gateway steps, not for new client delivery.

## Recommended main path (conceptual — details live upstream)

1. Access without a password. Generate a dedicated key on your own machine, give the user one paste command for their VPS terminal, and ask back only for the printed IP and username. Never ask for, type, or store the user's password. If the user cannot use a terminal, drive the provider's web console with the user logging in themselves. Give the revoke step at delivery.
2. Read-only scan first. Run the upstream scan script, change nothing, and read every section: system, memory, TUN, Docker, listening ports, existing services and panels, firewall, VPN Gate reachability.
3. Show one compact plan with defaults, built from the scan. Countries default to Japan, Korea, US, UK and Hong Kong; the ingress defaults to an existing one; one public port; one subscription. The user may change any numbered item or just say continue. Only three things must stop and wait: no TUN, a change to an existing service or config, or a destructive action.
4. Build per country: sticky Docker gateway first, then the Mihomo hot-standby pool, then the relay on the existing ingress. Back up the ingress first, append only, never delete or alter existing users or rules, and confirm the existing nodes still work after reload.
5. Candidate discipline: fetch candidates from the official VPN Gate API, prefer lower handshake latency, skip the operator's own SoftEther space by default, and never depend on third-party score files that have been seen returning 404.
6. Post-connect geo gate, mandatory. A pool label is only a hint. After a candidate connects, measure the exit through that tunnel: reject it and blacklist it on a country mismatch, and reject it when the lookup marks it as hosting. Never relabel a wrong-country exit as the requested country.
7. Verify through the public ingress, per country, with repeated connectivity checks, then exit country, city, ISP / ASN and hosting flag, plus one real-client check from outside the VPS. Report sparse standby honestly.
8. Deliver one subscription with all countries and its QR code, the measured exit per country with the measurement time, what went wrong and how it was fixed, and where things live on the VPS. Secrets go only to the user, never into a public place, a screenshot, or a repo.

## Country honesty

- The user picks the country; you find nodes for it and measure the real exit. If the measured country differs, or the exit is a datacenter, report requested versus measured and wait for the user's choice: accept the actual exit, try the next node, or change country. Never silently substitute another country.
- Call VPN Gate exits "volunteer home broadband", not formal residential broadband and not high-purity for all five countries. On the 2026-12-11 field notes, US and UK looked cleanest on one checker while Japan, Korea and Hong Kong were often flagged as proxy. UK and Hong Kong hot-standby is often sparse — Hong Kong had one standby and the UK had none that day. Failover timing was not measured. Say all of that when it matters, in your own words, from the upstream field notes you just read.
- A country with no usable nodes at scan time is a real answer. Report it, offer to wait or pick another country, and never fabricate a working line.

## Legacy path, in brief

One gateway container per country (OpenVPN plus a loopback SOCKS, kill switch, minute watchdog), node picked by scanning candidates one at a time, plus a standalone ingress per country. Use its gateway steps for the sticky primary and for troubleshooting. Do not present its per-country public ports as the recommended delivery. An experimental upstream-runtime route exists in upstream docs; it did not pass exit traffic in its only field test, so treat it as unproven unless the user explicitly asks to try it.

## Patrol and self-healing

- The gateway watchdog is always on: it watches the tunnel and restarts on a dead data plane, and the kill switch means a dead tunnel yields no traffic, never the VPS IP.
- The optional patrol is the user's choice. If it runs, it probes per line, measures country and ISP, counts consecutive failures, heals by the least invasive action that matches the failure, and writes a status file. An armed timer is not proof — read the patrol log after its first run.
- Tell the user plainly that the exit IP changing is normal, not a fault. Only the country being wrong, or the line being unreachable, is a fault.

## Safety red lines

- Never touch an existing panel, service, container, config, database, port or firewall rule. New lines use only new names, ports and directories, proven free in the scan.
- Never modify, restart, or rely on a panel's own ingress or binary.
- Secrets — keys, UUIDs, SOCKS credentials, full links, QR images, subscription addresses — live only on the VPS in restricted files and go only to the user in session. If you ever find a real value in a skill file, stop and remove it before sharing further.
- Only free components. Do not open a paid service or register an account for the user.
- Small-memory VPS: add swap only as a new file, scan one candidate at a time, and cap gateway memory as upstream documents. Never run parallel full rescans on a small box.
- Cloud DNS trap, from upstream field notes: containers must not inherit a cloud metadata resolver that dies once the tunnel takes the default route. Follow the upstream resolver guidance when you build the containers.
- If the build fails, report the failure class — no nodes, all auth failures, TUN problem, list source unreachable — instead of retrying blindly.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.
- The sibling skill `cloud-exit` covers a free cloud sandbox node instead of a VPS homeline line. Do not mix the two: homeline needs the user's VPS, cloud-exit needs a free cloud platform.
