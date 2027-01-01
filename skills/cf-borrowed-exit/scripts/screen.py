#!/usr/bin/env python3
"""Screen public PROXYIP landing pools for consumer-ISP candidates.

Zero-dependency (Python stdlib only). Pool sources come from a private
JSON config supplied by the operator; this file ships no real pool
hostname, list URL, or candidate address.

Default behaviour is metadata-only: harvest candidate IPs from the
configured text lists and DNS pools, look up ASN/geo/hosting/proxy
metadata in batches (cached locally, rate-limited), and report, per
target country, how many candidates actually geolocate there, how many
are flag-clear, and how many sit on a consumer access ISP.

Flag-clear is NOT residential. Small hosting providers are often
unflagged, so a candidate only counts as a residential candidate when
its ISP/org matches the consumer-ISP whitelist for its country.

Candidate IPs are masked in output unless --reveal is passed (local
use only). No landing IP is contacted unless --dial is passed
explicitly; dialling is sequential, slow, and capped.
"""

import argparse
import collections
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.request

# Consumer access ISP keywords per country (substring match against
# "isp org as", case-insensitive). Deliberately conservative: long,
# unambiguous names only. Extend via config "consumer_keywords".
CONSUMER_KEYWORDS = {
    "TW": ["Chunghwa Telecom", "HiNet", "Taiwan Mobile", "FarEasTone",
           "Seednet", "So-net Taiwan", "Kbro", "Asia Pacific Telecom",
           "Taiwan Fixed Network", "China Network Systems"],
    "PH": ["PLDT", "Globe Telecom", "Converge ICT", "Sky Cable",
           "Dito Telecommunity", "Eastern Telecommunications"],
    "TR": ["Superonline", "Turk Telekom", "Türk Telekom", "Turkcell",
           "Vodafone Turkey", "Vodafone Net", "TurkNet", "Kablonet",
           "Turksat"],
    "HK": ["PCCW", "Hong Kong Telecommunications", "Hong Kong Broadband",
           "HKBN", "SmarTone", "China Mobile Hong Kong", "Hutchison"],
    # US: bare "AT&T"/"Verizon" also match their business divisions
    # (AT&T Enterprises, Verizon Business) — consumer brands only.
    "US": ["Comcast", "Xfinity", "Charter Communications", "Spectrum",
           "Cox Communications", "AT&T Internet", "AT&T U-verse",
           "Verizon Fios", "Verizon Online", "Frontier Communications",
           "CenturyLink", "Optimum", "Cablevision", "Wave Broadband", "RCN"],
    "JP": ["NTT Communications", "NTT PC Communications", "SoftBank",
           "BBIX", "KDDI", "OCN", "So-net", "Nuro", "Asahi Net"],
    "KR": ["Korea Telecom", "SK Broadband", "LG Uplus", "LG U+"],
    "GB": ["British Telecommunications", "BT Broadband", "EE Limited",
           "Virgin Media", "Sky Broadband", "TalkTalk", "Hyperoptic",
           "Andrews & Arnold"],
    "DE": ["Deutsche Telekom", "Vodafone GmbH", "Vodafone Deutschland",
           "Telefonica Germany", "O2 Germany", "1&1 Versatel", "NetCologne"],
    "NL": ["Vodafone Ziggo", "Vodafone Libertel", "Ziggo", "KPN",
           "XS4ALL", "Odido", "T-Mobile Netherlands"],
    "FR": ["Orange France", "Free SAS", "SFR", "Bouygues Telecom"],
    "CA": ["Rogers Communications", "Bell Canada", "Telus", "Shaw Communications"],
    "AU": ["Telstra", "Optus", "TPG Telecom", "Aussie Broadband"],
    "SG": ["Singtel", "Singapore Telecommunications", "StarHub", "M1 Limited"],
}

LIST_LINE = re.compile(r"^(\d{1,3}(?:\.\d{1,3}){3})(?::(\d{1,5}))?(?:#([A-Z]{2}))?\s*$")

# Dial discipline: hard caps, not operator-tunable upward.
DIAL_MAX_TARGETS = 20
DIAL_INTERVAL_SECONDS = 2.0
DIAL_TIMEOUT_SECONDS = 5.0


