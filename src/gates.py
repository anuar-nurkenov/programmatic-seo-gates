"""The four gates that keep a large generated page set out of penalty territory.

Generating pages from a database is how a site goes from dozens of URLs to
tens of thousands. It is also exactly the pattern search engines issue manual
actions for when the pages add nothing ("doorway pages", "thin content").
These four gates are independent, composable answers to one question asked
at the scale of tens of thousands of pages: would a human find this specific
page useful, right now?

Nothing here calls a network or a database — every gate is a pure function
over plain data, which is what makes it possible to test all of them.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date, timedelta

THIN_CONTENT_FLOOR = 300
"""Below this many characters, a listing reads as a stub, not a real page.

A search-results "snippet" view is often ~100 characters, so a floor around
300 keeps essentially every genuine listing while dropping the stubs that
would otherwise read as thin content.
"""

MIN_HUB_INVENTORY = 3
"""A "{role} in {city}" hub only exists if there is enough real inventory
behind it — otherwise it is a page-shaped placeholder, not a useful page."""

EXPIRY_GRACE_DAYS = 5
"""A listing not re-seen in this many days is already treated as expired,
rather than waiting for a fixed "valid through" date nobody can defend."""


@dataclass
class Listing:
    id: int
    title: str
    company: str
    city: str
    role: str
    body: str
    posted_date: date
    last_seen_date: date


def content_hash(listing: Listing) -> str:
    """Dedup key. Hashes the BODY, not title+company — the large fraction of
    duplicates that share a body under a different title would otherwise be
    missed entirely."""
    return hashlib.sha256(listing.body.strip().lower().encode("utf-8")).hexdigest()


def expiry_date(listing: Listing) -> date:
    """The minimum of two independent signals, so a listing not re-seen in a
    while is already treated as expired well before any fixed "valid
    through" date would have caught it."""
    return min(
        listing.posted_date + timedelta(days=30),
        listing.last_seen_date + timedelta(days=EXPIRY_GRACE_DAYS),
    )


def is_expired(listing: Listing, as_of: date) -> bool:
    return as_of > expiry_date(listing)


@dataclass
class LeafPageDecision:
    listing: Listing
    indexable: bool
    reason: str
    canonical_id: int
    structured_data: str | None  # "JobPosting" or None


def decide_leaf_pages(listings: list[Listing], as_of: date) -> list[LeafPageDecision]:
    """Gate 1 (thin content), Gate 2 (expiry), Gate 3 (canonical dedup) — applied
    together, because expiry must be checked before a duplicate is allowed to
    become someone else's canonical target. A canonical pointing at an
    expired twin aims at a 404, which is worse than no canonical at all."""
    live = [l for l in listings if not is_expired(l, as_of)]

    # Pick one canonical per content hash: the lowest id among the LIVE
    # duplicates only, so canonicals never point at an expired listing.
    canonical_by_hash: dict[str, int] = {}
    for listing in sorted(live, key=lambda l: l.id):
        h = content_hash(listing)
        canonical_by_hash.setdefault(h, listing.id)

    decisions = []
    for listing in listings:
        if is_expired(listing, as_of):
            decisions.append(
                LeafPageDecision(listing, False, "expired", listing.id, None)
            )
            continue

        h = content_hash(listing)
        canonical_id = canonical_by_hash[h]
        is_canonical = canonical_id == listing.id

        if len(listing.body.strip()) < THIN_CONTENT_FLOOR:
            decisions.append(
                LeafPageDecision(listing, False, "thin_content", canonical_id, None)
            )
        elif not is_canonical:
            decisions.append(
                LeafPageDecision(listing, False, "duplicate", canonical_id, None)
            )
        else:
            decisions.append(
                LeafPageDecision(listing, True, "ok", canonical_id, "JobPosting")
            )
    return decisions


@dataclass
class HubPageDecision:
    role: str
    city: str
    indexable: bool
    live_count: int
    structured_data: str  # always "ItemList" — never "JobPosting"


def decide_hub_pages(
    listings: list[Listing], as_of: date
) -> list[HubPageDecision]:
    """Gate 4 (minimum inventory). A hub never carries JobPosting structured
    data, at any inventory level — that is the textbook doorway-page pattern,
    not something a inventory floor alone would fix."""
    leaf = decide_leaf_pages(listings, as_of)
    live_indexable = [d.listing for d in leaf if d.indexable]

    groups: dict[tuple[str, str], int] = {}
    for listing in live_indexable:
        key = (listing.role, listing.city)
        groups[key] = groups.get(key, 0) + 1

    return [
        HubPageDecision(role, city, count >= MIN_HUB_INVENTORY, count, "ItemList")
        for (role, city), count in sorted(groups.items())
    ]


def shard_sitemap(urls: list[str], shard_size: int) -> list[list[str]]:
    """Sitemaps have a hard 50,000-URL ceiling; well before that, split into
    numbered shards so no single shard risks the limit."""
    return [urls[i : i + shard_size] for i in range(0, len(urls), shard_size)]
