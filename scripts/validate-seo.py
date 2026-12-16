#!/usr/bin/env python3
"""Validate generated structured data, canonical metadata and sitemap coverage."""
import json
import re
import os
from datetime import date
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "_site"
BASE = os.environ.get("PIXEL_SITE_BASE_URL", "https://pixelfrancophone.github.io/pixel-francophone").rstrip("/")
CLEAN_HTML_URLS = BASE.endswith(".pages.dev")

def public_page_url(rel):
    """Match the canonical URL rules used by generate-seo.py."""
    if rel == "index.html":
        return BASE + "/"
    path = rel[:-5] if CLEAN_HTML_URLS and rel.endswith(".html") else rel
    return BASE + "/" + path
PUBLIC = (
    "index.html", "actualites.html", "mises-a-jour-gta-6.html",
    "guides.html", "cartes.html", "carte-leonida.html",
    "personnages.html", "apropos.html", "mentions-legales.html", "contact.html",
    "plan-du-site.html",
)
ATLAS_ROUTES = ("", "about/", "documentation/", "credits/", "contributing/", "changelog/", "licenses/")

NOINDEX = (
    "compte.html", "profil.html", "abonnements.html", "abonnes.html",
    "fil-activite.html", "communaute.html", "article.html",
)

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonicals, self.robots, self.og_urls = [], [], []
        self.titles = self.descriptions = 0
        self.in_head = False
        self.in_jsonld, self.buffer, self.blocks = False, [], []

    def handle_starttag(self, tag, attrs):
        attrs, tag = dict(attrs), tag.lower()
        if tag == "head":
            self.in_head = True
        if self.in_head:
            if tag == "link" and attrs.get("rel", "").lower() == "canonical":
                self.canonicals.append(attrs.get("href", ""))
            elif tag == "meta":
                name = attrs.get("name", "").lower()
                if attrs.get("property", "").lower() == "og:url":
                    self.og_urls.append(attrs.get("content", ""))
                if name == "robots":
                    self.robots.append(attrs.get("content", "").lower())
                elif name == "description" and attrs.get("content", "").strip():
                    self.descriptions += 1
            elif tag == "title":
                self.titles += 1
        if tag == "script":
            self.in_jsonld = attrs.get("type", "").lower() == "application/ld+json"
            if self.in_jsonld:
                self.buffer = []

    def handle_data(self, data):
        if self.in_jsonld:
            self.buffer.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "script" and self.in_jsonld:
            self.blocks.append("".join(self.buffer))
            self.in_jsonld, self.buffer = False, []
        elif tag == "head":
            self.in_head = False

def fail(message):
    raise SystemExit("SEO validation failed: " + message)

if not ROOT.is_dir():
    fail(f"generated site directory not found: {ROOT}")

# Guard against accidental truncation of the interactive Leonida map page.
map_page = ROOT / "carte-leonida.html"
if not map_page.is_file():
    fail("interactive Leonida map page is missing")
map_html = map_page.read_text(encoding="utf-8")
required_map_features = (
    "const map=L.map('map'",
    "mapFilters",
    "mapNearby",
    "mapMeasure",
    "exportMapBackup",
    "importMapBackup",
    "initCloudSync",
    "renderWeapons.importState",
    "renderWaink.importState",
)
missing_map_features = [feature for feature in required_map_features if feature not in map_html]
if missing_map_features:
    fail("interactive Leonida map is missing expected features: " + ", ".join(missing_map_features))

canonical_urls = set()
for rel in PUBLIC:
    page = ROOT / rel
    if not page.is_file():
        fail(f"public page is missing: {rel}")
    parser = PageParser()
    parser.feed(page.read_text(encoding="utf-8"))
    expected = public_page_url(rel)
    if parser.canonicals != [expected]:
        fail(f"{rel}: expected exactly one canonical {expected!r}, got {parser.canonicals!r}")
    if parser.titles != 1 or parser.descriptions != 1:
        fail(f"{rel}: expected exactly one title and one non-empty meta description")
    if any("noindex" in value for value in parser.robots):
        fail(f"{rel}: public page is marked noindex")
    canonical_urls.add(expected)

