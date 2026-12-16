---
name: cf-borrowed-exit
description: "Screen public PROXYIP landing pools for consumer-ISP (residential-looking) candidates and, with the user's own Cloudflare account, deploy a one-shot Pages Worker borrowed-exit door for Cloudflare-fronted targets. Use when the user asks for 借道家宽, CF 借道, PROXYIP 落地池筛选, or a residential-looking exit in a country where VPN Gate / URnetwork supply is zero or thin. Do not use for an owned residential line — that is homeline (VPS + VPN Gate) or home-egress (URnetwork)."
---

# CF borrowed exit — screened landing pool behind your own Pages door

Original playbook. The mechanism concept was learned from @404jsh's
2026-12-15/16 posts and the public pack he linked
(github.com/free-dam-man/cf-borrowed-exit, read 2026-12-16; that repo
carries no LICENSE, so nothing here copies its code or text — the
screening script, whitelist, and verification standard below are this
skill's own). Pool sources, candidate addresses, and deployment values
are operator-private and never ship in this skill.

## What it is, honestly

- A Cloudflare Pages project runs a small Worker (VLESS-over-WebSocket
  style) as the front door. Two variables decide behaviour: the client
  credential (UUID) and `PROXYIP`, which points at one landing host
  drawn from a public pool.
- For a target that is itself behind Cloudflare, the Worker cannot
  dial it directly, so the stream is relayed through the landing host
  (raw TCP to the landing address, routed by TLS SNI). The target sees
  the **landing host's IP** as the exit.
- For a target that is not behind Cloudflare, traffic goes direct /
  WARP. The exit is then **not** residential. This door is not a
  general residential proxy and must never be sold or labelled as one.
- The landing host is a stranger's machine from a public pool. It can
  go offline, rotate, or be replaced without notice. You control the
  door, never the exit.
- Most pool hosts are datacentre machines. Residential-looking exits
  are rare and are *screened out*, never picked by trusting pool
  labels.

## When to use / when to stop

Use when: the user wants a residential-looking exit in a named country
where VPN Gate supply is zero and URnetwork supply is thin or its one
free slot is committed elsewhere; the user has (or will create) their
own Cloudflare account; the use tolerates a borrowed, unstable exit
that only covers Cloudflare-fronted targets.

Stop when: the user needs a fixed IP, guaranteed uptime, anonymity, a
general-purpose (non-CF) residential exit, or a shared/commercial
service; the traffic is sensitive accounts, banking, payments, or
primary credentials (borrowed exits are untrusted relays); the only
way forward is mass-probing third-party addresses at aggressive
rates. Say so plainly and offer homeline / home-egress instead.

## Measured pool reality (2026-12-16, this skill's own screening)

- One public text list measured 7,023 lines / 6,426 unique IPs / 66
  country tags, heavily datacentre countries; per-country DNS pools
  answer with rotating A-record subsets (tens per query), so repeated
  harvesting across sources is how a five-figure pool accumulates.
- **Flag-clear is not residential.** In a metadata sample, ~12–25% of
  candidates were hosting+proxy flag-clear, but their ISPs were still
  mostly small hosting providers that metadata databases do not flag.
  Only a consumer-ISP ASN match counts as a residential candidate.
- Target-country yield is thin: Taiwan, Philippines, and Turkey each
  produced roughly **one** clean consumer-ISP candidate in the
  snapshot screened (a Chunghwa Telecom candidate via a Taiwan DNS
  pool, one Converge ICT candidate, one Superonline candidate), with
  **no hot standby**. Treat every borrowed line as single-point and
  re-screen on failure instead of promising failover.
- Pool tags lie or lag: always count and label by measured geo
  country and ASN, never by the pool's own country tag.

## Workflow

### 1. Private config first

Copy `config.example.json` to a private location outside any repo
(on a VPS: `~/proxyip-screen/config.json` or
`/root/proxyip-screen/config.json`, mode `0600`). Fill in pool sources
the operator supplies — text-list URLs and per-country DNS pool
hostnames from the public PROXYIP ecosystem — plus target countries.
Real sources and candidates stay in that file and in the local
metadata cache, never in chat, screenshots, or a public repo.

### 2. Harvest and metadata-screen (no dialling)

```bash
python3 scripts/screen.py --config /private/path/config.json
python3 scripts/screen.py --config /private/path/config.json --countries TW,PH,TR
```

The script harvests and dedupes candidates, batch-looks-up
geo/ASN/hosting/proxy metadata with a local cache and rate limiting,
and reports per country: geo total, flag-clear count, consumer-ISP
count, consumer-clear candidates (masked). `--reveal` shows full IPs
for local deployment use only. Default run contacts **no** landing IP.

### 3. Maintain the consumer-ISP whitelist

`scripts/screen.py` ships conservative consumer access-ISP keywords
for TW/PH/TR/HK/US/JP/KR/GB/DE/FR/CA/AU/SG. When a target country is
missing or a real residential ISP is missed, add its unambiguous
access-ISP names via config `consumer_keywords` (preferred) or the
built-in table. Never add hosting, cloud, university, or generic
telecom-holding names to make counts look better — a university or
small-hosting exit labelled residential is a false label.

### 4. Optional dial check (explicit, restrained)

Only with `--dial`, only for consumer-clear candidates, sequential,
capped count, fixed interval/timeout in the script. A TLS handshake
with a Cloudflare-fronted SNI proves something answers there; it does
**not** prove the exit classification. Never widen this into a scan
of the whole pool, and run it from a VPS whose IP reputation the
operator can afford, not from a phone or a production trading host.

### 5. Deploy the door once (user's own Cloudflare account)

Prerequisites the operator supplies: a Cloudflare account they own, a
fresh UUID, and one screened `PROXYIP` candidate (pinned IP or pool
hostname). Discipline, learned from observed abuse blocks:

- Decide UUID and PROXYIP **before** the first deployment; set every
  variable in one pass; deploy **once**. Editing a variable and
  redeploying is the exact pattern observed to trigger Cloudflare's
  abuse block on Pages projects (the old version keeps serving, new
  deployments are refused).
- Node addresses use the project's `pages.dev` hostname on port 443,
  not a custom domain: in field testing, custom-domain node addresses
  timed out on a phone on a real network while `pages.dev` connected,
  and server-side tests passed in both cases.
- If a deployment is blocked, stop. Do not burst-create replacement
  projects to work around the block; leave the running version alone
  and let the account owner decide.
- One door per country by default; do not pad a subscription with
  unverified duplicates. Changing country means a new planned
  deployment, not edit-and-redeploy tuning.

### 6. Verify like it matters (fixes the weak upstream check)

A connectivity ping to a non-Cloudflare target (for example a Google
204 endpoint) proves nothing about the borrowed exit, because that
traffic never takes the landing path; and classifying by ISP-name
keywords alone proves nothing either. Verify all of:

1. Through the deployed door, request a **Cloudflare-fronted**
   IP-echo target; record exit IP (masked in any shared output),
   country, city, ASN/ISP.
2. Through the same door, request a **non-Cloudflare** target and
   confirm the exit differs (direct/WARP) — this contrast is the
   evidence the borrowed path is what produced result 1, and it sets
   honest expectations about scope.
3. Check hosting/proxy flags and the consumer-ISP whitelist match for
   the measured ASN. Repeat at least three times; pool exits rotate.
4. Classify plainly: **Residential** only when measured country
   matches, ASN is a consumer access ISP, flags are clear, and the
   CF-fronted test passed repeatedly. **Datacentre** when the ASN is
   hosting/cloud or the hosting flag is set, whatever the geography.
   **Unverified** for everything else — never upgrade wording.
5. Final delivery test is the end client (the user's phone on its
   real network), not a server-side dial. Report measurement time;
   borrowed exits expire silently, so labels carry a date and are
   re-verified, not assumed.

### 7. Operate and retire honestly

- Re-run the metadata screen on a schedule the operator chooses
  (daily is plenty) to notice candidate death; a dead candidate is
  replaced by re-screening and a fresh planned deployment, not by
  redeploy loops.
- Keep a private ledger of candidate, ASN, classification, and
  verification dates (the home-egress ledger idea applies). Mask IPs
  in anything shared.
- If the exit degrades to datacentre or another country, relabel or
  remove the node the same day. Never keep a label verification no
  longer supports.

## Red lines

- Never present a borrowed exit as the user's own residential IP, a
  private home-broadband line, or a general residential proxy.
- Never publish real pool hostnames, candidate/landing IPs, UUIDs,
  project names, or subscription links. Mask exit IPs beyond a broad
  prefix in any shared output.
- No sensitive sessions over borrowed exits: no banking, payments,
  seed phrases, or primary passwords. The landing host is untrusted
  and its provenance is unknown — some residential-looking pool hosts
  may be misconfigured or compromised machines; that uncertainty is
  part of the deal and must be stated to the user.
- Dialling discipline: metadata first, dial only the screened few,
  sequentially and slowly. No pool-wide port scans.
- Only the operator's own Cloudflare account; do not register
  accounts for the user, do not multi-register to dodge abuse blocks
  or free-tier limits, and do not touch unrelated services on the
  screening VPS.
- A country with zero consumer-clear candidates is a real answer.
  Report it, offer to wait and re-harvest or pick another country,
  and never relabel another country's exit as the requested one.

## Related skills

- `homeline` — owned ingress on the user's VPS + VPN Gate volunteers;
  the stable, general-purpose residential-exit path when supply exists.
- `home-egress` — exit verification, drift ledger, URnetwork supply
  and hosted-proxy management; use its checks to corroborate a
  borrowed exit's classification.
- `no-vps` — no-server VPN Gate path for people without a VPS.