def parse_list(text):
    """Parse pool text-list lines -> {ip: (port, tag_country_or_None)}."""
    out = {}
    for line in text.splitlines():
        m = LIST_LINE.match(line.strip())
        if m:
            out[m.group(1)] = (int(m.group(2) or 443), m.group(3))
    return out


def mask_ip(ip):
    parts = ip.split(".")
    if len(parts) == 4:
        return parts[0] + ".*.*.*"
    return "*"


def is_consumer(meta, extra_keywords=None):
    """True when the metadata ISP/org matches the country's consumer list."""
    cc = meta.get("countryCode") or ""
    keywords = list(CONSUMER_KEYWORDS.get(cc, []))
    if extra_keywords:
        keywords += list(extra_keywords.get(cc, []))
    haystack = " ".join(str(meta.get(k, "")) for k in ("isp", "org", "as")).lower()
    return any(k.lower() in haystack for k in keywords)


def flag_clear(meta):
    return not meta.get("hosting") and not meta.get("proxy")


def classify(meta, extra_keywords=None):
    """Residential candidate / Datacentre-or-unknown / Unverified."""
    if not meta or not meta.get("countryCode"):
        return "Unverified"
    if is_consumer(meta, extra_keywords) and flag_clear(meta):
        return "Residential-candidate"
    if meta.get("hosting"):
        return "Datacentre"
    return "Unverified"


def summarize(candidates, metadata, countries, extra_keywords=None):
    """candidates: {ip: (port, tag)}; metadata: {ip: meta dict}.

    Returns {cc: {geo_total, flag_clear, consumer, consumer_clear,
    clear_isps, consumer_detail}} counting by measured geo country,
    never by the pool's own tag.
    """
    report = {}
    for cc in countries:
        rows = [metadata[ip] for ip in candidates
                if metadata.get(ip, {}).get("countryCode") == cc]
        clear = [r for r in rows if flag_clear(r)]
        consumer = [r for r in rows if is_consumer(r, extra_keywords)]
        consumer_clear = [r for r in consumer if flag_clear(r)]
        report[cc] = {
            "geo_total": len(rows),
            "flag_clear": len(clear),
            "consumer": len(consumer),
            "consumer_clear": len(consumer_clear),
            "clear_isps": collections.Counter(r.get("isp") for r in clear).most_common(10),
            "consumer_detail": collections.Counter(
                (r.get("isp"), r.get("as"), bool(r.get("hosting")), bool(r.get("proxy")))
                for r in consumer).most_common(15),
        }
    return report


def harvest_lists(urls, fetch=None):
    fetch = fetch or _fetch_text
    merged = {}
    for url in urls:
        merged.update(parse_list(fetch(url)))
    return merged


def harvest_dns(pools, resolve=None):
    """pools: [{host, queries}]. DNS answers rotate; repeat to widen."""
    resolve = resolve or _resolve
    merged = {}
    for pool in pools:
        for _ in range(int(pool.get("queries", 1))):
            for ip in resolve(pool["host"]):
                merged.setdefault(ip, (443, pool.get("country_hint")))
    return merged


def _fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "ignore")


def _resolve(host):
    infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    return sorted({info[4][0] for info in infos})


def load_cache(path):
    if path and os.path.exists(path):
        with open(path) as fh:
            return json.load(fh)
    return {}


