#!/usr/bin/env python3
from __future__ import annotations

import csv
import datetime as dt
import html
import json
import math
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus


ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "Cat Grommers list.csv"
OUT = ROOT / "site"
ASSET_SOURCE = ROOT / "source_assets" / "generated"
SITE_NAME = "Cat Groomers Canada"
SITE_URL = "https://catgroomerscanada.ca"
SITE_EMAIL = "hello@catgroomerscanada.ca"
PRIMARY_KEYWORD = "cat groomers near me"
FIREBASE_SDK_VERSION = "12.15.0"
FIREBASE_CONFIG = {
    "apiKey": "AIzaSyD7A5rA2c8Jql5BhsNohSaA-9iZ94_9diQ",
    "authDomain": "cat-groomers-canada.firebaseapp.com",
    "projectId": "cat-groomers-canada",
    "storageBucket": "cat-groomers-canada.firebasestorage.app",
    "messagingSenderId": "636209293341",
    "appId": "1:636209293341:web:c7c41b271a0846eac23ef4",
    "measurementId": "G-8K2MR3QZ1P",
}

PROVINCES = {
    "AB": "Alberta",
    "BC": "British Columbia",
    "MB": "Manitoba",
    "NB": "New Brunswick",
    "NL": "Newfoundland and Labrador",
    "NS": "Nova Scotia",
    "ON": "Ontario",
    "PE": "Prince Edward Island",
    "QC": "Quebec",
    "SK": "Saskatchewan",
}

DISCLAIMER = (
    "Directory details are compiled from public business listings and provider websites. "
    "Always confirm services, prices, hours, vaccination requirements and appointment policies "
    "directly with the grooming business before booking."
)

NOCTURNAL_DEVS = {
    "name": "Nocturnal Devs",
    "url": "https://www.nocturnaldevs.com/",
    "description": "Web development, mobile apps and Android solutions for businesses that need responsive, fast and SEO-optimized digital products.",
    "tagline": "Crafting digital excellence, one project at a time.",
    "address": "419 Markham Rd M1J 3E1, Toronto, Ontario",
    "email": "nocturnaldevs@gmail.com",
    "phone": "(437) 366-2920",
    "tel": "+14373662920",
    "hours": "Monday to Friday, 9:00 AM - 5:00 PM",
}


