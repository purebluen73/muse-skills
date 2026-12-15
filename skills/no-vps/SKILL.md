---
name: no-vps
description: "Use a volunteer residential (home broadband) exit with no VPS and no subscription: pick a VPN Gate volunteer node for the requested country from the official list, decode its Base64 OpenVPN profile into an .ovpn file, import it into the phone/computer OpenVPN client, connect directly to the volunteer, then measure the real exit and swap to a backup on mismatch. Use when the user has no VPS, says no-vps / 无 VPS 家宽 / 没有 VPS 想用家宽, or asks for a home-broadband exit without a server. If the user has a VPS, use homeline instead."
---

# No-VPS — volunteer home broadband without a server

## Source of truth

- Upstream repo: https://github.com/free-dam-man/no-vps-public-node-skill (MIT)
- Read the upstream `SKILL.md` fresh from that repo before you act. This skill is an original playbook and guardrail summary, not a copy of the upstream text. The upstream repo is documentation only — no code.
- Honest status, stated by the upstream author: the no-VPS path (connecting, screening, switching without a server) was **not actually tested end to end**. Treat it as a procedure to verify live, not a finished product. Say so to the user before starting.

## When to use

- The user has no VPS and no subscription nodes, and wants a residential-looking exit in a named country on their phone or computer.
- The user accepts that the exit IP will change, volunteers will drop, and some countries may have zero candidates on a given day.

## When not to use

- The user has a VPS. Use `homeline` instead: a VPS ingress with sticky primary plus hot-standby is far more stable than a phone connecting straight to a volunteer.
- The user wants a fixed IP, guaranteed uptime, anonymity, or a shared/commercial service. Say so plainly and stop.
- The requested country has zero usable candidates in the official list. That is a real answer: report it, offer to wait or pick another country, never substitute another country's exit and label it as the requested one.

## Two wrong turns to correct first

These are field-tested failures, recorded 2026-12-13/15. If the user (or another agent) is heading down either path, stop and explain before doing anything else:

1. **A URnetwork export QR code does not work in a phone proxy client.** URnetwork hosted proxies export as HTTPS/HTTP proxy URIs. Importing that QR into Shadowrocket (or similar) and connecting from the phone times out: the phone has to reach the URnetwork entry on a non-standard port directly, and that path is frequently unreachable or extremely slow from phone networks, on top of volunteer instability. URnetwork exits only become phone-usable when chained behind a VPS ingress (the homeline pattern). Do not generate a URnetwork QR for direct phone use and present it as a working node.
2. **A cloud computer cannot be the homeline ingress.** An agent's cloud machine can dial out (reach URnetwork, verify exits) but has no fixed public IP, no open inbound port, a rotating egress address, and gets replaced on updates — a phone has no stable address to connect to, and long-running gateway/standby/heal services cannot live there. The ingress must be a machine with a fixed public address that stays online: in practice, the user's own VPS.

## How it works, in one paragraph

There is no server and no subscription. The official VPN Gate list at https://www.vpngate.net/api/iphone/ carries, for each volunteer node, a Base64-encoded OpenVPN profile. Decode the profile for a chosen candidate into an `.ovpn` file and import it into the OpenVPN client on the phone or computer; the device then connects directly to that volunteer, and sites see the volunteer's home-broadband IP. Because there is no ingress, no sticky gateway and no hot-standby, stability is exactly the volunteer's stability: when the node drops or the exit is wrong, you import the next backup profile by hand.

## Procedure

1. Ask first: which country, and phone or computer. Do not guess either.
2. Fetch the official VPN Gate list (https://www.vpngate.net/api/iphone/) and report real supply for the requested country before promising anything: how many rows, how many usable TCP candidates. Supply reality, measured repeatedly in Dec 2026: Japan and Korea usually have candidates, the US is sparse (sometimes a single candidate), and UK / Hong Kong / Taiwan / Philippines have repeatedly measured zero. A zero is a final answer for that day, not a problem to work around.
3. Pick candidates for the requested country, preferring lower ping, and prepare 2–3 backup profiles, not just one — the first pick may not connect.
4. Decode each candidate's Base64 OpenVPN profile into an `.ovpn` file. Before handing it to the user, audit it: if the `home-egress` skill is installed, run its `ovpn-audit` on the profile and deliver the filtered copy; otherwise check by eye for unexpected directives (script hooks, management interface, pushed routes/DNS beyond the tunnel) and refuse profiles that carry them. Volunteer profiles are untrusted input.
5. The user imports the `.ovpn` into their OpenVPN client (e.g. OpenVPN Connect) and connects. You cannot connect for them from a cloud machine and claim the phone path works — the device itself is the test.
6. Measure the real exit after connecting: country, city, ISP/ASN, hosting flag (and a purity/risk check if the user cares). A list label is only a hint. If the measured country differs from the requested one, or the exit is flagged hosting, discard that profile and move to the next backup. Never relabel a wrong-country exit as the requested country.
7. Deliver honestly: which profile worked, the measured exit with measurement time, the backups in order, and the limits below. If every candidate fails, report the failure class — zero supply, all connection failures, all wrong-country — instead of retrying blindly.

## Limits to state plainly

- The upstream author did not test this path end to end; connection, screening and switching are verified live by you and the user, or not at all.
- No sticky line, no hot-standby, no auto-heal: a volunteer dropping means the user manually switches to a backup profile.
- Exit IPs rotate and volunteers disappear; a working profile today may be dead tomorrow. Only a wrong country or an unreachable node is a fault — an IP change alone is normal.
- Volunteer exits are untrusted relays. Never route banking, payments, seed phrases, or primary passwords over them, and say so.
- This is a downgrade path for people without a server. If the user later gets a VPS, move them to `homeline` (VPN Gate and URnetwork exits chained behind one ingress, one subscription) and retire the manual .ovpn rotation.

## Safety red lines

- Candidates come only from the official VPN Gate API. Do not use third-party node lists or score files.
- Never ask for, type, or store the user's passwords or account credentials. This path needs no account and no registration anywhere.
- Do not register accounts, open paid services, or multi-register anything to get around a free-tier limit (including URnetwork's one hosted-proxy slot).
- Decoded `.ovpn` files go only to the user. Do not commit them to a repo or post them publicly.
- If a platform's terms plainly forbid this use, or the user's stated use is abusive, surface it once and do not proceed on "just do it anyway".

## Related skills

- `homeline` — the VPS version: sticky primary, hot-standby pool, one ingress, one subscription. Prefer it whenever a VPS exists.
- `home-egress` — `ovpn-audit` for profile safety checks, `check-ip` for exit verification, URnetwork management (which needs a VPS ingress to be phone-usable, per the correction above).
- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.