def save_cache(path, cache):
    if not path:
        return
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(cache, fh)
    os.replace(tmp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def fetch_metadata(ips, cache, batch_post=None, sleep=time.sleep,
                   batch_size=100, interval=4.5):
    """Batch metadata lookup with cache + rate limit. Returns cache."""
    batch_post = batch_post or _ip_api_batch
    todo = [ip for ip in ips if ip not in cache]
    for i in range(0, len(todo), batch_size):
        chunk = todo[i:i + batch_size]
        for meta in batch_post(chunk):
            if meta.get("query"):
                cache[meta["query"]] = meta
        if i + batch_size < len(todo):
            sleep(interval)
    return cache


def _ip_api_batch(chunk):
    body = json.dumps([
        {"query": ip,
         "fields": "query,countryCode,city,isp,org,as,hosting,proxy,mobile"}
        for ip in chunk]).encode()
    req = urllib.request.Request(
        "http://ip-api.com/batch", data=body,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def dial_candidate(ip, port, sni, timeout=DIAL_TIMEOUT_SECONDS):
    """One TLS handshake to a landing candidate with a CF-fronted SNI.

    Proves only that something answers TLS for that SNI on that
    address. Exit classification still needs the deployed-door test
    described in SKILL.md. Sequential and slow by design.
    """
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    started = time.time()
    try:
        with socket.create_connection((ip, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=sni) as tls:
                return {"ok": True, "tls": tls.version(),
                        "seconds": round(time.time() - started, 2)}
    except Exception as exc:  # noqa: BLE001 - report class, not traceback
        return {"ok": False, "error": type(exc).__name__,
                "seconds": round(time.time() - started, 2)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", required=True,
                    help="private JSON config: list_urls, dns_pools, targets")
    ap.add_argument("--countries", help="comma list, overrides config targets")
    ap.add_argument("--cache", help="metadata cache file (default: config cache_file)")
    ap.add_argument("--offline", action="store_true",
                    help="use cache only; do not fetch lists or metadata")
    ap.add_argument("--reveal", action="store_true",
                    help="show full candidate IPs (local use only, never publish)")
    ap.add_argument("--dial", action="store_true",
                    help="explicitly enable slow TLS SNI dialling of candidates")
    ap.add_argument("--dial-sni", default="www.cloudflare.com",
                    help="Cloudflare-fronted SNI used for --dial")
    ap.add_argument("--json", action="store_true", dest="as_json")
    args = ap.parse_args(argv)

    with open(args.config) as fh:
        config = json.load(fh)
    countries = (args.countries.split(",") if args.countries
                 else config.get("targets", []))
    countries = [c.strip().upper() for c in countries if c.strip()]
    if not countries:
        ap.error("no target countries: set config targets or --countries")
    cache_path = args.cache or config.get("cache_file")
    cache = load_cache(cache_path)
    extra = config.get("consumer_keywords")

    candidates = {}
    if not args.offline:
        candidates.update(harvest_lists(config.get("list_urls", [])))
        candidates.update(harvest_dns(config.get("dns_pools", [])))
        fetch_metadata(list(candidates), cache)
        save_cache(cache_path, cache)
    else:
        candidates = {ip: (443, None) for ip in cache}

    report = summarize(candidates, cache, countries, extra)

    # Consumer-clear candidate list per country (masked by default).
    cand_list = {}
    for cc in countries:
        rows = []
        for ip, (port, _tag) in sorted(candidates.items()):
            meta = cache.get(ip, {})
            if meta.get("countryCode") == cc and classify(meta, extra) == "Residential-candidate":
                rows.append({"ip": ip if args.reveal else mask_ip(ip),
                             "port": port, "isp": meta.get("isp"),
                             "as": meta.get("as"), "city": meta.get("city")})
        cand_list[cc] = rows

    dial_results = {}
    if args.dial:
        targets = []
        for cc in countries:
            for ip, (port, _tag) in sorted(candidates.items()):
                meta = cache.get(ip, {})
                if meta.get("countryCode") == cc and classify(meta, extra) == "Residential-candidate":
                    targets.append((cc, ip, port))
        for cc, ip, port in targets[:DIAL_MAX_TARGETS]:
            result = dial_candidate(ip, port, args.dial_sni)
            dial_results[ip if args.reveal else mask_ip(ip)] = {"country": cc, **result}
            time.sleep(DIAL_INTERVAL_SECONDS)

    if args.as_json:
        print(json.dumps({"pool_size": len(candidates), "report": report,
                          "candidates": cand_list, "dial": dial_results},
                         ensure_ascii=False, indent=2))
    else:
        print(f"pool candidates: {len(candidates)}")
        for cc in countries:
            r = report[cc]
            print(f"\n{cc}: geo-total={r['geo_total']} flag-clear={r['flag_clear']} "
                  f"consumer-ISP={r['consumer']} consumer-clear={r['consumer_clear']}")
            for isp, asn, hosting, proxy in [d[0] for d in r["consumer_detail"]]:
                print(f"  consumer: {isp} | {asn} | hosting={hosting} proxy={proxy}")
            for row in cand_list[cc]:
                print(f"  candidate: {row['ip']}:{row['port']} {row['isp']} ({row['city']})")
        if dial_results:
            print("\ndial results (TLS SNI only, not exit proof):")
            for ip, res in dial_results.items():
                print(f"  {ip} {res}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
