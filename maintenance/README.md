# Reviewed directory build

The December 10, 2026 release implements the Canadian CTR audit: five city pages, twenty provider reviews, Toronto district corrections, service navigation and French guidance in the existing Montréal URL.

`editorial-20261210.json` is the authoritative source for the twenty reviewed records, including provider links, review dates, service limits and booking instructions. `build_reviewed.py` applies those overrides to the original import while preserving its listing slugs. `legacy_builder.py` retains the previous generator for the rest of the site; do not run it directly. No raw CSV or crawl archive is included in this public repository.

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

Important limitations: the remaining 911 profiles were not substantively re-enriched in this release; the 35 Toronto corrections establish district membership from imported addresses, not current grooming availability. Do not equate an imported rating, a contact form or a service directory entry with current acceptance of new cats. The follow-up uses Tender Pawz's explicit no-cat-grooming notice, Bork Pet Spa's current website/Fresha menu, Spa Poilu's introductory-bath booking instructions, and KittyCat's waitlist. Tender Pawz remains accessible at its existing URL as a service-status notice but is excluded from active search and nearby recommendations. KittyCat's closed immediate intake must stay visible while linking its provider-supplied waitlist. The full remaining-profile review is in progress; do not treat a crawler success as verification.

There is no new ad configuration or AdSense approval claim. Existing crawler, ownership, canonical and advertising files are preserved. Service sections are ordinary links within existing pages, not new service/location doorway URLs. French content uses `lang="fr-CA"` within the existing English page; no separate translated URL is represented by hreflang.

Rollback: use a normal `git revert` of the release commit and push it to `main`, then verify GitHub Pages and the restored live files. Do not force-push. The private local delivery includes the pre-release Git bundle, a complete archive of the original project, metadata comparisons and source records.
