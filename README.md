# Programmatic SEO gates

A reference implementation of the four independent gates that let a
database-generated page set scale to tens of thousands of URLs without
triggering a thin-content or doorway-page penalty. Backs the case study on
[anuarnurkenov.com](https://anuarnurkenov.com/case-studies/programmatic-seo-at-scale/).

> **DISCLAIMER:** All data here — listings, companies, cities — is
> synthetically generated (`src/generate.py`, fixed seed). Nothing is copied
> from, or derived from, any real system, dataset, or employer.

## The core idea

Generating pages from a database is how a site goes from dozens of URLs to
tens of thousands — and it's also exactly the pattern that draws a manual
action when the pages add nothing. The four gates here are independent,
composable answers to one question, applied at scale: **would a human find
this specific page useful, right now?**

## What's here

- `src/gates.py` — the four gates: a thin-content floor, listing expiry,
  canonical dedup by content hash (not a convenience key), and a
  minimum-inventory floor for hub pages. Plus sitemap sharding.
- `src/generate.py` — synthetic listings with genuine entries, planted
  exact-duplicate bodies under different titles, thin stubs, and expired
  listings, so every gate has something real to catch.
- `tests/test_gates.py` — 8 tests against the live logic, not mocks.

## Run it

```bash
python3 -m unittest discover -s tests -v
```

## The gates

1. **Thin-content floor.** Below a minimum body length, a leaf page is
   rendered (a soft-404 is worse) but `noindex`ed with no structured data.
2. **Expiry.** A listing not re-seen recently is already treated as expired,
   derived from what's actually known — not a guessed "valid through" date.
3. **Canonical dedup, on the body hash.** The same listing gets posted many
   times, sometimes under different titles sharing an identical body — a
   dedup key on (title + company) misses that. One canonical per content
   hash, chosen only among still-live duplicates, so a canonical link never
   points at an expired twin.
4. **Minimum hub inventory.** A "{role} in {city}" hub only exists if there's
   enough real, live inventory behind it. A hub's structured data is always
   `ItemList` — never `JobPosting`, at any inventory level. A hub claiming to
   *be* a posting, times hundreds of near-identical pages, is the textbook
   doorway-page pattern.

## License

MIT — see `LICENSE`.

## Author

**Anuar Nurkenov** — Industrial operations leader building applied AI for
heavy-asset industry.
[Website](https://anuarnurkenov.com) · [LinkedIn](https://www.linkedin.com/in/anuar-nurkenov-29420232/)