for rel in NOINDEX:
    page = ROOT / rel
    if page.is_file():
        parser = PageParser()
        parser.feed(page.read_text(encoding="utf-8"))
        if not any("noindex" in value for value in parser.robots):
            fail(f"{rel}: expected a noindex robots directive")

articles_file = ROOT / "content" / "articles.json"
if not articles_file.is_file():
    fail("content/articles.json is missing from generated site")
articles = json.loads(articles_file.read_text(encoding="utf-8"))
slugs = [a.get("slug") for a in articles if a.get("published") is True]
if any(not slug for slug in slugs) or len(slugs) != len(set(slugs)):
    fail("published articles contain an empty or duplicate slug")

for article in (a for a in articles if a.get("published") is True):
    slug = article["slug"]
    try:
        published_date = date.fromisoformat(article.get("date", ""))
    except (TypeError, ValueError):
        fail(f"{slug}: missing or invalid publication date")
    modified = article.get("updated")
    if modified:
        try:
            modified_date = date.fromisoformat(modified)
        except (TypeError, ValueError):
            fail(f"{slug}: invalid updated date")
        if modified_date < published_date:
            fail(f"{slug}: updated date is earlier than publication date")
    if article.get("type") == "news" and not (article.get("sourceUrl") or article.get("sourceLinks")):
        fail(f"{slug}: news article has no source reference")
    for source in article.get("sourceLinks") or []:
        if not source.get("label") or not re.match(r"^https://", source.get("url", ""), re.I):
            fail(f"{slug}: sourceLinks entries require a label and HTTPS URL")
    source_url = article.get("sourceUrl")
    if source_url and not re.match(r"^https://", source_url, re.I):
        fail(f"{slug}: sourceUrl must use HTTPS")

for route in ATLAS_ROUTES:
    page = ROOT / "atlas" / route / "index.html"
    if not page.is_file():
        fail(f"Atlas public route is missing: atlas/{route}index.html")
    parser = PageParser()
    parser.feed(page.read_text(encoding="utf-8"))
    expected = BASE + "/atlas/" + route
    if parser.canonicals != [expected]:
        fail(f"Atlas route {route!r}: expected exactly one canonical {expected!r}")
    if parser.og_urls != [expected]:
        fail(f"Atlas route {route!r}: expected exactly one og:url {expected!r}")
    if not any("index" in value and "noindex" not in value for value in parser.robots):
        fail(f"Atlas route {route!r}: expected an indexable robots directive")
    canonical_urls.add(expected)

html_sitemap = ROOT / "plan-du-site.html"
if not html_sitemap.is_file():
    fail("crawlable HTML sitemap is missing")
html_sitemap_text = html_sitemap.read_text(encoding="utf-8")
for slug in slugs:
    if f"{BASE}/articles/{slug}/" not in html_sitemap_text:
        fail(f"HTML sitemap is missing published article: {slug}")
for route in ATLAS_ROUTES:
    expected = BASE + "/atlas/" + route
    if expected not in html_sitemap_text:
        fail(f"HTML sitemap is missing Atlas route: {route}")

for slug in slugs:
    page = ROOT / "articles" / slug / "index.html"
    if not page.is_file():
        fail(f"static article page is missing: {slug}")
    parser = PageParser()
    parser.feed(page.read_text(encoding="utf-8"))
    expected = f"{BASE}/articles/{slug}/"
    if parser.canonicals != [expected]:
        fail(f"article {slug}: expected exactly one canonical {expected!r}")
    if any("noindex" in value for value in parser.robots):
        fail(f"article {slug}: page is marked noindex")
    canonical_urls.add(expected)

checked_jsonld = 0
for page in ROOT.rglob("*.html"):
    parser = PageParser()
    parser.feed(page.read_text(encoding="utf-8"))
    for index, block in enumerate(parser.blocks, 1):
        try:
            json.loads(block)
        except json.JSONDecodeError as error:
            fail(f"invalid JSON-LD in {page.relative_to(ROOT)} block {index}: {error}")
        checked_jsonld += 1
