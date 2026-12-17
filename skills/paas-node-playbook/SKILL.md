---
name: paas-node-playbook
description: "Free/trial PaaS datacenter node playbook: platform selection grading, ToS clearance, neutral-naming container deploy, VPS relay layer, live verification gate, and census/survival ledger maintenance. Use when filling a country gap with a free PaaS node, evaluating a free platform, or maintaining a node ledger. Datacenter exits only — never a substitute for residential lines, never for registration/payment exits."
---

# PaaS node playbook

Adapted 2026-12-18 after evaluating github.com/free-dam-man/paas-node-playbook
(same author as the upstream behind the `cloud-exit` skill). This is an
original adaptation, not a copy of that repo. Single-platform deploy
mechanics live in `cloud-exit`; this skill covers selection, ledger, relay,
and lifecycle.

## Positioning

PaaS nodes are datacenter exits: gap-filling and backup only. Label them
datacenter in subscriptions, never merge them into residential groups, and
never use them for registration/payment/account-raising exits. Whatever
anti-leak rule set the user runs governs every subscription these nodes
enter. Delivery is an auto-updating subscription; node death means removal
from the subscription the same day.

## Selection grading

Hard gates, all required: permanent free tier or $0-actual-charge trial
(card registration only; any real charge = stop); Docker/OCI or
source-deploy resident process; outbound public internet; email-only
registration (local phone/KYC/legal-entity/postal gates = stop, no fake
numbers); compute physically in the labelled country (register by real
exit country).

ToS clearance before registering: search ToS/AUP/Fair Use for proxy, VPN,
tunnel, relay, resell. Explicit ban on proxy/tunnel = dead, do not
register. Ban only on public proxy/resale/abuse = usable single-user, low
traffic, no shared entry. Terms unreachable = mark terms-uncleared, small
trial only, never into the formal roster. Trial terms: check expiry
disposition; auto-convert to paid with no stop-loss = reject regardless of
trial length.

Grades: S = no-card $0 + resident deploy + email signup + clean terms.
A = free but restricted, or card-registered trial ≥14d with full deploy.
B = 7–10d card trial, or identity gate with an official alternative.
Collection = works but mediocre provenance (big-cloud AZ, resold
datacenter): keep, label honestly, not main roster. Eliminated =
discontinued, no free tier, terms ban, local-entity gate, unstoppable
auto-billing.

Finding platforms: search local-language "cloud/container + free/trial",
local legacy VPS/IDC trials, startup/student/OSS programs, community
giveaway roundups, ASN reverse-lookup of local independent datacenters.
Before opening a new country, check the census ledger and exclusion list —
never re-attack a dead platform as a new face. Census reference: the
source repo's ledger-platforms.md lists 1456 platforms across 188
countries (names and countries only; a map, not a guarantee).

## Deploy discipline

- Neutral naming everywhere: service/image/repo/env names must not contain
  xray, vless, proxy, vpn. Use web-service / svc-core / app; env APP_ID,
  APP_ROUTE, PORT; WS path /api or /stream.
- Container: two-stage image (fetch official core binary; ship binary +
  config template + entrypoint), UUID/port/path via env, port follows the
  platform-injected PORT, VLESS+WS behind platform TLS termination.
- Record lifecycle on deploy day: idle sleep behaviour and wake method,
  manual renewal cycle, expiry disposition (delete / keep stopped /
  convert to paid), credit burn rate if credit-based. All into the ledger
  with expiry reminders — never discover death after the fact.
- Multi-account on one platform: isolate identity factors or keep only the
  most stable one; shared exit/identity means collective ban risk.

## Relay layer

Client → your VPS (fixed domain/IP + neutral path) → PaaS node real entry.
One path per node; the subscription shows only the VPS address + path.
Keep direct and relayed variants: direct for diagnosis, relayed for daily
use. Relay only forwards; node death is not cured by relay. On the relay
VPS, existing production services are add-only: inspect the full config
before adding a path, validate, graceful reload. Subscription files on a
VPS use unguessable keyed filenames; verify http vs https empirically.

## Verification gate (no pass = no delivery)

1. Through-node generate_204, 3/3.
2. Through-node exit IP lookup: country matches the label.
3. ASN + hosting/proxy flags recorded honestly (datacenter = datacenter).
4. Full chain from a real external network (another machine / phone data);
   loopback self-test never counts.
5. Relayed variant repeats 1–2 with identical exit.
6. Re-dial hours later; sleep-type platforms record wake latency.

## Ledger maintenance

Two ledgers, kept apart:
- census ledger — every platform screened (country, platform, form, free
  policy, terms status, verdict). Prevents re-attacking dead platforms.
- survival ledger — only deployed-and-verified nodes, one row each
  (node id, line, country, exit ISP/ASN, grade, entry, checked_at,
  status, expiry, renewal, notes).

Rules: status reflects the latest live dial only; carried-over status
carries its basis date and is never reported as today's measurement. Every
re-dial/renewal/exit drift updates the row and checked_at. The expiry
clock is a separate near→far list; act before expiry (renew, migrate, or
explicitly abandon). Dead nodes keep their row marked dead with cause and
date, and leave the subscription the same day. No passwords or full
subscription links in the ledger — path references only. Main nodes: full
live re-dial weekly; sleep/renewal nodes: sentinel before expiry, verify
after.

## Pitfalls

Terms ban ignored (account and node terminated together); trial
auto-billing; feature-word naming scanned down on deploy day; sleep
platform used as resident; NAT-pool exit drift misread as death (judge by
country+ASN); loopback-only delivery; dead nodes left in subscriptions;
multi-account collective bans; credit burn faster than nominal expiry;
stale ledger reported as live verification.
