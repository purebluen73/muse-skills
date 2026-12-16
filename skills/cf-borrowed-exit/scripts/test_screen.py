#!/usr/bin/env python3
"""Offline unit tests for screen.py. No network: all fetchers injected."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screen  # noqa: E402


def meta(cc, isp, asn="AS0 Example", hosting=False, proxy=False):
    return {"countryCode": cc, "isp": isp, "org": isp, "as": asn,
            "hosting": hosting, "proxy": proxy, "city": "Testville"}


class ParseListTest(unittest.TestCase):
    def test_lines(self):
        text = "203.0.113.1:443#TW\n203.0.113.2#PH\n203.0.113.3:8443\njunk\n\n"
        parsed = screen.parse_list(text)
        self.assertEqual(parsed["203.0.113.1"], (443, "TW"))
        self.assertEqual(parsed["203.0.113.2"], (443, "PH"))
        self.assertEqual(parsed["203.0.113.3"], (8443, None))
        self.assertEqual(len(parsed), 3)

    def test_dedup_last_wins(self):
        parsed = screen.parse_list("203.0.113.1:443#TW\n203.0.113.1:8443#TW\n")
        self.assertEqual(len(parsed), 1)


class MaskTest(unittest.TestCase):
    def test_mask(self):
        self.assertEqual(screen.mask_ip("203.0.113.9"), "203.*.*.*")
        self.assertEqual(screen.mask_ip("not-an-ip"), "*")


class ConsumerTest(unittest.TestCase):
    def test_consumer_match(self):
        self.assertTrue(screen.is_consumer(meta("TW", "Chunghwa Telecom Co., Ltd.")))
        self.assertTrue(screen.is_consumer(meta("PH", "Cable Internet",
                                                "AS17639 Converge ICT Solutions Inc.")))
        self.assertTrue(screen.is_consumer(meta("TR", "Superonline Iletisim Hizmetleri A.S.")))

    def test_hosting_not_consumer(self):
        self.assertFalse(screen.is_consumer(meta("TW", "ByteVirt LLC")))
        self.assertFalse(screen.is_consumer(meta("DE", "Hetzner Online GmbH")))

    def test_wrong_country_whitelist_not_applied(self):
        # A TW consumer name geolocating to DE must not count for DE.
        self.assertFalse(screen.is_consumer(meta("DE", "Chunghwa Telecom")))

    def test_extra_keywords(self):
        m = meta("TW", "Example Broadband")
        self.assertFalse(screen.is_consumer(m))
        self.assertTrue(screen.is_consumer(m, {"TW": ["Example Broadband"]}))


class ClassifyTest(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(screen.classify(meta("TW", "Chunghwa Telecom")),
                         "Residential-candidate")
        self.assertEqual(screen.classify(meta("TW", "Chunghwa Telecom", hosting=True)),
                         "Datacentre")
        self.assertEqual(screen.classify(meta("TW", "ByteVirt LLC")), "Unverified")
        self.assertEqual(screen.classify({}), "Unverified")
        self.assertEqual(screen.classify(None), "Unverified")


class SummarizeTest(unittest.TestCase):
    def test_counts_by_geo_not_tag(self):
        candidates = {"203.0.113.1": (443, "TW"),   # actually geo DE
                      "203.0.113.2": (443, "TW"),
                      "203.0.113.3": (443, "PH")}
        metadata = {"203.0.113.1": meta("DE", "Hetzner Online GmbH", hosting=True),
                    "203.0.113.2": meta("TW", "Chunghwa Telecom"),
                    "203.0.113.3": meta("PH", "Cable Internet",
                                         "AS17639 Converge ICT Solutions Inc.")}
        report = screen.summarize(candidates, metadata, ["TW", "PH", "TR"])
        self.assertEqual(report["TW"]["geo_total"], 1)
        self.assertEqual(report["TW"]["consumer_clear"], 1)
        self.assertEqual(report["PH"]["consumer_clear"], 1)
        self.assertEqual(report["TR"]["geo_total"], 0)


class HarvestTest(unittest.TestCase):
    def test_harvest_lists_injected(self):
        merged = screen.harvest_lists(
            ["https://example.invalid/a.txt"],
            fetch=lambda url: "203.0.113.1:443#TW\n")
        self.assertIn("203.0.113.1", merged)

    def test_harvest_dns_injected_rotating(self):
        answers = iter([["203.0.113.1"], ["203.0.113.2"], ["203.0.113.1"]])
        merged = screen.harvest_dns(
            [{"host": "pool.example.invalid", "queries": 3, "country_hint": "TW"}],
            resolve=lambda host: next(answers))
        self.assertEqual(sorted(merged), ["203.0.113.1", "203.0.113.2"])


class MetadataTest(unittest.TestCase):
    def test_batch_cache_and_rate_limit(self):
        calls, sleeps = [], []

        def fake_batch(chunk):
            calls.append(list(chunk))
            return [{"query": ip, "countryCode": "TW"} for ip in chunk]

        cache = {"203.0.113.0": {"query": "203.0.113.0", "countryCode": "TW"}}
        ips = ["203.0.113.0"] + [f"203.0.113.{i}" for i in range(1, 151)]
        screen.fetch_metadata(ips, cache, batch_post=fake_batch,
                              sleep=sleeps.append)
        self.assertEqual(len(cache), 151)
        self.assertEqual([len(c) for c in calls], [100, 50])
        self.assertEqual(sleeps, [4.5])  # one pause between two batches


if __name__ == "__main__":
    unittest.main(verbosity=2)