if checked_jsonld == 0:
    fail("no JSON-LD blocks found in generated HTML")

sitemap_path = ROOT / "sitemap.xml"
if not sitemap_path.is_file():
    fail("sitemap.xml is missing")
try:
    sitemap_root = ET.parse(sitemap_path).getroot()
except ET.ParseError as error:
    fail(f"sitemap.xml is not valid XML: {error}")
ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
sitemap_urls = [
    node.text.strip() for node in sitemap_root.findall(".//sm:loc", ns)
    if node.text and node.text.strip()
]
if not sitemap_urls:
    fail("sitemap.xml contains no URL entries")
if len(sitemap_urls) != len(set(sitemap_urls)):
    fail("sitemap.xml contains duplicate URL entries")
for url in sitemap_urls:
    if not re.match(r"^https://[^/?#]+/[^?#]*$", url):
        fail(f"sitemap URL is not an absolute clean HTTPS URL: {url}")
missing = sorted(canonical_urls - set(sitemap_urls))
if missing:
    fail("canonical public pages missing from sitemap.xml: " + ", ".join(missing))
unexpected = sorted(set(sitemap_urls) - canonical_urls)
if unexpected:
    fail("sitemap.xml contains non-canonical or non-public URLs: " + ", ".join(unexpected))

robots_path = ROOT / "robots.txt"
if not robots_path.is_file():
    fail("robots.txt is missing")
robots_text = robots_path.read_text(encoding="utf-8")
if robots_text.splitlines().count(f"Sitemap: {BASE}/sitemap.xml") != 1:
    fail("robots.txt must reference the canonical sitemap.xml exactly once")
if any(line.startswith("Sitemap: ") and line != f"Sitemap: {BASE}/sitemap.xml" for line in robots_text.splitlines()):
    fail("robots.txt must not advertise alternate sitemaps")
# The plain-text sitemap is an intentional fallback for crawlers that fail
# to process the XML endpoint. Keep both files synchronized and complete.
text_sitemap_path = ROOT / "sitemap.txt"
if not text_sitemap_path.is_file():
    fail("sitemap.txt fallback is missing")
text_sitemap_urls = [
    line.strip() for line in text_sitemap_path.read_text(encoding="utf-8").splitlines()
    if line.strip()
]
if not text_sitemap_urls:
    fail("sitemap.txt contains no URL entries")
if len(text_sitemap_urls) != len(set(text_sitemap_urls)):
    fail("sitemap.txt contains duplicate URL entries")
for url in text_sitemap_urls:
    if not re.match(r"^https://[^/?#]+/[^?#]*$", url):
        fail(f"text sitemap URL is not an absolute clean HTTPS URL: {url}")
if set(text_sitemap_urls) != set(sitemap_urls):
    fail("sitemap.txt and sitemap.xml do not contain the same URL set")
if (ROOT / "sitemap-index.xml").exists():
    fail("unexpected sitemap-index.xml must not be published")
alternate_sitemap = ROOT / "sitemap-pixel.xml"
if not alternate_sitemap.is_file():
    fail("sitemap-pixel.xml alternate endpoint is missing")
try:
    alternate_root = ET.parse(alternate_sitemap).getroot()
except ET.ParseError as error:
    fail(f"sitemap-pixel.xml is not valid XML: {error}")
alternate_urls = [
    node.text.strip() for node in alternate_root.findall(".//sm:loc", ns)
    if node.text and node.text.strip()
]
if alternate_urls != sitemap_urls:
    fail("sitemap-pixel.xml must contain the same ordered URLs as sitemap.xml")

print(
    f"SEO validation passed: {len(PUBLIC)} public pages, {len(slugs)} static articles, "
    f"{len(ATLAS_ROUTES)} Atlas routes, {len(sitemap_urls)} sitemap URLs, {checked_jsonld} JSON-LD blocks."
)
