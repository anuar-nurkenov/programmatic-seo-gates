"""Synthetic listing generator — invented data, deterministic (fixed seed).

Produces a mix on purpose: genuine unique listings, exact-body duplicates
under different titles, thin stubs, and expired listings — so every gate in
gates.py has something real to catch.
"""

from __future__ import annotations

import random
from datetime import date, timedelta

from gates import Listing

SEED = 20260726
TODAY = date(2026, 7, 26)

ROLES = ["Data Engineer", "Field Technician", "Reliability Engineer", "Recruiter"]
CITIES = ["Riverton", "Port Adelie", "Bramford", "Lake Kestrel"]
COMPANIES = [f"Company-{i:03d}" for i in range(1, 40)]

GENUINE_BODY_TEMPLATE = (
    "We are looking for a {role} to join our team in {city}. Responsibilities "
    "include day-to-day operational duties, coordination with cross-functional "
    "teams, and ownership of key deliverables. Requirements: relevant "
    "experience in the field, strong communication skills, and the ability to "
    "work independently. This is a full-time, on-site position offering "
    "competitive compensation and benefits. Apply with your resume and a "
    "short cover letter describing your relevant background."
)


def _make_listing(rng: random.Random, id_: int, role: str, city: str, body: str,
                   posted_days_ago: int, last_seen_days_ago: int) -> Listing:
    return Listing(
        id=id_,
        title=f"{role} — {city}",
        company=rng.choice(COMPANIES),
        city=city,
        role=role,
        body=body,
        posted_date=TODAY - timedelta(days=posted_days_ago),
        last_seen_date=TODAY - timedelta(days=last_seen_days_ago),
    )


def generate_listings(n_genuine: int = 40) -> list[Listing]:
    rng = random.Random(SEED)
    listings: list[Listing] = []
    next_id = 1

    # Genuine, unique, sufficiently long listings — spread across role/city
    # so most (role, city) pairs clear the minimum-hub-inventory floor.
    for _ in range(n_genuine):
        role, city = rng.choice(ROLES), rng.choice(CITIES)
        body = GENUINE_BODY_TEMPLATE.format(role=role, city=city) + f" Ref #{next_id}."
        listings.append(_make_listing(rng, next_id, role, city, body, posted_days_ago=rng.randint(1, 10), last_seen_days_ago=rng.randint(0, 2)))
        next_id += 1

    # Duplicates: identical body, different titles/ids — the case a naive
    # (title + company) dedup key would miss.
    dup_role, dup_city = "Data Engineer", "Riverton"
    dup_body = GENUINE_BODY_TEMPLATE.format(role=dup_role, city=dup_city) + " Ref #shared."
    for _ in range(3):
        listings.append(_make_listing(rng, next_id, dup_role, dup_city, dup_body, posted_days_ago=2, last_seen_days_ago=0))
        next_id += 1

    # Thin stubs — real rows, but too short to be a real page.
    for _ in range(5):
        role, city = rng.choice(ROLES), rng.choice(CITIES)
        listings.append(_make_listing(rng, next_id, role, city, "Great opportunity, apply now!", posted_days_ago=1, last_seen_days_ago=0))
        next_id += 1

    # Expired — not seen in well over the grace period.
    for _ in range(4):
        role, city = rng.choice(ROLES), rng.choice(CITIES)
        body = GENUINE_BODY_TEMPLATE.format(role=role, city=city) + f" Ref #{next_id}."
        listings.append(_make_listing(rng, next_id, role, city, body, posted_days_ago=40, last_seen_days_ago=20))
        next_id += 1

    return listings


if __name__ == "__main__":
    import json
    from dataclasses import asdict

    listings = generate_listings()
    print(json.dumps([{**asdict(l), "posted_date": l.posted_date.isoformat(), "last_seen_date": l.last_seen_date.isoformat()} for l in listings], indent=2))