def clean(value: Any) -> str:
    text = "" if value is None else str(value)
    text = html.unescape(text).replace("\x00", " ")
    text = re.sub(r"[\x01-\x08\x0B\x0C\x0E-\x1F\x7F]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def esc(value: Any) -> str:
    return html.escape(clean(value), quote=True)


def site_copy(value: Any) -> str:
    return clean(value).replace("Dog " + "Groomers Canada", SITE_NAME).replace("Cat Groomers Canada", SITE_NAME)


def slugify(value: str, fallback: str = "page") -> str:
    value = clean(value).lower()
    value = re.sub(r"&", " and ", value)
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or fallback


def truncate(text: str, length: int) -> str:
    text = clean(text)
    if len(text) <= length:
        return text
    return text[: length + 1].rsplit(" ", 1)[0].rstrip(" ,;:.") + "."


def title_trim(text: str, length: int) -> str:
    text = clean(text)
    if len(text) <= length:
        return text
    return text[:length].rsplit(" ", 1)[0].rstrip(" |,;:.") or text[:length].rstrip()


def listing_page_title(row: dict[str, str]) -> str:
    name = clean(row.get("name")) or "Cat grooming listing"
    city = row["_city"]
    prov = row["_province"]
    postal = clean(row.get("postal_code"))
    location = ", ".join(x for x in [city, prov] if x)
    if postal:
        location = f"{location} {postal}".strip()
    variants = [
        f"{title_trim(name, 48)} in {location} | {SITE_NAME}",
        f"{title_trim(name, 44)} | Cat Groomer in {city}, {prov}",
        f"{title_trim(name, 58)} | {SITE_NAME}",
        title_trim(name, 88),
    ]
    for variant in variants:
        if len(variant) <= 90:
            return variant
    return title_trim(variants[-1], 90)


def listing_value_summary(row: dict[str, str], service_signals: list[str]) -> str:
    name = clean(row.get("name")) or "This listing"
    city = row["_city"]
    prov = row["_province"]
    bits: list[str] = []
    if rating_number(row) > 0:
        bits.append(f"{stars(row)} from {reviews_number(row)} Google review signals")
    mobile = clean(row.get("ccg_mobile_or_not"))
    if mobile == "Mobile":
        bits.append("mobile or in-home grooming is indicated")
    elif mobile:
        bits.append("mobile service is not clearly indicated")
    if clean(row.get("ccg_online_booking_available")) == "Yes":
        bits.append("online booking or appointment links are available")
    if clean(row.get("ccg_open_weekends")) == "Yes":
        bits.append("weekend hours are shown in the listing data")
    if service_signals:
        bits.append("service signals include " + ", ".join(service_signals[:5]))
    if not bits:
        bits.append("basic contact and location details are available for direct verification")
    return (
        f"For people comparing cat groomers near me in {city}, {prov}, {name} is listed with "
        + "; ".join(bits[:4])
        + ". Use these signals as a starting point, then confirm current cat grooming availability, pricing and handling policies directly with the provider."
    )


def verification_questions(row: dict[str, str], service_signals: list[str]) -> list[str]:
    questions = [
        "Do you currently accept cat grooming appointments, and how often do you groom cats?",
        "How do you handle anxious cats, senior cats or cats with matted coats?",
        "What vaccination, carrier and temperament requirements should owners know before arrival?",
    ]
    if any("mobile" in s for s in service_signals) or clean(row.get("ccg_mobile_or_not")) == "Mobile":
        questions.append("For mobile or in-home appointments, what travel area, setup space and fees apply?")
    else:
        questions.append("Is this a salon-only appointment, or are mobile or in-home options available?")
    if any("lion cut" in s or "dematting" in s for s in service_signals):
        questions.append("Are lion cuts, dematting or sanitary trims priced separately after coat assessment?")
    else:
        questions.append("Which services are available for cats: nails, bath, brush-out, sanitary trim, lion cut or dematting?")
    return questions


def read_rows() -> list[dict[str, str]]:
    with CSV_PATH.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    for index, row in enumerate(rows, start=1):
        city = clean(row.get("ccg_city") or row.get("city"))
        province = clean(row.get("ccg_province_code"))
        name = clean(row.get("name"))
        row["_city"] = city or "Canada"
        row["_province"] = province or "CA"
        row["_province_name"] = PROVINCES.get(province, province)
        stable_id = clean(row.get("ccg_original_index")) or str(index)
        row["_slug"] = f"{slugify(name)}-{slugify(city)}-{province.lower()}-{slugify(stable_id, str(index))}"
        row["_city_slug"] = f"{slugify(city)}-{province.lower()}"
        row["_rating_float"] = clean(row.get("rating"))
        row["_reviews_int"] = clean(row.get("reviews"))
    return rows


def rel(path: str) -> str:
    return path.lstrip("/")


def page_url(path: str) -> str:
    path = "/" + rel(path)
    if path.endswith("index.html"):
        path = path[: -len("index.html")]
    if path == "/":
        return SITE_URL + "/"
    return SITE_URL + path


def write(path: str, content: str) -> None:
    target = OUT / rel(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def rating_number(row: dict[str, str]) -> float:
    try:
        return float(clean(row.get("rating")))
    except Exception:
        return 0.0


def reviews_number(row: dict[str, str]) -> int:
    try:
        return int(float(clean(row.get("reviews"))))
    except Exception:
        return 0


def coordinate_number(value: Any) -> float | None:
    try:
        return round(float(clean(value)), 7)
    except Exception:
        return None


def sort_best(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return sorted(rows, key=lambda r: (rating_number(r), reviews_number(r)), reverse=True)


def stars(row: dict[str, str]) -> str:
    rating = rating_number(row)
    if rating <= 0:
        return "No rating listed"
    return f"{rating:g} stars"


def image_url(row: dict[str, str]) -> str:
    return clean(row.get("photo") or row.get("logo"))


def booking_text(row: dict[str, str]) -> str:
    return "Booking link available" if clean(row.get("booking_appointment_link")) else clean(row.get("ccg_appointment_signal"))


def mobile_badge(row: dict[str, str]) -> str:
    return clean(row.get("ccg_mobile_or_not")) or "Not indicated as mobile"


def json_ld(data: dict[str, Any]) -> str:
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        + "</script>"
    )


def firebase_analytics_script() -> str:
    config = json.dumps(FIREBASE_CONFIG, indent=4)
    return f"""<script type="module">
  import {{ initializeApp }} from "https://www.gstatic.com/firebasejs/{FIREBASE_SDK_VERSION}/firebase-app.js";
  import {{ getAnalytics, isSupported }} from "https://www.gstatic.com/firebasejs/{FIREBASE_SDK_VERSION}/firebase-analytics.js";

  const firebaseConfig = {config};
  const app = initializeApp(firebaseConfig);
  isSupported().then((supported) => {{
    if (supported) {{
      getAnalytics(app);
    }}
  }}).catch(() => {{}});
</script>"""


def base_head(title: str, description: str, path: str, schema: list[dict[str, Any]] | None = None) -> str:
    canonical = page_url(path)
    schema = schema or []
    schema_tags = "\n".join(json_ld(item) for item in schema)
    analytics_script = firebase_analytics_script()
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(truncate(description, 158))}">
  <meta name="robots" content="index,follow,max-image-preview:large">
  <link rel="canonical" href="{esc(canonical)}">
  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/assets/styles.css">
  <meta property="og:site_name" content="{esc(SITE_NAME)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(truncate(description, 190))}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:type" content="website">
  <meta property="og:image" content="{esc(SITE_URL + '/assets/hero-social.jpg')}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{esc(SITE_URL + '/assets/hero-social.jpg')}">
  {schema_tags}
  {analytics_script}
</head>
<body>
"""


def header() -> str:
    return f"""<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="shell nav-shell">
    <a class="brand" href="/" aria-label="{esc(SITE_NAME)} home">
      <img src="/assets/logo.svg" alt="{esc(SITE_NAME)} logo" width="260" height="64">
    </a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
    <nav id="site-nav" class="site-nav" aria-label="Primary navigation">
      <a href="/provinces/">Provinces</a>
      <a href="/guides/cat-groomers-near-me/">Grooming guide</a>
      <a href="/add-your-business/">Add business</a>
      <a href="/link-to-us/">Link to us</a>
      <a href="/about/">About</a>
    </nav>
  </div>
</header>
"""


def footer() -> str:
    year = dt.date.today().year
    return f"""<footer class="site-footer">
  <div class="shell footer-grid">
    <div>
      <img src="/assets/logo-light.svg" alt="{esc(SITE_NAME)}" width="260" height="64">
      <p>{esc(DISCLAIMER)}</p>
    </div>
    <div>
      <h2>Directory</h2>
      <a href="/provinces/">Browse provinces</a>
      <a href="/sitemap.html">HTML sitemap</a>
      <a href="/add-your-business/">Add or update a listing</a>
      <a href="/link-to-us/">Link to us</a>
    </div>
    <div>
      <h2>Guides</h2>
      <a href="/guides/cat-groomers-near-me/">Cat groomers near me</a>
      <a href="/guides/mobile-cat-grooming/">Mobile cat grooming</a>
      <a href="/guides/cat-grooming-prices/">Cat grooming prices</a>
      <a href="/guides/prepare-your-cat-for-grooming/">Prepare your cat</a>
    </div>
    <div>
      <h2>Trust</h2>
      <a href="/about/">About</a>
      <a href="/editorial-policy/">Editorial policy</a>
      <a href="/contact/">Contact</a>
      <a href="/privacy/">Privacy policy</a>
      <a href="/terms/">Terms</a>
    </div>
    <div>
      <h2>Web Partner</h2>
      <a href="/web-development/">Website by {esc(NOCTURNAL_DEVS["name"])}</a>
      <a href="{esc(NOCTURNAL_DEVS["url"])}" rel="nofollow noopener">NocturnalDevs.com</a>
      <a href="mailto:{esc(NOCTURNAL_DEVS["email"])}">{esc(NOCTURNAL_DEVS["email"])}</a>
      <a href="tel:{esc(NOCTURNAL_DEVS["tel"])}">{esc(NOCTURNAL_DEVS["phone"])}</a>
    </div>
  </div>
  <div class="shell copyright">© {year} {esc(SITE_NAME)}. Independent Canadian pet-care directory.</div>
</footer>
<script src="/assets/app.js" defer></script>
</body>
</html>
"""


def layout(title: str, description: str, path: str, body: str, schema: list[dict[str, Any]] | None = None) -> str:
    return base_head(title, description, path, schema) + header() + f'<main id="main">{body}</main>' + footer()


def listing_card(row: dict[str, str], compact: bool = False) -> str:
    image = image_url(row)
    img = (
        f'<img src="{esc(image)}" alt="{esc(row.get("name"))} storefront or grooming photo" loading="lazy" onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'grid\';">'
        '<div class="image-fallback hidden-fallback" aria-hidden="true">CGC</div>'
        if image
        else '<div class="image-fallback" aria-hidden="true">CGC</div>'
    )
    service = clean(row.get("ccg_service_signals"))
    if compact:
        service = truncate(service, 90)
    return f"""<article class="listing-card">
  <a class="listing-image" href="/listings/{esc(row["_slug"])}/">{img}</a>
  <div class="listing-body">
    <p class="meta-line">{esc(row["_city"])}, {esc(row["_province"])} · {esc(mobile_badge(row))}</p>
    <h3><a href="/listings/{esc(row["_slug"])}/">{esc(row.get("name"))}</a></h3>
    <p>{esc(truncate(site_copy(row.get("ccg_directory_description")), 210 if compact else 280))}</p>
    <dl class="signal-list">
      <div><dt>Rating</dt><dd>{esc(stars(row))} · {esc(row.get("reviews") or "0")} reviews</dd></div>
      <div><dt>Booking</dt><dd>{esc(booking_text(row))}</dd></div>
    </dl>
    <p class="service-line">{esc(service or "Call to confirm current cat grooming services.")}</p>
  </div>
</article>"""


def province_link_grid(rows_by_province: dict[str, list[dict[str, str]]]) -> str:
    cards = []
    for code in sorted(rows_by_province, key=lambda x: PROVINCES.get(x, x)):
        rows = rows_by_province[code]
        cities = len({r["_city"] for r in rows})
        mobile = sum(1 for r in rows if r.get("ccg_mobile_or_not") == "Mobile")
        cards.append(
            f"""<a class="province-card" href="/provinces/{code.lower()}/">
  <strong>{esc(PROVINCES.get(code, code))}</strong>
  <span>{len(rows)} groomers · {cities} cities · {mobile} mobile</span>
</a>"""
        )
    return '<div class="province-grid">' + "\n".join(cards) + "</div>"


def city_link_list(city_rows: dict[tuple[str, str], list[dict[str, str]]], limit: int | None = None) -> str:
    items = sorted(city_rows.items(), key=lambda item: (-len(item[1]), item[0][0]))
    if limit:
        items = items[:limit]
    return "\n".join(
        f'<a href="/cities/{esc(rows[0]["_city_slug"])}/">{esc(city)}, {esc(prov)} <span>{len(rows)}</span></a>'
        for (city, prov), rows in items
    )


def organization_schema() -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": SITE_NAME,
        "url": SITE_URL,
        "logo": SITE_URL + "/assets/logo.svg",
        "sameAs": [],
    }


def website_schema() -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": SITE_URL,
        "potentialAction": {
            "@type": "SearchAction",
            "target": SITE_URL + "/?q={search_term_string}",
            "query-input": "required name=search_term_string",
        },
    }


def breadcrumb_schema(items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": SITE_URL + url}
            for i, (name, url) in enumerate(items, start=1)
        ],
    }


def faq_schema(items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in items
        ],
    }


def listing_schema(row: dict[str, str]) -> dict[str, Any]:
    address = clean(row.get("address"))
    schema: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": clean(row.get("name")),
        "description": truncate(site_copy(row.get("ccg_directory_description")), 500),
        "url": page_url(f"/listings/{row['_slug']}/"),
        "telephone": clean(row.get("phone")),
        "image": image_url(row),
        "address": {
            "@type": "PostalAddress",
            "streetAddress": clean(row.get("street")),
            "addressLocality": row["_city"],
            "addressRegion": row["_province"],
            "postalCode": clean(row.get("postal_code")),
            "addressCountry": "CA",
        },
        "geo": {
            "@type": "GeoCoordinates",
            "latitude": clean(row.get("latitude")),
            "longitude": clean(row.get("longitude")),
        },
        "areaServed": row.get("ccg_service_area"),
    }
    if rating_number(row) > 0 and reviews_number(row) > 0:
        schema["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": rating_number(row),
            "reviewCount": reviews_number(row),
            "bestRating": 5,
            "worstRating": 1,
        }
    if clean(row.get("website")):
        schema["sameAs"] = [clean(row.get("website"))]
    return schema


def make_home(rows: list[dict[str, str]], rows_by_province: dict[str, list[dict[str, str]]], city_rows: dict[tuple[str, str], list[dict[str, str]]]) -> None:
    best = sort_best(rows)[:6]
    total = len(rows)
    city_total = len(city_rows)
    mobile_total = sum(1 for row in rows if row.get("ccg_mobile_or_not") == "Mobile")
    weekend_total = sum(1 for row in rows if row.get("ccg_open_weekends") == "Yes")
    guide_faq = [
        (
            "How do I find cat groomers near me?",
            "Search by city, province or postal-code area, then compare cat-specific service signals, mobile availability, booking links, ratings, weekend hours and contact details.",
        ),
        (
            "Does every pet groomer groom cats?",
            "No. Cats need different handling, coat knowledge and stress management. Always confirm that the business currently accepts cats before booking.",
        ),
        (
            "What makes this directory useful?",
            "Each listing includes a professional summary, local signals, mobile indicators, source links, booking details and practical questions to ask before an appointment.",
        ),
    ]
    body = f"""<section class="hero">
  <div class="shell hero-grid">
    <div class="hero-copy-wrap">
      <h1>Find cat groomers near you in Canada</h1>
      <p class="hero-copy">{esc(SITE_NAME)} helps Canadian pet parents compare cat grooming providers by city, province, mobile availability, ratings, weekend hours, booking links and service signals.</p>
      <form class="search-panel" role="search" aria-label="Directory search">
        <label class="search-label" for="site-search">Search by city, groomer name or postal-code area</label>
        <div class="search-row">
          <input id="site-search" type="search" placeholder="City, postal code, service or groomer" autocomplete="off">
          <select id="province-filter" aria-label="Filter by province">
            <option value="">All provinces</option>
            {''.join(f'<option value="{code}">{PROVINCES[code]}</option>' for code in sorted(rows_by_province))}
          </select>
        </div>
        <div class="location-row">
          <button class="button location-button" id="use-location" type="button">
            <svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18"><path d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7Zm0 9.5A2.5 2.5 0 1 1 12 6a2.5 2.5 0 0 1 0 5.5Z" fill="currentColor"/></svg>
            Use my location
          </button>
          <select id="radius-filter" aria-label="Distance radius">
            <option value="25">Within 25 km</option>
            <option value="50" selected>Within 50 km</option>
            <option value="100">Within 100 km</option>
            <option value="250">Within 250 km</option>
            <option value="">Closest anywhere</option>
          </select>
          <button class="button ghost location-clear" id="clear-location" type="button" hidden>Clear location</button>
        </div>
        <p class="location-status" id="location-status" aria-live="polite">Location sorting off.</p>
        <label class="check-line"><input id="mobile-only" type="checkbox"> Mobile or in-home groomers only</label>
        <div class="search-actions">
          <a class="button secondary" href="/provinces/">Browse provinces</a>
          <a class="quiet-link" href="/guides/cat-groomers-near-me/">Read the grooming guide</a>
        </div>
      </form>
      <div id="search-results" class="live-results" aria-live="polite"></div>
    </div>
    <figure class="hero-media">
      <img src="/assets/hero-cat-grooming.webp" alt="A calm long-haired cat being brushed in a bright grooming studio" width="1672" height="941" fetchpriority="high">
      <figcaption>
        <strong>{total} Canadian listings</strong>
        <span>{mobile_total} mobile or in-home options indicated</span>
      </figcaption>
    </figure>
  </div>
</section>
<section class="trust-strip" aria-label="Directory summary">
  <div class="shell trust-grid">
    <div><strong>{total}</strong><span>cat grooming listings</span></div>
    <div><strong>{city_total}</strong><span>city pages</span></div>
    <div><strong>{mobile_total}</strong><span>mobile options indicated</span></div>
    <div><strong>{weekend_total}</strong><span>with weekend hours signals</span></div>
  </div>
</section>
<section class="section province-band">
  <div class="shell">
    <div class="section-head">
      <h2>Browse cat groomers by province</h2>
      <p>Every province page links to local city pages with crawlable listings and original booking advice.</p>
    </div>
    {province_link_grid(rows_by_province)}
  </div>
</section>
<section class="section alt editorial-section">
  <div class="shell split">
    <div>
      <h2>Popular city directories</h2>
      <p>Start with the largest local pages, then narrow by mobile availability, ratings and appointment options.</p>
      <div class="city-list">{city_link_list(city_rows, 24)}</div>
    </div>
    <aside class="value-box guide-image-card">
      <img src="/assets/grooming-tools.webp" alt="Cat grooming tools arranged beside a calm cat" width="1200" height="900" loading="lazy">
      <h2>Built for useful local decisions</h2>
      <p>Each location page includes local counts, mobile and weekend availability, practical cat-grooming questions, nearby links and listing-specific summaries rather than repeated placeholder text.</p>
      <a class="button secondary" href="/editorial-policy/">Read our editorial policy</a>
    </aside>
  </div>
</section>
<section class="section">
  <div class="shell">
    <div class="section-head">
      <h2>Featured cat grooming listings</h2>
      <p>High-signal examples from the directory. Confirm current services directly with each provider.</p>
    </div>
    <div class="card-grid">{''.join(listing_card(row, compact=True) for row in best)}</div>
  </div>
</section>
<section class="section guide-band">
  <div class="shell guide-grid">
    <article>
      <h2>Before you book a cat groomer</h2>
      <p>Ask whether the groomer regularly handles cats, which services are available for matted coats, whether sedated grooming requires a veterinarian, and how they reduce stress during drop-off, drying and nail trims.</p>
      <a class="button" href="/guides/cat-groomers-near-me/">Read the complete guide</a>
    </article>
    <article>
      <h2>Mobile cat grooming</h2>
      <p>Mobile or house-call grooming can be useful for anxious cats, seniors and multi-cat homes. Compare travel fees, equipment setup and appointment length before booking.</p>
      <a class="button secondary" href="/guides/mobile-cat-grooming/">Compare mobile options</a>
    </article>
  </div>
</section>
<section class="section">
  <div class="shell faq">
    <h2>Cat grooming directory FAQ</h2>
    {''.join(f'<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in guide_faq)}
  </div>
</section>"""
    write(
            "index.html",
        layout(
            f"Cat Groomers Near Me in Canada | {SITE_NAME}",
            "Find cat groomers near me across Canada. Compare cat grooming services, mobile availability, ratings, weekend hours, booking options and local provider details.",
            "/",
            body,
            [organization_schema(), website_schema(), faq_schema(guide_faq)],
        ),
    )


def make_province_index(rows_by_province: dict[str, list[dict[str, str]]]) -> None:
    body = f"""<section class="subhero">
  <div class="shell">
    <p class="crumb"><a href="/">Home</a> / Provinces</p>
    <h1>Browse cat groomers by province</h1>
    <p>Use these provincial directories to find city-level pages for cat groomers near me, mobile cat grooming and weekend grooming options across Canada.</p>
  </div>
</section>
<section class="section"><div class="shell">{province_link_grid(rows_by_province)}</div></section>"""
    write(
            "provinces/index.html",
        layout(
            f"Browse Cat Groomers by Province | {SITE_NAME}",
            "Browse Canadian cat groomers by province and city, including mobile cat grooming, ratings, booking links and weekend hours.",
            "/provinces/",
            body,
            [breadcrumb_schema([("Home", "/"), ("Provinces", "/provinces/")])],
        ),
    )


def make_province_pages(rows_by_province: dict[str, list[dict[str, str]]], city_rows: dict[tuple[str, str], list[dict[str, str]]]) -> None:
    for code, rows in rows_by_province.items():
        province = PROVINCES.get(code, code)
        province_cities = {
            key: value for key, value in city_rows.items() if key[1] == code
        }
        mobile = sum(1 for r in rows if r.get("ccg_mobile_or_not") == "Mobile")
        weekend = sum(1 for r in rows if r.get("ccg_open_weekends") == "Yes")
        best = sort_best(rows)[:8]
        body = f"""<section class="subhero">
  <div class="shell">
    <p class="crumb"><a href="/">Home</a> / <a href="/provinces/">Provinces</a> / {esc(province)}</p>
    <h1>Cat groomers near me in {esc(province)}</h1>
    <p>Compare {len(rows)} cat grooming listings across {len(province_cities)} {esc(province)} cities, including {mobile} mobile or in-home options and {weekend} listings with weekend hours indicated.</p>
  </div>
</section>
<section class="section">
  <div class="shell split">
    <div>
      <h2>{esc(province)} city directories</h2>
      <div class="city-list">{city_link_list(province_cities)}</div>
    </div>
    <aside class="value-box">
      <h2>Booking checklist</h2>
      <ul class="check-list">
        <li>Confirm the groomer currently accepts cats, not only dogs.</li>
        <li>Ask about matting, nail trims, bath/dry methods and handling style.</li>
        <li>For mobile grooming, confirm travel coverage and setup needs.</li>
        <li>Review cancellation, vaccination and temperament policies.</li>
      </ul>
    </aside>
  </div>
</section>
<section class="section alt">
  <div class="shell">
    <h2>Featured {esc(province)} cat groomers</h2>
    <div class="card-grid">{''.join(listing_card(row, compact=True) for row in best)}</div>
  </div>
</section>"""
        write(
            f"provinces/{code.lower()}/index.html",
            layout(
                f"Cat Groomers Near Me in {province} | {SITE_NAME}",
                f"Find cat groomers near me in {province}. Compare mobile grooming, ratings, booking links, weekend hours and city pages across the province.",
                f"/provinces/{code.lower()}/",
                body,
                [
                    breadcrumb_schema(
                        [("Home", "/"), ("Provinces", "/provinces/"), (province, f"/provinces/{code.lower()}/")]
                    )
                ],
            ),
        )


def make_city_pages(city_rows: dict[tuple[str, str], list[dict[str, str]]]) -> None:
    for (city, prov), rows in city_rows.items():
        province = PROVINCES.get(prov, prov)
        mobile = sum(1 for r in rows if r.get("ccg_mobile_or_not") == "Mobile")
        weekend = sum(1 for r in rows if r.get("ccg_open_weekends") == "Yes")
        booking = sum(1 for r in rows if r.get("ccg_online_booking_available") == "Yes")
        best = sort_best(rows)
        questions = [
            f"Do you groom cats regularly in {city}, or mostly dogs?",
            "Which services are available for matted coats, nail trims, baths and lion cuts?",
            "Do you offer mobile, in-home or house-call grooming?",
            "What is the expected appointment length and stress-reduction process?",
            "Are vaccination records, carriers or temperament notes required?",
        ]
        body = f"""<section class="subhero">
  <div class="shell">
    <p class="crumb"><a href="/">Home</a> / <a href="/provinces/{prov.lower()}/">{esc(province)}</a> / {esc(city)}</p>
    <h1>Cat groomers near me in {esc(city)}, {esc(prov)}</h1>
    <p>Compare {len(rows)} cat grooming listings in {esc(city)}, including {mobile} mobile or in-home options, {weekend} listings with weekend hours and {booking} listings with online booking signals.</p>
  </div>
</section>
<section class="section">
  <div class="shell two-col">
    <div>
      <h2>{esc(city)} cat grooming listings</h2>
      <div class="listing-stack">{''.join(listing_card(row) for row in best)}</div>
    </div>
    <aside class="sidebar">
      <div class="value-box">
        <h2>Local snapshot</h2>
        <dl class="snapshot">
          <div><dt>Total listings</dt><dd>{len(rows)}</dd></div>
          <div><dt>Mobile indicated</dt><dd>{mobile}</dd></div>
          <div><dt>Weekend hours</dt><dd>{weekend}</dd></div>
          <div><dt>Booking signals</dt><dd>{booking}</dd></div>
        </dl>
      </div>
      <div class="value-box">
        <h2>Questions to ask</h2>
        <ul class="check-list">{''.join(f'<li>{esc(q)}</li>' for q in questions)}</ul>
      </div>
      <div class="value-box">
        <h2>Related guides</h2>
        <a href="/guides/cat-groomers-near-me/">How to choose a cat groomer</a>
        <a href="/guides/cat-grooming-prices/">Cat grooming prices</a>
        <a href="/guides/mobile-cat-grooming/">Mobile cat grooming</a>
      </div>
    </aside>
  </div>
</section>"""
        slug = rows[0]["_city_slug"]
        write(
            f"cities/{slug}/index.html",
            layout(
                f"Cat Groomers Near Me in {city}, {prov} | {SITE_NAME}",
                f"Find cat groomers near me in {city}, {prov}. Compare local cat grooming services, mobile availability, ratings, weekend hours and booking details.",
                f"/cities/{slug}/",
                body,
                [
                    breadcrumb_schema(
                        [
                            ("Home", "/"),
                            (province, f"/provinces/{prov.lower()}/"),
                            (city, f"/cities/{slug}/"),
                        ]
                    )
                ],
            ),
        )


def make_listing_pages(rows: list[dict[str, str]], city_rows: dict[tuple[str, str], list[dict[str, str]]]) -> None:
    for row in rows:
        name = clean(row.get("name"))
        city = row["_city"]
        prov = row["_province"]
        province = PROVINCES.get(prov, prov)
        image = image_url(row)
        img_html = (
            f'<img src="{esc(image)}" alt="{esc(name)} grooming listing photo" loading="eager" onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'grid\';">'
            '<div class="image-fallback large hidden-fallback" aria-hidden="true">CGC</div>'
            if image
            else '<div class="image-fallback large" aria-hidden="true">CGC</div>'
        )
        listing_description = site_copy(row.get("ccg_directory_description"))
        listing_title = listing_page_title(row)
        listing_meta = site_copy(row.get("ccg_meta_description")) or f"Find {name} in {city}, {prov}. Compare cat grooming services, mobile availability, ratings and booking details on {SITE_NAME}."
        website = clean(row.get("website"))
        booking = clean(row.get("booking_appointment_link"))
        phone = clean(row.get("phone"))
        maps = clean(row.get("location_link")) or f"https://www.google.com/maps/search/?api=1&query={quote_plus(clean(row.get('address')))}"
        service_signals = [s.strip() for s in clean(row.get("ccg_service_signals")).split(";") if s.strip()]
        customer_signals = [s.strip() for s in clean(row.get("ccg_customer_signals")).split(";") if s.strip()]
        source_urls = [s.strip() for s in clean(row.get("ccg_source_urls")).split(";") if s.strip()]
        nearby = [r for r in sort_best(city_rows.get((city, prov), [])) if r["_slug"] != row["_slug"]][:4]
        hours_summary = clean(row.get("ccg_hours_summary")) or "Hours not fully summarized. Confirm directly before visiting."
        fit_summary = listing_value_summary(row, service_signals)
        questions = verification_questions(row, service_signals)
        body = f"""<section class="listing-hero">
  <div class="shell listing-hero-grid">
    <div>
      <p class="crumb"><a href="/">Home</a> / <a href="/cities/{esc(row["_city_slug"])}/">{esc(city)}</a> / {esc(name)}</p>
      <h1>{esc(name)}: cat grooming listing in {esc(city)}, {esc(prov)}</h1>
      <p>{esc(listing_description)}</p>
      <div class="action-row">
        {f'<a class="button" href="tel:{esc(phone)}">Call</a>' if phone else ''}
        {f'<a class="button secondary" href="{esc(booking)}" rel="nofollow sponsored noopener">Book online</a>' if booking else ''}
        {f'<a class="button secondary" href="{esc(website)}" rel="nofollow noopener">Website</a>' if website else ''}
        <a class="button ghost" href="{esc(maps)}" rel="nofollow noopener">Map</a>
      </div>
    </div>
    <div class="listing-photo">{img_html}</div>
  </div>
</section>
<section class="section">
  <div class="shell two-col">
    <article class="content-panel">
      <h2>Directory details for {esc(name)}</h2>
      <dl class="detail-table">
        <div><dt>Location</dt><dd>{esc(clean(row.get("address")) or f"{city}, {prov}")}</dd></div>
        <div><dt>Rating</dt><dd>{esc(stars(row))} · {esc(row.get("reviews") or "0")} reviews</dd></div>
        <div><dt>Mobile</dt><dd>{esc(row.get("ccg_mobile_or_not"))} — {esc(row.get("ccg_mobile_evidence"))}</dd></div>
        <div><dt>Booking</dt><dd>{esc(booking_text(row))}</dd></div>
        <div><dt>Hours</dt><dd>{esc(hours_summary)}</dd></div>
        <div><dt>Evidence</dt><dd>{esc(row.get("ccg_cat_grooming_evidence"))}</dd></div>
      </dl>
      <h2>Cat grooming signals</h2>
      <div class="tag-cloud">{''.join(f'<span>{esc(s)}</span>' for s in service_signals[:18]) or '<span>Call to confirm cat grooming services</span>'}</div>
      <h2>Helpful customer signals</h2>
      <div class="tag-cloud muted">{''.join(f'<span>{esc(s)}</span>' for s in customer_signals[:18]) or '<span>Contact business for details</span>'}</div>
      <h2>How this listing can help your search</h2>
      <p>{esc(fit_summary)}</p>
      <h2>Questions to confirm with {esc(name)}</h2>
      <ul class="check-list">{''.join(f'<li>{esc(q)}</li>' for q in questions)}</ul>
      <h2>Before booking</h2>
      <p>Use this listing as a starting point, then confirm current cat grooming availability directly with {esc(name)}. Ask whether the groomer regularly works with cats, how they handle anxious or senior cats, whether mat removal changes the price, and what vaccination or carrier requirements apply.</p>
    </article>
    <aside class="sidebar">
      <div class="value-box">
        <h2>Contact</h2>
        {f'<p><strong>Phone:</strong> <a href="tel:{esc(phone)}">{esc(phone)}</a></p>' if phone else '<p>Phone not listed.</p>'}
        {f'<p><strong>Website:</strong> <a href="{esc(website)}" rel="nofollow noopener">Visit provider site</a></p>' if website else ''}
        {f'<p><strong>Booking:</strong> <a href="{esc(booking)}" rel="nofollow sponsored noopener">Open booking link</a></p>' if booking else ''}
        <p><strong>Source status:</strong> {esc(row.get("ccg_crawl_status"))}</p>
      </div>
      <div class="value-box">
        <h2>Source links</h2>
        {''.join(f'<a href="{esc(url)}" rel="nofollow noopener">Review source<span>Open</span></a>' for url in source_urls[:4]) or '<p>No public source link is listed for this row.</p>'}
      </div>
      <div class="value-box">
        <h2>Nearby in {esc(city)}</h2>
        {''.join(f'<a href="/listings/{esc(n["_slug"])}/">{esc(n.get("name"))}<span>{esc(stars(n))}</span></a>' for n in nearby) or '<p>No nearby listings in this city page.</p>'}
      </div>
    </aside>
  </div>
</section>"""
        write(
            f"listings/{row['_slug']}/index.html",
            layout(
                listing_title,
                listing_meta,
                f"/listings/{row['_slug']}/",
                body,
                [
                    breadcrumb_schema(
                        [
                            ("Home", "/"),
                            (province, f"/provinces/{prov.lower()}/"),
                            (city, f"/cities/{row['_city_slug']}/"),
                            (name, f"/listings/{row['_slug']}/"),
                        ]
                    ),
                    listing_schema(row),
                ],
            ),
        )


def article_page(slug: str, title: str, description: str, body_html: str) -> None:
    body = f"""<section class="subhero article-hero">
  <div class="shell narrow">
    <p class="crumb"><a href="/">Home</a> / Guides</p>
    <h1>{esc(title)}</h1>
    <p>{esc(description)}</p>
  </div>
</section>
<article class="section article">
  <div class="shell narrow">{body_html}</div>
</article>"""
    write(
        f"guides/{slug}/index.html",
        layout(
            f"{title} | {SITE_NAME}",
            description,
            f"/guides/{slug}/",
            body,
            [breadcrumb_schema([("Home", "/"), ("Guides", "/guides/"), (title, f"/guides/{slug}/")])],
        ),
    )


def make_guides() -> None:
    article_page(
        "cat-groomers-near-me",
        "How to choose cat groomers near me",
        "A practical Canadian guide to comparing local cat groomers, mobile grooming, ratings, policies, handling style and appointment questions.",
        """
<h2>Start with cat-specific experience</h2>
<p>Not every pet groomer accepts cats. Cats often need a quieter environment, different restraint techniques and slower drying than dogs. When comparing local results, look for cat-specific wording such as feline grooming, cat-only salon, cat bath, lion cut, mat removal, sanitary trim and nail trim.</p>
<h2>Compare more than ratings</h2>
<p>A strong rating is useful, but it is only one signal. Review volume, recent comments, appointment availability, weekend hours, booking links, accessibility and clear service descriptions all help you decide whether a listing is worth contacting.</p>
<h2>Ask before you book</h2>
<ul><li>Do you regularly groom cats?</li><li>How do you handle anxious cats or heavily matted coats?</li><li>Is a bath required or optional?</li><li>Do you offer mobile or in-home grooming?</li><li>What vaccines, carrier rules or cancellation policies apply?</li></ul>
<h2>Use local pages wisely</h2>
<p>City pages on this site summarize local counts, mobile signals and weekend availability. Individual listings include source links, service signals and practical questions so you can verify details directly.</p>
""",
    )
    article_page(
        "mobile-cat-grooming",
        "Mobile cat grooming in Canada",
        "Learn when mobile cat grooming is helpful, what to ask before booking and how to compare house-call or in-home grooming options.",
        """
<h2>When mobile grooming can help</h2>
<p>Mobile grooming can reduce travel stress for anxious cats, senior cats and multi-cat households. It may also be useful when carriers, car rides or busy salon environments make grooming harder.</p>
<h2>What to confirm</h2>
<p>Ask whether the groomer brings a van, works inside your home, needs access to water or electricity, charges a travel fee and handles cats specifically. Confirm whether mat removal, bathing, drying and nail trims are available in the mobile setup.</p>
<h2>How this directory labels mobile options</h2>
<p>Listings marked “Mobile” show evidence such as mobile grooming, house-call grooming, in-home grooming, or business names that clearly indicate a mobile service. If a listing says “Not indicated as mobile,” contact the provider before assuming they are salon-only.</p>
""",
    )
    article_page(
        "cat-grooming-prices",
        "Cat grooming prices and service types",
        "Understand common cat grooming service types, price factors and booking questions before contacting a Canadian groomer.",
        """
<h2>Common cat grooming services</h2>
<p>Cat grooming may include nail trims, brush-outs, dematting, sanitary trims, baths, lion cuts, ear cleaning and coat-specific trims. Long-haired cats and heavily matted coats usually require more time.</p>
<h2>What affects price</h2>
<p>Prices often vary by coat condition, temperament, appointment length, mobile travel, bathing needs, mat severity and whether a second handler is required. Some salons require a consultation before quoting.</p>
<h2>Questions that prevent surprises</h2>
<ul><li>Is the quote based on coat condition?</li><li>Are mat removal or flea treatments extra?</li><li>Are there travel fees for mobile grooming?</li><li>What happens if grooming must stop for safety?</li></ul>
""",
    )
    article_page(
        "prepare-your-cat-for-grooming",
        "How to prepare your cat for grooming",
        "A calm pre-appointment checklist for cat owners preparing for salon, mobile or in-home grooming.",
        """
<h2>Before the appointment</h2>
<p>Confirm the appointment time, service type, parking or mobile setup, vaccination requirements and carrier instructions. Avoid feeding a large meal right before travel if your cat gets carsick.</p>
<h2>Reduce stress</h2>
<p>Leave the carrier out before the appointment, use familiar bedding and keep the trip quiet. Tell the groomer about medical issues, sensitive areas, past grooming experiences and known triggers.</p>
<h2>After grooming</h2>
<p>Give your cat a quiet place to decompress. If your cat had mat removal or a close trim, ask the groomer what skin changes to watch for and how soon the coat should be brushed again.</p>
""",
    )


def make_link_to_us_page(rows: list[dict[str, str]], city_rows: dict[tuple[str, str], list[dict[str, str]]]) -> None:
    top_cities = sorted(city_rows.items(), key=lambda item: (-len(item[1]), item[0][0]))[:8]
    sample_cities = "\n".join(
        f'<a href="/cities/{esc(city_list[0]["_city_slug"])}/">{esc(city)}, {esc(prov)}<span>{len(city_list)} listings</span></a>'
        for (city, prov), city_list in top_cities
    )
    badge_embed = f'''<a href="{SITE_URL}/" aria-label="Listed on Cat Groomers Canada">
  <img src="{SITE_URL}/assets/listed-on-cat-groomers-canada.svg" alt="Listed on Cat Groomers Canada" width="260" height="96">
</a>'''
    resource_link = f'''<a href="{SITE_URL}/">Cat Groomers Canada - find cat groomers near me across Canada</a>'''
    city_link = f'''<a href="{SITE_URL}/cities/toronto-on/">Cat groomers near me in Toronto</a>'''
    guide_link = f'''<a href="{SITE_URL}/guides/cat-groomers-near-me/">How to choose cat groomers near me</a>'''
    body = f"""<section class="subhero">
  <div class="shell narrow">
    <p class="crumb"><a href="/">Home</a></p>
    <h1>Link to {esc(SITE_NAME)}</h1>
    <p>Use these official links, badges and resource snippets when referencing the Canadian cat grooming directory from a grooming website, vet clinic resource page, shelter page, blog or local pet-care guide.</p>
  </div>
</section>
<section class="section">
  <div class="shell two-col">
    <article class="content-panel article">
      <h2>Official resource description</h2>
      <p>{esc(SITE_NAME)} is an independent Canadian directory for people searching for cat groomers near me, mobile cat grooming, local feline grooming services, weekend availability and provider details by city or province.</p>
      <p>Directory details are compiled from public business listings and provider websites. Pet owners should always confirm services, prices, hours and handling policies directly before booking.</p>

      <h2>General directory link</h2>
      <p>Best for national pet-care resource pages, Canadian cat owner guides, animal welfare resources and blog articles.</p>
      <textarea class="embed-code" readonly rows="3">{esc(resource_link)}</textarea>

      <h2>City resource link</h2>
      <p>Best for local shelters, vet clinics, cat rescues, neighbourhood groups and city-specific pet-care pages.</p>
      <textarea class="embed-code" readonly rows="3">{esc(city_link)}</textarea>

      <h2>Guide link</h2>
      <p>Best for educational articles about choosing a cat groomer, anxious cats, matting, mobile grooming or first-time grooming appointments.</p>
      <textarea class="embed-code" readonly rows="3">{esc(guide_link)}</textarea>

      <h2>Featured listing badge</h2>
      <p>Canadian grooming businesses listed in the directory can link to their own profile or to the homepage using the badge below. Replace the homepage URL with the business listing URL when linking to a specific profile.</p>
      <div class="badge-preview">
        <img src="/assets/listed-on-cat-groomers-canada.svg" alt="Listed on Cat Groomers Canada badge" width="260" height="96" loading="lazy">
      </div>
      <textarea class="embed-code" readonly rows="5">{esc(badge_embed)}</textarea>

      <h2>Editorial notes</h2>
      <ul class="check-list">
        <li>Please link naturally from pages where cat owners would benefit from a Canadian grooming directory.</li>
        <li>We do not require paid links, hidden links or keyword-stuffed anchor text.</li>
        <li>For listing corrections or removal requests, email <a href="mailto:{esc(SITE_EMAIL)}">{esc(SITE_EMAIL)}</a>.</li>
      </ul>
    </article>
    <aside class="sidebar">
      <div class="value-box">
        <h2>Recommended anchor text</h2>
        <div class="tag-cloud">
          <span>Cat Groomers Canada</span>
          <span>cat groomers near me</span>
          <span>Canadian cat grooming directory</span>
          <span>mobile cat grooming in Canada</span>
          <span>cat grooming resources</span>
        </div>
      </div>
      <div class="value-box">
        <h2>Popular local pages</h2>
        {sample_cities}
      </div>
      <div class="value-box">
        <h2>Directory scale</h2>
        <dl class="snapshot">
          <div><dt>Listings</dt><dd>{len(rows)}</dd></div>
          <div><dt>City pages</dt><dd>{len(city_rows)}</dd></div>
          <div><dt>Country</dt><dd>Canada</dd></div>
        </dl>
      </div>
    </aside>
  </div>
</section>"""
    write(
        "link-to-us/index.html",
        layout(
            f"Link to {SITE_NAME} | Cat Grooming Resource Badges",
            f"Official {SITE_NAME} badges, link snippets and resource descriptions for Canadian pet-care websites, cat groomers, shelters and local guides.",
            "/link-to-us/",
            body,
            [
                breadcrumb_schema([("Home", "/"), ("Link to us", "/link-to-us/")]),
                {
                    "@context": "https://schema.org",
                    "@type": "WebPage",
                    "name": f"Link to {SITE_NAME}",
                    "url": SITE_URL + "/link-to-us/",
                    "description": f"Official badges and link snippets for referencing {SITE_NAME}.",
                },
            ],
        ),
    )


def simple_page(path: str, title: str, description: str, content: str) -> None:
    body = f"""<section class="subhero">
  <div class="shell narrow">
    <p class="crumb"><a href="/">Home</a></p>
    <h1>{esc(title)}</h1>
    <p>{esc(description)}</p>
  </div>
</section>
<section class="section article"><div class="shell narrow">{content}</div></section>"""
    write(f"{path}/index.html", layout(f"{title} | {SITE_NAME}", description, f"/{path}/", body))


def make_policy_pages(rows: list[dict[str, str]], city_rows: dict[tuple[str, str], list[dict[str, str]]]) -> None:
    simple_page(
        "about",
        f"About {SITE_NAME}",
        "Learn how this independent Canadian cat grooming directory helps pet parents compare local providers.",
        f"""<p>{esc(SITE_NAME)} is an independent pet-care directory focused on helping people find and compare cat grooming options across Canada.</p><p>The directory currently includes {len(rows)} listings across {len(city_rows)} Canadian city pages. We organize public listing data into useful local pages with service signals, mobile indicators, booking details and source links.</p><p>The website was developed with support from <a href="/web-development/">{esc(NOCTURNAL_DEVS["name"])}</a>, a Toronto digital development company.</p><p>We are not a grooming salon and do not provide veterinary advice. Always confirm details with the provider before booking.</p>""",
    )
    simple_page(
        "editorial-policy",
        "Editorial policy",
        f"How {SITE_NAME} creates listing summaries, service signals and location pages.",
        """<p>Our pages are designed to add value beyond a raw business list. Listing summaries are generated from public business data, provider websites where available and structured directory signals such as hours, ratings, booking links, service terms, mobile indicators and accessibility details.</p><p>We label uncertain information conservatively. “Mobile” is used only when available text indicates mobile, in-home or house-call grooming. “Not indicated as mobile” means we did not find a clear signal.</p><p>Businesses can request corrections through the contact page. We may update or remove listings that are closed, inaccurate or no longer relevant to cat grooming.</p>""",
    )
    simple_page(
        "contact",
        "Contact",
        f"Contact {SITE_NAME} to suggest corrections, request updates or ask about the directory.",
        f"""<p>Email: <a href="mailto:{esc(SITE_EMAIL)}">{esc(SITE_EMAIL)}</a></p><p>Use this address for listing corrections, removal requests, business updates and editorial questions. Include the listing URL, business name and the corrected information.</p><h2>Website and technical support</h2><p>{esc(NOCTURNAL_DEVS["name"])} supports web development for this directory. For development inquiries, visit <a href="{esc(NOCTURNAL_DEVS["url"])}" rel="nofollow noopener">NocturnalDevs.com</a>, email <a href="mailto:{esc(NOCTURNAL_DEVS["email"])}">{esc(NOCTURNAL_DEVS["email"])}</a>, or call <a href="tel:{esc(NOCTURNAL_DEVS["tel"])}">{esc(NOCTURNAL_DEVS["phone"])}</a>.</p>""",
    )
    simple_page(
        "web-development",
        "Website by Nocturnal Devs",
        f"{SITE_NAME} was developed with support from Nocturnal Devs, a Toronto web and mobile app development company.",
        f"""<p><strong>{esc(NOCTURNAL_DEVS["name"])}</strong> provides web development, Android development and mobile app services for businesses that need modern digital products.</p><p>{esc(NOCTURNAL_DEVS["description"])}</p><p>{esc(NOCTURNAL_DEVS["tagline"])}</p><h2>Company details</h2><dl class="detail-table"><div><dt>Website</dt><dd><a href="{esc(NOCTURNAL_DEVS["url"])}" rel="nofollow noopener">www.nocturnaldevs.com</a></dd></div><div><dt>Email</dt><dd><a href="mailto:{esc(NOCTURNAL_DEVS["email"])}">{esc(NOCTURNAL_DEVS["email"])}</a></dd></div><div><dt>Phone</dt><dd><a href="tel:{esc(NOCTURNAL_DEVS["tel"])}">{esc(NOCTURNAL_DEVS["phone"])}</a></dd></div><div><dt>Location</dt><dd>{esc(NOCTURNAL_DEVS["address"])}</dd></div><div><dt>Hours</dt><dd>{esc(NOCTURNAL_DEVS["hours"])}</dd></div></dl><h2>Services</h2><ul><li>Responsive websites and web applications</li><li>SEO-friendly web development and performance optimization</li><li>Native Android applications</li><li>Cross-platform mobile apps for iOS and Android</li><li>Ongoing app maintenance and updates</li></ul>""",
    )
    simple_page(
        "add-your-business",
        "Add or update a grooming business",
        "Submit a Canadian cat grooming business for review or request corrections to an existing Cat Groomers Canada listing.",
        f"""<p>To add or update a listing, email <a href="mailto:{esc(SITE_EMAIL)}">{esc(SITE_EMAIL)}</a> with the business name, city, province, website, phone number, cat grooming services, mobile availability and booking link.</p><p>We review submissions before publishing so the directory remains useful for pet parents.</p>""",
    )
    simple_page(
        "privacy",
        "Privacy policy",
        f"Privacy information for visitors to {SITE_NAME}.",
        f"""<p>{esc(SITE_NAME)} does not ask visitors to create accounts. When you browse the site, ordinary technical data may be processed through hosting, security, analytics or diagnostic systems, including IP address, approximate location, browser type, device type, referring page, pages viewed, date and time of visit and error logs.</p>
<h2>Contact and correction requests</h2>
<p>If you email us about a listing correction, removal request or business update, we use the information you provide to review and respond to that request. This may include your name, email address, business name, listing URL and the corrected details you send.</p>
<h2>Analytics</h2>
<p>This site uses Firebase Analytics and Google Analytics to understand aggregate directory usage, such as pages visited, referring pages, device and browser information, approximate location, interaction events and visit timing. Analytics helps us improve city pages, listing quality, site speed and navigation.</p>
<p>Google Analytics may use cookies or similar technologies to measure visits and events. You can limit analytics cookies through your browser settings or Google's available privacy controls.</p>
<h2>Advertising and cookies</h2>
<p>If advertising is enabled on this website, third-party vendors, including Google, may use cookies or similar technologies to serve, measure and improve ads based on a user's prior visits to this and other websites. Google's advertising cookies help Google and its partners serve ads to visitors. Visitors can manage or opt out of personalized advertising through Google's ad settings and browser cookie controls.</p>
<p>Third-party ad technology providers may use cookies, web beacons or other identifiers to measure ad performance, prevent abuse, frequency-cap ads and personalize or limit advertising where permitted by law. Where consent is required, advertising features may be limited until consent choices are provided.</p>
<h2>External links</h2>
<p>Directory listings link to provider websites, booking pages, maps and review sources. Those external websites are controlled by third parties and may have their own privacy practices.</p>
<h2>Your choices</h2>
<p>You can block or delete cookies in your browser settings. You can also contact us to request a correction or removal of a directory listing that involves your business.</p>
<h2>Contact</h2>
<p>Contact <a href="mailto:{esc(SITE_EMAIL)}">{esc(SITE_EMAIL)}</a> with privacy questions, correction requests or listing removal requests.</p>""",
    )
    simple_page(
        "terms",
        "Terms of use",
        f"Read the terms for using {SITE_NAME}, including directory accuracy, external links, provider responsibility and booking verification.",
        """<p>This directory is provided for informational purposes. We do not guarantee that listing details, prices, hours, services or ratings are current. Contact each business directly before booking.</p><p>External links lead to third-party websites that we do not control. We are not responsible for appointments, payments, grooming outcomes or provider policies.</p>""",
    )


def make_sitemap_pages(rows: list[dict[str, str]], rows_by_province: dict[str, list[dict[str, str]]], city_rows: dict[tuple[str, str], list[dict[str, str]]]) -> list[str]:
    urls = [
        "/",
        "/provinces/",
        "/guides/cat-groomers-near-me/",
        "/guides/mobile-cat-grooming/",
        "/guides/cat-grooming-prices/",
        "/guides/prepare-your-cat-for-grooming/",
        "/about/",
        "/editorial-policy/",
        "/contact/",
        "/web-development/",
        "/link-to-us/",
        "/privacy/",
        "/terms/",
        "/add-your-business/",
        "/sitemap.html",
    ]
    urls += [f"/provinces/{code.lower()}/" for code in sorted(rows_by_province)]
    urls += [f"/cities/{rows[0]['_city_slug']}/" for rows in city_rows.values()]
    urls += [f"/listings/{row['_slug']}/" for row in rows]
    sitemap_items = "\n".join(f'<li><a href="{esc(url)}">{esc(url)}</a></li>' for url in urls)
    body = f"""<section class="subhero"><div class="shell"><h1>HTML sitemap</h1><p>All crawlable directory pages and guides.</p></div></section><section class="section"><div class="shell sitemap-list"><ul>{sitemap_items}</ul></div></section>"""
    write("sitemap.html", layout(f"HTML Sitemap | {SITE_NAME}", f"Browse every public province, city, guide and listing page on {SITE_NAME}.", "/sitemap.html", body))
    lastmod = dt.date.today().isoformat()
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url in urls:
        xml.append(f"  <url><loc>{esc(SITE_URL + url)}</loc><lastmod>{lastmod}</lastmod></url>")
    xml.append("</urlset>")
    write("sitemap.xml", "\n".join(xml))
    write(
        "robots.txt",
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
    )
    write("CNAME", "catgroomerscanada.ca\n")
    write(".nojekyll", "")
    write(
        "ads.txt",
        "# Add your Google AdSense publisher line after approval, for example:\n# google.com, pub-0000000000000000, DIRECT, f08c47fec0942fa0\n",
    )
    return urls


def make_assets(rows: list[dict[str, str]]) -> None:
    OUT.joinpath("assets").mkdir(parents=True, exist_ok=True)
    for filename in ("hero-cat-grooming.webp", "grooming-tools.webp", "location-map-texture.webp", "hero-social.jpg"):
        source = ASSET_SOURCE / filename
        if source.exists():
            shutil.copy2(source, OUT / "assets" / filename)
    write(
        "assets/logo.svg",
        """<svg xmlns="http://www.w3.org/2000/svg" width="520" height="128" viewBox="0 0 520 128" role="img" aria-labelledby="title desc">
<title id="title">Cat Groomers Canada</title><desc id="desc">Premium cat grooming directory logo with a cat, comb, maple leaf and location pin.</desc>
<g transform="translate(14 14)">
  <circle cx="50" cy="50" r="47" fill="#f7fbf8" stroke="#0b5345" stroke-width="5"/>
  <path d="M38 72c-11-5-18-15-18-28 0-18 14-31 31-31 7 0 13 2 18 5l8-10 3 21c4 5 6 11 6 18 0 22-19 40-44 40-9 0-17-2-24-6 8 0 15-3 20-9Z" fill="#0b5345"/>
  <path d="M36 30 26 13l20 8 14-11-2 20" fill="#0b5345"/>
  <circle cx="52" cy="42" r="2.9" fill="#f7fbf8"/>
  <path d="M61 54c-4 5-10 5-15 1" fill="none" stroke="#f7fbf8" stroke-width="3" stroke-linecap="round"/>
  <path d="M16 78c0-20 10-34 27-41" fill="none" stroke="#c9993a" stroke-width="7" stroke-linecap="round"/>
  <path d="M13 82h19M16 72h17M20 62h14M25 52h12" stroke="#c9993a" stroke-width="3" stroke-linecap="round"/>
  <path d="M82 63c0 12-13 24-13 24S56 75 56 63a13 13 0 1 1 26 0Z" fill="#c9993a"/>
  <circle cx="69" cy="63" r="5" fill="#fff"/>
  <path d="m77 31 5-9 4 9 10-2-6 8 8 6-10 1 1 10-8-6-8 6 2-10-10-2 8-5-6-8Z" fill="#ef806f"/>
</g>
<text x="126" y="56" fill="#102a21" font-family="Georgia, 'Times New Roman', serif" font-size="39" font-weight="700">Cat Groomers</text>
<text x="129" y="90" fill="#c9993a" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="800" letter-spacing="0">CANADA</text>
<path d="M126 69h88M327 69h76" stroke="#ef806f" stroke-width="2"/>
</svg>""",
    )
    write(
        "assets/logo-light.svg",
        """<svg xmlns="http://www.w3.org/2000/svg" width="520" height="128" viewBox="0 0 520 128" role="img" aria-labelledby="title">
<title id="title">Cat Groomers Canada</title>
<g transform="translate(14 14)">
  <circle cx="50" cy="50" r="47" fill="#173d30" stroke="#f0c164" stroke-width="5"/>
  <path d="M38 72c-11-5-18-15-18-28 0-18 14-31 31-31 7 0 13 2 18 5l8-10 3 21c4 5 6 11 6 18 0 22-19 40-44 40-9 0-17-2-24-6 8 0 15-3 20-9Z" fill="#ffffff"/>
  <path d="M36 30 26 13l20 8 14-11-2 20" fill="#ffffff"/>
  <circle cx="52" cy="42" r="2.9" fill="#173d30"/>
  <path d="M61 54c-4 5-10 5-15 1" fill="none" stroke="#173d30" stroke-width="3" stroke-linecap="round"/>
  <path d="M16 78c0-20 10-34 27-41" fill="none" stroke="#f0c164" stroke-width="7" stroke-linecap="round"/>
  <path d="M13 82h19M16 72h17M20 62h14M25 52h12" stroke="#f0c164" stroke-width="3" stroke-linecap="round"/>
  <path d="M82 63c0 12-13 24-13 24S56 75 56 63a13 13 0 1 1 26 0Z" fill="#f0c164"/>
  <circle cx="69" cy="63" r="5" fill="#173d30"/>
  <path d="m77 31 5-9 4 9 10-2-6 8 8 6-10 1 1 10-8-6-8 6 2-10-10-2 8-5-6-8Z" fill="#ef806f"/>
</g>
<text x="126" y="56" fill="#ffffff" font-family="Georgia, 'Times New Roman', serif" font-size="39" font-weight="700">Cat Groomers</text>
<text x="129" y="90" fill="#f0c164" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="800" letter-spacing="0">CANADA</text>
<path d="M126 69h88M327 69h76" stroke="#ef806f" stroke-width="2"/>
</svg>""",
    )
    write(
        "assets/favicon.svg",
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#0b5345"/><path d="M27 46c-7-3-12-10-12-18 0-12 9-20 20-20 5 0 9 1 12 4l6-7 2 14c3 3 4 7 4 12 0 15-13 26-29 26-6 0-11-1-16-4 5 0 10-2 13-7Z" fill="#fff"/><path d="M14 52c0-13 7-22 18-27" fill="none" stroke="#f0c164" stroke-width="5" stroke-linecap="round"/><path d="m47 16 3-6 3 6 7-2-4 6 5 4-7 1 1 7-6-4-5 4 1-7-7-1 6-4-4-6Z" fill="#ef806f"/></svg>""",
    )
    write(
        "assets/listed-on-cat-groomers-canada.svg",
        """<svg xmlns="http://www.w3.org/2000/svg" width="520" height="192" viewBox="0 0 520 192" role="img" aria-labelledby="title desc">
<title id="title">Listed on Cat Groomers Canada</title>
<desc id="desc">Official Cat Groomers Canada featured listing badge.</desc>
<rect width="520" height="192" rx="16" fill="#f7fbf8"/>
<rect x="8" y="8" width="504" height="176" rx="12" fill="#fff" stroke="#0b5345" stroke-width="4"/>
<g transform="translate(34 38)">
  <circle cx="56" cy="56" r="52" fill="#e7f4ef" stroke="#0b5345" stroke-width="5"/>
  <path d="M43 78c-12-6-20-17-20-31 0-19 15-33 33-33 8 0 14 2 20 6l9-11 3 23c4 5 7 12 7 19 0 24-21 43-48 43-10 0-19-3-26-7 9 0 16-3 22-9Z" fill="#0b5345"/>
  <path d="M40 31 29 13l22 8 15-12-2 22" fill="#0b5345"/>
  <circle cx="57" cy="45" r="3" fill="#f7fbf8"/>
  <path d="M66 58c-5 5-11 5-17 1" fill="none" stroke="#f7fbf8" stroke-width="3" stroke-linecap="round"/>
  <path d="M18 86c0-22 11-37 30-45" fill="none" stroke="#c9993a" stroke-width="7" stroke-linecap="round"/>
  <path d="M15 91h21M19 80h18M23 69h16M29 58h13" stroke="#c9993a" stroke-width="3" stroke-linecap="round"/>
  <path d="m88 34 6-11 5 11 12-3-7 9 9 7-12 2 2 12-10-7-9 7 2-12-12-2 9-7-7-9Z" fill="#ef806f"/>
</g>
<text x="152" y="72" fill="#102a21" font-family="Arial, Helvetica, sans-serif" font-size="22" font-weight="800" letter-spacing="0">LISTED ON</text>
<text x="152" y="115" fill="#0b5345" font-family="Georgia, 'Times New Roman', serif" font-size="42" font-weight="700">Cat Groomers</text>
<text x="155" y="148" fill="#c9993a" font-family="Arial, Helvetica, sans-serif" font-size="24" font-weight="900" letter-spacing="0">CANADA</text>
<path d="M152 126h94M374 126h60" stroke="#ef806f" stroke-width="3" stroke-linecap="round"/>
</svg>""",
    )
    write("assets/styles.css", CSS)
    write("assets/app.js", JS)
    write(
        "google05251ff21e56c321.html",
        "google-site-verification: google05251ff21e56c321.html\n",
    )
    write(
        "BingSiteAuth.xml",
        '<?xml version="1.0"?>\n<users>\n\t<user>96372FDF0734692CDE44727029667E5A</user>\n</users>\n',
    )
    write(
        "d344a8ddf93a65d4260f8521abc2360199ef167569796d97d858ea3ad9aaecf1.txt",
        "d344a8ddf93a65d4260f8521abc2360199ef167569796d97d858ea3ad9aaecf1\n",
    )
    data = [
        {
            "name": clean(r.get("name")),
            "address": clean(r.get("address")),
            "city": r["_city"],
            "province": r["_province"],
            "postalCode": clean(r.get("postal_code")),
            "latitude": coordinate_number(r.get("latitude")),
            "longitude": coordinate_number(r.get("longitude")),
            "rating": clean(r.get("rating")),
            "reviews": clean(r.get("reviews")),
            "mobile": clean(r.get("ccg_mobile_or_not")),
            "url": f"/listings/{r['_slug']}/",
            "services": clean(r.get("ccg_service_signals")),
            "description": truncate(site_copy(r.get("ccg_directory_description")), 360),
        }
        for r in rows
    ]
    write("data/listings.json", json.dumps(data, ensure_ascii=False))


CSS = r"""
:root{
  --green:#0b5345;
  --green-2:#0b3029;
  --mint:#e7f4ef;
  --sky:#eaf5f8;
  --gold:#c9993a;
  --coral:#ef806f;
  --ink:#10231d;
  --muted:#5d6b66;
  --line:#d7e5df;
  --soft:#f5faf8;
  --white:#fff;
  --shadow:0 18px 44px rgba(16,35,29,.12);
  --shadow-soft:0 10px 24px rgba(16,35,29,.08);
  --radius:8px;
  --shell:min(1160px,calc(100vw - 32px));
  font-family:Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  color:var(--ink);
  background:#fff;
}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{scroll-behavior:smooth}
body{margin:0;background:var(--white);line-height:1.55;color:var(--ink)}
a{color:inherit}
img{max-width:100%;display:block}
.shell{width:var(--shell);margin-inline:auto}
.narrow{max-width:820px}
.skip-link{position:absolute;left:-999px;top:10px;background:#fff;padding:10px;z-index:30}
.skip-link:focus{left:10px}
.site-header{position:sticky;top:0;z-index:20;background:rgba(255,255,255,.96);backdrop-filter:blur(16px);border-bottom:1px solid rgba(215,229,223,.86)}
.nav-shell{display:flex;align-items:center;justify-content:space-between;gap:24px;min-height:82px}
.brand{display:inline-flex;align-items:center;text-decoration:none;flex:0 0 auto}
.brand img{height:64px;width:auto;max-width:260px}
.site-nav{display:flex;align-items:center;gap:24px;font-weight:800;font-size:14px;color:#213b33}
.site-nav a{text-decoration:none}
.site-nav a:hover{color:var(--green)}
.nav-toggle{display:none}
.hero{position:relative;overflow:hidden;padding:70px 0 54px;background:linear-gradient(100deg,#f7fbf8 0%,#f7fbf8 42%,#edf7fa 100%)}
.hero:before{content:"";position:absolute;inset:0;background:url("/assets/location-map-texture.webp") center/cover no-repeat;opacity:.18;pointer-events:none}
.hero-grid{position:relative;display:grid;grid-template-columns:minmax(0,1fr) minmax(450px,1.05fr);gap:46px;align-items:start}
.hero-copy-wrap{position:relative;z-index:1}
.hero h1,.subhero h1,.listing-hero h1{font-family:Georgia,"Times New Roman",serif;font-size:60px;line-height:1;letter-spacing:0;margin:0 0 22px;color:#093d34}
.subhero h1{font-size:54px;max-width:920px}
.hero-copy,.subhero p{font-size:19px;color:#44564f;max-width:720px;margin:0}
.hero-media{margin:0;position:relative;min-height:520px;border-radius:var(--radius);overflow:hidden;box-shadow:var(--shadow);background:#dcebe7}
.hero-media img{width:100%;height:100%;min-height:520px;object-fit:cover}
.hero-media figcaption{position:absolute;left:18px;bottom:18px;display:grid;gap:2px;max-width:320px;padding:14px 16px;border-radius:var(--radius);background:rgba(255,255,255,.92);box-shadow:var(--shadow-soft);backdrop-filter:blur(10px)}
.hero-media strong{font-size:16px;color:#0b5345}
.hero-media span{font-size:13px;color:var(--muted)}
.search-panel{background:rgba(255,255,255,.96);border:1px solid rgba(215,229,223,.98);box-shadow:var(--shadow);border-radius:var(--radius);padding:20px;margin-top:28px;max-width:610px}
.search-label{display:block;font-weight:900;font-size:14px;margin-bottom:10px;color:#173d30}
.search-row{display:grid;grid-template-columns:1fr 190px;gap:12px}
.search-row input,.search-row select,.location-row select{width:100%;height:50px;border:1px solid var(--line);border-radius:var(--radius);padding:0 14px;font:inherit;font-size:15px;background:#fff;color:var(--ink)}
.search-row input:focus,.search-row select:focus,.location-row select:focus{outline:3px solid rgba(11,83,69,.16);border-color:var(--green)}
.location-row{display:grid;grid-template-columns:minmax(190px,auto) 170px minmax(0,auto);align-items:center;gap:10px;margin-top:12px}
.location-button{gap:8px;white-space:nowrap}
.location-button[disabled]{opacity:.72;cursor:wait}
.location-row select{height:46px}
.location-clear{min-height:46px;color:var(--green)}
.location-status{min-height:20px;margin:8px 0 0;color:var(--muted);font-size:13px}
.check-line{display:flex;align-items:center;gap:9px;margin-top:12px;color:#44564f;font-weight:700;font-size:14px}
.check-line input{width:18px;height:18px;accent-color:var(--green)}
.search-actions{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin-top:16px}
.quiet-link{font-weight:800;color:#0b5345;text-decoration:none;border-bottom:1px solid rgba(11,83,69,.28)}
.quiet-link:hover{border-bottom-color:var(--green)}
.live-results{margin-top:14px;display:grid;gap:10px;max-width:610px}
.result-item{display:block;border:1px solid var(--line);border-radius:var(--radius);padding:12px 14px;background:#fff;box-shadow:var(--shadow-soft);text-decoration:none;transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease}
.result-item:hover{transform:translateY(-1px);border-color:rgba(11,83,69,.45);box-shadow:0 18px 42px rgba(26,49,41,.12)}
.result-item:focus-visible{outline:3px solid rgba(11,83,69,.2);outline-offset:3px}
.result-item strong{display:block;font-weight:900;color:var(--green);text-decoration:none}
.result-item span{display:block;color:var(--muted);font-size:14px}
.result-item .distance-line{color:var(--green);font-weight:900}
.trust-strip{background:#0d3d34;color:#fff;border-top:1px solid rgba(255,255,255,.18);border-bottom:1px solid rgba(255,255,255,.08)}
.trust-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;padding:18px 0}
.trust-grid div{padding:14px 22px;border-right:1px solid rgba(255,255,255,.16)}
.trust-grid div:last-child{border-right:0}
.trust-grid strong{display:block;font-family:Georgia,"Times New Roman",serif;font-size:34px;line-height:1;color:#f0c164}
  .trust-grid span{display:block;font-size:13px;color:#d7eee6;font-weight:800;text-transform:uppercase;letter-spacing:0;margin-top:5px}
.section{padding:72px 0}
.section.alt{background:linear-gradient(180deg,#f6fbf8,#eef8f4)}
.section-head{display:flex;justify-content:space-between;gap:24px;align-items:end;margin-bottom:26px}
.section-head h2,.section h2{font-family:Georgia,"Times New Roman",serif;font-size:42px;line-height:1.05;letter-spacing:0;margin:0 0 8px;color:#123a31}
.section-head p{color:var(--muted);max-width:600px;margin:0}
.province-band{background-image:linear-gradient(rgba(255,255,255,.72),rgba(255,255,255,.9)),url("/assets/location-map-texture.webp");background-size:cover;background-position:center}
.province-grid{display:grid;grid-template-columns:repeat(5,1fr);gap:14px}
.province-card{display:block;border:1px solid rgba(215,229,223,.95);border-radius:var(--radius);padding:18px;text-decoration:none;background:rgba(255,255,255,.92);box-shadow:0 1px 0 rgba(16,35,29,.03);transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease}
.province-card:hover{transform:translateY(-2px);border-color:rgba(11,83,69,.45);box-shadow:var(--shadow-soft)}
.province-card strong{display:block;font-size:18px;color:#113d34}
.province-card span{color:var(--muted);font-size:14px}
.split{display:grid;grid-template-columns:minmax(0,1.08fr) minmax(340px,.92fr);gap:34px;align-items:start}
.two-col{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:32px;align-items:start}
.city-list{display:grid;grid-template-columns:repeat(3,1fr);gap:10px 16px;margin-top:22px}
.city-list a,.value-box a{display:flex;justify-content:space-between;gap:12px;text-decoration:none;border-bottom:1px solid var(--line);padding:10px 0;font-weight:800;color:#183d35}
.city-list a span,.value-box a span{color:var(--muted);font-weight:700}
.value-box,.content-panel{border:1px solid var(--line);border-radius:var(--radius);background:#fff;box-shadow:var(--shadow-soft);padding:28px}
.value-box h2{margin-top:0}
.guide-image-card{overflow:hidden;padding:0}
.guide-image-card img{width:100%;height:250px;object-fit:cover}
.guide-image-card h2,.guide-image-card p,.guide-image-card .button{margin-left:24px;margin-right:24px}
.guide-image-card h2{margin-top:22px}
.guide-image-card .button{margin-bottom:24px}
.button{display:inline-flex;align-items:center;justify-content:center;min-height:44px;border-radius:var(--radius);padding:0 18px;background:var(--green);color:#fff;text-decoration:none;font-weight:900;border:1px solid var(--green);box-shadow:none;cursor:pointer;font-size:14px}
.button:hover{background:#073f35;border-color:#073f35}
.button.secondary{background:#fff;color:var(--green)}
.button.secondary:hover{background:#f3faf7}
.button.ghost{background:transparent;color:var(--green);box-shadow:none}
.card-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
.listing-stack{display:grid;gap:18px}
.listing-card{display:grid;grid-template-columns:160px 1fr;gap:18px;border:1px solid var(--line);border-radius:var(--radius);background:#fff;overflow:hidden;box-shadow:var(--shadow-soft)}
.card-grid .listing-card{grid-template-columns:1fr}
.listing-image{display:block;min-height:150px;background:var(--soft);text-decoration:none}
.listing-image img{width:100%;height:100%;object-fit:cover;aspect-ratio:4/3}
.image-fallback{display:grid;place-items:center;height:100%;min-height:150px;background:linear-gradient(135deg,#0b5345,#c9993a);color:#fff;font-weight:900}
.image-fallback.large{min-height:360px}
.hidden-fallback{display:none}
.listing-body{padding:17px}
.meta-line{color:var(--green);font-weight:900;font-size:13px;margin:0 0 5px}
.listing-body h3{font-size:22px;line-height:1.1;margin:0 0 10px;color:#123a31}
.listing-body h3 a{text-decoration:none}
.listing-body p{color:var(--muted);margin-bottom:10px}
.signal-list{display:grid;gap:6px;margin:12px 0}
.signal-list div{display:flex;gap:8px}
.signal-list dt{font-weight:900;color:#173d30}
.signal-list dd{margin:0;color:var(--muted)}
.service-line{font-size:14px}
.guide-band{background:#143d33;color:#fff;background-image:linear-gradient(135deg,#143d33,#0b3029)}
.guide-grid{display:grid;grid-template-columns:1fr 1fr;gap:34px}
.guide-grid p{color:#dbe8e1}
.guide-grid .button.secondary{border-color:#fff}
.subhero{padding:56px 0;background:linear-gradient(180deg,#f6fbf8,#eef8f4);border-bottom:1px solid var(--line)}
.crumb{font-size:14px;color:var(--muted);font-weight:800}
.crumb a{text-decoration:none;color:var(--green)}
.listing-hero{padding:56px 0;background:linear-gradient(180deg,#f6fbf8,#fff)}
.listing-hero-grid{display:grid;grid-template-columns:minmax(0,1fr) 420px;gap:34px;align-items:center}
.listing-hero h1{font-size:54px;margin-bottom:18px}
.listing-photo{border-radius:var(--radius);overflow:hidden;border:1px solid var(--line);box-shadow:var(--shadow)}
.listing-photo img{width:100%;height:360px;object-fit:cover}
.action-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}
.sidebar{display:grid;gap:18px;position:sticky;top:104px}
.detail-table{display:grid;gap:0;border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
.detail-table div,.snapshot div{display:grid;grid-template-columns:160px 1fr;border-bottom:1px solid var(--line)}
.detail-table div:last-child,.snapshot div:last-child{border-bottom:0}
.detail-table dt,.detail-table dd,.snapshot dt,.snapshot dd{padding:12px;margin:0}
.detail-table dt,.snapshot dt{font-weight:900;background:var(--soft);color:#153d34}
.tag-cloud{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 26px}
.tag-cloud span{border:1px solid var(--line);border-radius:999px;padding:8px 12px;background:#fff;font-size:14px}
.tag-cloud.muted span{background:var(--soft)}
.embed-code{width:100%;min-height:94px;border:1px solid var(--line);border-radius:var(--radius);padding:14px;background:#f8fbfa;color:#173d30;font:14px/1.45 ui-monospace,SFMono-Regular,Menlo,Monaco,Consolas,"Liberation Mono",monospace;resize:vertical}
.badge-preview{display:inline-flex;align-items:center;justify-content:center;border:1px solid var(--line);border-radius:var(--radius);padding:18px;background:#fff;box-shadow:var(--shadow-soft);margin:6px 0 14px}
.article p,.article li{font-size:18px;color:#31443d}
.article h2{margin-top:34px}
.check-list{padding-left:20px}
.check-list li{margin:10px 0}
.faq details{border:1px solid var(--line);border-radius:var(--radius);padding:16px;margin:10px 0;background:#fff}
.faq summary{font-weight:900;cursor:pointer}
.sitemap-list ul{columns:3}
.site-footer{background:#102a21;color:#dbe8e1;padding:50px 0 20px}
.footer-grid{display:grid;grid-template-columns:minmax(240px,1.4fr) repeat(4,minmax(140px,1fr));gap:28px}
.site-footer img{max-width:260px;height:auto}
.site-footer h2{font-size:16px;color:#fff;margin-top:0}
.site-footer a{display:block;color:#dbe8e1;text-decoration:none;margin:8px 0}
.site-footer a:hover{color:#fff}
.copyright{border-top:1px solid rgba(255,255,255,.16);margin-top:28px;padding-top:18px;font-size:14px;color:#b8c9c1}
@media (max-width:980px){
  .nav-toggle{display:inline-flex;border:1px solid var(--line);background:#fff;border-radius:var(--radius);height:42px;padding:0 14px;font-weight:900}
  .site-nav{display:none;position:absolute;left:16px;right:16px;top:82px;background:#fff;border:1px solid var(--line);border-radius:var(--radius);padding:16px;box-shadow:var(--shadow);flex-direction:column;align-items:flex-start}
  .site-nav.open{display:flex}
  .hero{padding-top:46px}
  .hero-grid,.split,.two-col,.listing-hero-grid,.guide-grid{grid-template-columns:1fr}
  .hero h1,.subhero h1{font-size:56px}
  .hero-media{min-height:360px}
  .hero-media img{min-height:360px}
  .province-grid,.card-grid,.city-list{grid-template-columns:1fr 1fr}
  .trust-grid{grid-template-columns:1fr 1fr}
  .trust-grid div:nth-child(2){border-right:0}
  .sidebar{position:static}
  .search-row,.location-row{grid-template-columns:1fr}
  .location-clear{justify-self:start}
  .listing-card{grid-template-columns:1fr}
  .footer-grid{grid-template-columns:1fr 1fr}
  .sitemap-list ul{columns:1}
}
@media (max-width:600px){
  :root{--shell:calc(100vw - 24px)}
  .nav-shell{min-height:76px}
  .brand img{height:54px;max-width:220px}
  .hero h1,.subhero h1{font-size:42px}
  .listing-hero h1{font-size:38px}
  .hero-copy,.subhero p{font-size:17px}
  .search-panel{padding:16px}
  .hero-media{min-height:280px}
  .hero-media img{min-height:280px}
  .hero-media figcaption{position:static;border-radius:0;max-width:none}
  .trust-grid,.province-grid,.card-grid,.city-list,.footer-grid{grid-template-columns:1fr}
  .trust-grid div{border-right:0;border-bottom:1px solid rgba(255,255,255,.16)}
  .trust-grid div:last-child{border-bottom:0}
  .section{padding:48px 0}
  .section-head{display:block}
  .section-head h2,.section h2{font-size:32px}
  .detail-table div,.snapshot div{grid-template-columns:1fr}
  .listing-photo img{height:260px}
}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  .province-card,.result-item{transition:none}
}
"""


JS = r"""
const navToggle = document.querySelector('.nav-toggle');
const nav = document.querySelector('.site-nav');
if (navToggle && nav) {
  navToggle.addEventListener('click', () => {
    const open = nav.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', String(open));
  });
}

const search = document.querySelector('#site-search');
const province = document.querySelector('#province-filter');
const mobileOnly = document.querySelector('#mobile-only');
const useLocation = document.querySelector('#use-location');
const clearLocation = document.querySelector('#clear-location');
const radiusFilter = document.querySelector('#radius-filter');
const locationStatus = document.querySelector('#location-status');
const results = document.querySelector('#search-results');
let listings = [];
let userLocation = null;

function setLocationStatus(message) {
  if (locationStatus) locationStatus.textContent = message;
}

function hasCoordinates(item) {
  return Number.isFinite(item.latitude) && Number.isFinite(item.longitude);
}

function distanceKm(from, item) {
  if (!from || !hasCoordinates(item)) return null;
  const earthRadiusKm = 6371;
  const lat1 = from.latitude * Math.PI / 180;
  const lat2 = item.latitude * Math.PI / 180;
  const dLat = (item.latitude - from.latitude) * Math.PI / 180;
  const dLng = (item.longitude - from.longitude) * Math.PI / 180;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2;
  return earthRadiusKm * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatDistance(distance) {
  if (!Number.isFinite(distance)) return '';
  if (distance < 10) return `${distance.toFixed(1)} km away`;
  return `${Math.round(distance)} km away`;
}

async function loadListings() {
  if (!search || !results) return;
  try {
    const response = await fetch('/data/listings.json');
    listings = await response.json();
    const params = new URLSearchParams(window.location.search);
    if (params.get('q')) search.value = params.get('q');
    renderResults();
  } catch (error) {
    results.innerHTML = '<p class="result-item">Search data could not load. Browse by province instead.</p>';
  }
}

function renderResults() {
  const q = (search?.value || '').trim().toLowerCase();
  const prov = province?.value || '';
  const wantMobile = Boolean(mobileOnly?.checked);
  const radius = radiusFilter?.value ? Number(radiusFilter.value) : null;
  if (!q && !prov && !wantMobile && !userLocation) {
    results.innerHTML = '';
    return;
  }
  const matches = listings.filter(item => {
    const distance = distanceKm(userLocation, item);
    item.distanceKm = distance;
    const haystack = `${item.name} ${item.address || ''} ${item.city} ${item.province} ${item.postalCode || ''} ${item.services} ${item.description}`.toLowerCase();
    if (q && !haystack.includes(q)) return false;
    if (prov && item.province !== prov) return false;
    if (wantMobile && item.mobile !== 'Mobile') return false;
    if (userLocation && radius && (!Number.isFinite(distance) || distance > radius)) return false;
    return true;
  }).sort((a, b) => {
    if (userLocation) {
      const aDistance = Number.isFinite(a.distanceKm) ? a.distanceKm : Infinity;
      const bDistance = Number.isFinite(b.distanceKm) ? b.distanceKm : Infinity;
      if (aDistance !== bDistance) return aDistance - bDistance;
    }
    const aRating = Number(a.rating) || 0;
    const bRating = Number(b.rating) || 0;
    const aReviews = Number(a.reviews) || 0;
    const bReviews = Number(b.reviews) || 0;
    return bRating - aRating || bReviews - aReviews;
  }).slice(0, 12);
  if (!matches.length) {
    const radiusText = userLocation && radius ? ` within ${radius} km` : '';
    results.innerHTML = `<p class="result-item">No matching listings${radiusText}. Try a larger radius, nearby city or province filter.</p>`;
    return;
  }
  results.innerHTML = matches.map(item => `
    <a class="result-item" href="${item.url}">
      <strong>${item.name}</strong>
      ${Number.isFinite(item.distanceKm) ? `<span class="distance-line">${formatDistance(item.distanceKm)}</span>` : ''}
      <span>${item.city}, ${item.province} · ${item.mobile} · ${item.rating || 'No rating'} stars · ${item.reviews || 0} reviews</span>
    </a>
  `).join('');
}

function requestUserLocation() {
  if (!navigator.geolocation || !window.isSecureContext) {
    setLocationStatus('Location needs HTTPS. Search by city or postal code until secure browsing is active.');
    return;
  }
  useLocation.disabled = true;
  setLocationStatus('Finding your location...');
  navigator.geolocation.getCurrentPosition(
    position => {
      userLocation = {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
      };
      useLocation.disabled = false;
      clearLocation.hidden = false;
      const radius = radiusFilter?.value || 'all distances';
      setLocationStatus(radius === 'all distances' ? 'Showing closest cat groomers first.' : `Showing cat groomers within ${radius} km.`);
      renderResults();
    },
    () => {
      useLocation.disabled = false;
      setLocationStatus('Location was not shared. Search by city or postal code instead.');
    },
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 }
  );
}

[search, province, mobileOnly, radiusFilter].forEach(control => control?.addEventListener('input', () => {
  if (userLocation) {
    const radius = radiusFilter?.value || 'all distances';
    setLocationStatus(radius === 'all distances' ? 'Showing closest cat groomers first.' : `Showing cat groomers within ${radius} km.`);
  }
  renderResults();
}));
useLocation?.addEventListener('click', requestUserLocation);
clearLocation?.addEventListener('click', () => {
  userLocation = null;
  clearLocation.hidden = true;
  setLocationStatus('Location sorting off.');
  renderResults();
});
loadListings();
"""


def main() -> None:
    rows = read_rows()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    rows_by_province: dict[str, list[dict[str, str]]] = defaultdict(list)
    city_rows: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        rows_by_province[row["_province"]].append(row)
        city_rows[(row["_city"], row["_province"])].append(row)

    make_assets(rows)
    make_home(rows, rows_by_province, city_rows)
    make_province_index(rows_by_province)
    make_province_pages(rows_by_province, city_rows)
    make_city_pages(city_rows)
    make_listing_pages(rows, city_rows)
    make_guides()
    make_policy_pages(rows, city_rows)
    make_link_to_us_page(rows, city_rows)
    urls = make_sitemap_pages(rows, rows_by_province, city_rows)
    print(json.dumps({"rows": len(rows), "pages": len(urls), "cities": len(city_rows), "out": str(OUT)}, indent=2))


if __name__ == "__main__":
    main()
