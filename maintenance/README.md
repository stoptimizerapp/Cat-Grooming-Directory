# Reviewed directory build

The December 10, 2026 release implements the Canadian CTR audit: five city pages, all 931 provider records, Toronto district corrections, service navigation and French guidance in the existing Montréal URL.

`editorial-20261210.json` is the authoritative source for all 931 assessed records, including provider links, review dates, service limits and booking instructions. `build_reviewed.py` applies those overrides to the original import while preserving its listing slugs. `legacy_builder.py` retains the previous generator for the rest of the site; do not run it directly. No raw CSV or crawl archive is included in this public repository.

From this repository, use Python 3.10 or later:

```sh
python3 maintenance/build_reviewed.py \
  --csv '/path/to/Cat Grommers list.csv' \
  --assets '/path/to/source_assets/generated' \
  --baseline . \
  --out /path/to/separate-build-directory
python3 maintenance/verify_release.py \
  /path/to/separate-build-directory . \
  --report /path/to/verification.json
node --check /path/to/separate-build-directory/assets/app.js
```

The output directory must be disposable and separate from the baseline: the generator replaces it. Inspect and copy the generated contents into the repository only after checks pass. Preserve `maintenance/`, `.git/`, `.gitignore` and this repository's README. Do not publish raw research caches or the original CSV. GitHub Pages serves the generated root on `main`; there is no remote build dependency.

The validator checks original HTML routes, canonical tags, robots directives, sitemap membership, internal links/fragments, structured-data parsing and the editorial/geographic corrections. The December 10 report additionally records mobile/desktop browser checks and live deployment verification.

All 931 records now have a dated assessment: the original 20 plus 911 follow-up profiles. Status totals: 429 provider-advertised cat services, 22 limited feline services, 182 network-level claims requiring branch confirmation, 206 unresolved, 56 service-unconfirmed, 29 identity questions, 5 not currently offering cats, 1 unverified booking destination, and 1 announced closure. Only the first three groups (633 records) enter active search. The other 298 retain their existing URLs as clearly labelled status records. Chain-only records do not enter reviewed service filters. All descriptions are distinct; that alone does not establish sufficient original value for AdSense.

`review_status`, `exclude_active`, `sources`, `services`, `accepting_new` and booking labels control publication behavior. Do not convert a provider information link or waitlist into a confirmed booking button. Imported ratings are labelled and are not included as aggregateRating schema. Hours, contact details and ratings are not comprehensively reverified; unknown weekend hours are not treated as open. Location/identity conflicts suppress precise map and schema claims. Existing intake restrictions and named-provider corrections must remain visible.

The 298 unresolved/status profiles and 182 shared-network profiles remain editorial limitations. They retain their existing indexing directives to meet the requested URL/indexing preservation constraint. They must remain unmonetized unless a separate substantive review supports a different decision. No direct contact or appointments were used to verify availability.
There is no new ad configuration or AdSense approval claim. Existing crawler, ownership, canonical and advertising files are preserved. Service sections are ordinary links within existing pages, not new service/location doorway URLs. French content uses `lang="fr-CA"` within the existing English page; no separate translated URL is represented by hreflang.

Rollback: use a normal `git revert` of the release commit and push it to `main`, then verify GitHub Pages and the restored live files. Do not force-push. The private local delivery includes the pre-release Git bundle, a complete archive of the original project, metadata comparisons and source records.
