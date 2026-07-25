import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gates import (
    decide_hub_pages,
    decide_leaf_pages,
    shard_sitemap,
    MIN_HUB_INVENTORY,
    THIN_CONTENT_FLOOR,
)
from generate import TODAY, generate_listings


class GateTests(unittest.TestCase):
    def setUp(self):
        self.listings = generate_listings()
        self.leaf_decisions = decide_leaf_pages(self.listings, as_of=TODAY)

    def test_thin_content_is_excluded(self):
        thin = [d for d in self.leaf_decisions if d.reason == "thin_content"]
        self.assertGreater(len(thin), 0, "the synthetic set includes thin stubs on purpose")
        for d in thin:
            self.assertLess(len(d.listing.body.strip()), THIN_CONTENT_FLOOR)
            self.assertFalse(d.indexable)
            self.assertIsNone(d.structured_data)

    def test_expired_listings_are_excluded(self):
        expired = [d for d in self.leaf_decisions if d.reason == "expired"]
        self.assertGreater(len(expired), 0, "the synthetic set includes expired listings on purpose")
        for d in expired:
            self.assertFalse(d.indexable)

    def test_duplicate_bodies_collapse_to_one_canonical(self):
        duplicates = [d for d in self.leaf_decisions if d.listing.role == "Data Engineer"
                      and d.listing.city == "Riverton" and "Ref #shared" in d.listing.body]
        self.assertEqual(len(duplicates), 3, "the synthetic set plants exactly 3 duplicate-body listings")
        canonical = [d for d in duplicates if d.indexable]
        non_canonical = [d for d in duplicates if not d.indexable]
        self.assertEqual(len(canonical), 1, "exactly one of the duplicates should be indexable")
        self.assertEqual(len(non_canonical), 2)
        for d in non_canonical:
            self.assertEqual(d.reason, "duplicate")
            self.assertEqual(d.canonical_id, canonical[0].listing.id)

    def test_canonical_never_points_at_an_expired_listing(self):
        # Only "duplicate" and "ok" decisions get a canonical_id derived from
        # the live-only lookup — an expired listing's own record trivially
        # self-references, which is not the invariant under test here.
        for d in self.leaf_decisions:
            if d.reason not in ("duplicate", "ok"):
                continue
            canonical_decision = next(
                dd for dd in self.leaf_decisions if dd.listing.id == d.canonical_id
            )
            self.assertNotEqual(canonical_decision.reason, "expired")

    def test_indexable_leaf_carries_jobposting(self):
        for d in self.leaf_decisions:
            if d.indexable:
                self.assertEqual(d.structured_data, "JobPosting")
            else:
                self.assertIsNone(d.structured_data)

    def test_hub_minimum_inventory_gate(self):
        hubs = decide_hub_pages(self.listings, as_of=TODAY)
        self.assertGreater(len(hubs), 0)
        for hub in hubs:
            if hub.indexable:
                self.assertGreaterEqual(hub.live_count, MIN_HUB_INVENTORY)
            else:
                self.assertLess(hub.live_count, MIN_HUB_INVENTORY)

    def test_hub_never_carries_jobposting(self):
        hubs = decide_hub_pages(self.listings, as_of=TODAY)
        for hub in hubs:
            self.assertEqual(hub.structured_data, "ItemList")

    def test_sitemap_sharding(self):
        urls = [f"/job/{i}/" for i in range(23)]
        shards = shard_sitemap(urls, shard_size=5)
        self.assertEqual(len(shards), 5)  # 5+5+5+5+3
        self.assertEqual(sum(len(s) for s in shards), len(urls))
        self.assertEqual(shards[-1], urls[-3:])


if __name__ == "__main__":
    unittest.main()
