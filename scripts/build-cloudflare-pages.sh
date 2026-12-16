#!/usr/bin/env bash
set -Eeuo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

# The production Pages hostname is deliberately fixed: preview builds must not
# publish preview URLs as canonical URLs or in the sitemap.
export PIXEL_SITE_BASE_URL="${PIXEL_SITE_BASE_URL:-https://pixel-francophone.pages.dev}"
export PIXEL_SITE_ORIGIN="${PIXEL_SITE_ORIGIN:-$PIXEL_SITE_BASE_URL}"
export ATLAS_BASE_PATH="/atlas/"

rm -rf _site atlas-source
mkdir -p _site
tar --exclude='./.git' --exclude='./.github' --exclude='./_site' --exclude='./atlas-source' -cf - . | tar -xf - -C _site

git clone --depth 1 --branch main https://github.com/lmdatech/gta6-leonida-atlas.git atlas-source

python3 - <<'PY'
from pathlib import Path
replacements = {
    "src/app/seo.ts": (
        'const path = project ? `${prefix}/${relative}` : `${prefix}/`;',
        'const path = project ? `${prefix}/${relative}/` : `${prefix}/`;',
    ),
    "src/features/explorer/public-path.ts": (
        'return publicPath(encodeURIComponent(page));',
        'return publicPath(page ? `${encodeURIComponent(page)}/` : "");',
    ),
    "src/app/App.tsx": (
        ': `${import.meta.env.BASE_URL}about`;',
        ': `${import.meta.env.BASE_URL}about/`;',
    ),
}
root = Path("atlas-source")
for name, (old, new) in replacements.items():
    path = root / name
    source = path.read_text(encoding="utf-8")
    if old not in source:
        raise SystemExit(f"Expected Atlas source fragment not found: {name}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")
PY

# Use an isolated, pinned pnpm package; Cloudflare may already provide a pnpm shim.
# This avoids npm EEXIST collisions with the preinstalled global executable.
(
  cd atlas-source
  npm exec --yes --package=pnpm@10.6.5 -- pnpm install --frozen-lockfile
  ATLAS_BASE_PATH="$ATLAS_BASE_PATH" \
  ATLAS_OUT_DIR=dist \
  VITE_ATLAS_SITE_ORIGIN="$PIXEL_SITE_ORIGIN" \
  npm exec --yes --package=pnpm@10.6.5 -- pnpm run build
)

test -f atlas-source/dist/index.html
mkdir -p _site/atlas
cp -a atlas-source/dist/. _site/atlas/
python3 - <<'PY'
from pathlib import Path
page = Path("_site/atlas/licenses/index.html")
source = page.read_text(encoding="utf-8")
old = 'href="third-party-licenses.txt"'
new = 'href="/atlas/third-party-licenses.txt"'
if old not in source:
    raise SystemExit("Atlas third-party license link changed; review upstream before deployment.")
page.write_text(source.replace(old, new, 1), encoding="utf-8")
if not Path("_site/atlas/third-party-licenses.txt").is_file():
    raise SystemExit("Atlas third-party license file is missing.")
PY

touch _site/.nojekyll _site/atlas/.nojekyll
python3 -m py_compile scripts/generate-seo.py scripts/validate-seo.py scripts/inject-visitor-counter.py
python3 scripts/generate-seo.py
python3 scripts/validate-seo.py

# Fail the Pages build unless the four newly refreshed editorial pages are
# materialized as their own static routes with page-specific canonical URLs.
python3 - <<'PY'
from pathlib import Path
import re

root = Path("_site")
slugs = (
    "gta-6-gliding-man-mystere-tours-code-69185",
    "gta-6-game-of-the-year-2026-huit-recompenses",
    "gta-6-original-score-justice-51-morceaux-album",
    "gta-6-dlc-solo-nouveaux-chapitres-confirmation-rockstar",
)
base = "https://pixel-francophone.pages.dev"
for slug in slugs:
    page = root / "articles" / slug / "index.html"
    if not page.is_file():
        raise SystemExit(f"Cloudflare build is missing the article route: {slug}")
    source = page.read_text(encoding="utf-8")
    expected = f"{base}/articles/{slug}/"
    canonicals = re.findall(r'<link\b[^>]*rel="canonical"[^>]*href="([^"]+)"', source, re.I)
    if canonicals != [expected]:
        raise SystemExit(f"{slug}: expected its own canonical URL, found {canonicals!r}")
    if "<h1>" not in source or "PIXEL FRANCOPHONE" not in source:
        raise SystemExit(f"{slug}: generated article HTML is incomplete")
print("Cloudflare article-route smoke test passed: 4 dedicated static pages.")
PY
python3 scripts/inject-visitor-counter.py

# Normalize internal navigation for the Cloudflare root hostname. The source
# HTML was authored for GitHub Pages' /pixel-francophone/ project subpath;
# leaving those links in place creates avoidable 301/308 hops on Pages.
python3 - <<'PY'
from pathlib import Path
import re

root = Path("_site")
legacy_prefix = "https://pixelfrancophone.github.io/pixel-francophone/"
clean_routes = {
    "actualites.html": "/actualites",
    "mises-a-jour-gta-6.html": "/mises-a-jour-gta-6",
    "guides.html": "/guides",
    "cartes.html": "/cartes",
    "carte-leonida.html": "/carte-leonida",
    "personnages.html": "/personnages",
    "apropos.html": "/apropos",
    "mentions-legales.html": "/mentions-legales",
    "contact.html": "/contact",
    "plan-du-site.html": "/plan-du-site",
}
rewrites = 0
for page in root.rglob("*.html"):
    source = page.read_text(encoding="utf-8")
    original = source
    source = source.replace(legacy_prefix, "/")
    # Replace the legacy GitHub Pages project prefix in both quote styles.
    source = source.replace("/pixel-francophone/", "/")
    for old, new in clean_routes.items():
        pattern = (
            r"""(?P<attr>\bhref\s*=\s*["'])/?"""
            + re.escape(old)
            + r"""(?P<suffix>[?#][^"']*)?(?P<quote>["'])"""
        )
        source = re.sub(
            pattern,
            lambda m: m.group("attr") + new + (m.group("suffix") or "") + m.group("quote"),
            source,
            flags=re.I,
        )
    if source != original:
        rewrites += 1
        page.write_text(source, encoding="utf-8")

for page in root.rglob("*.html"):
    source = page.read_text(encoding="utf-8")
    if re.search(r"""\b(?:href|src)\s*=\s*["'][^"']*/pixel-francophone/""", source, re.I):
        raise SystemExit(f"Legacy GitHub subpath link remains in {page}")
print(f"Cloudflare internal-link normalization: {rewrites} HTML files updated.")
PY

node --check _site/assets/analytics-consent.js
node --check _site/assets/qualified-visit-counter.js

# Keep the checked-in database definition aligned with the public counter API.
python3 - <<'PY'
from pathlib import Path

sql = Path("supabase/site_qualified_visits.sql").read_text(encoding="utf-8")
required = (
    "public.increment_site_qualified_visits()",
    "public.get_site_qualified_visit_totals()",
    "Europe/Paris",
    "enable row level security",
    "grant execute on function public.get_site_qualified_visit_totals() to anon, service_role",
)
missing = [fragment for fragment in required if fragment.lower() not in sql.lower()]
if missing:
    raise SystemExit("Visitor-counter SQL is incomplete or out of sync: " + ", ".join(missing))
print("Visitor-counter SQL consistency check passed.")
PY

# Existing HTML links and assets were authored for the GitHub Pages project
# subpath. Keep them working on the Pages root hostname during the parallel test.
cat > _site/_redirects <<'EOF'
/pixel-francophone / 301
/pixel-francophone/* /:splat 301
EOF

test -f _site/index.html
test -f _site/atlas/index.html
test -f _site/sitemap.xml
test -f _site/sitemap-pixel.xml
test -f _site/robots.txt
python3 - <<'PY'
from pathlib import Path
import os
import xml.etree.ElementTree as ET

site_base = os.environ.get("PIXEL_SITE_BASE_URL", "https://pixel-francophone.pages.dev").rstrip("/")
for name in ("sitemap.xml", "sitemap-pixel.xml"):
    data = (Path("_site") / name).read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        raise SystemExit(f"{name} must be UTF-8 without a BOM")
    if not data.startswith(b'<?xml version="1.0" encoding="UTF-8"?>\n'):
        raise SystemExit(f"{name} must start with the XML declaration on line 1")
    ET.fromstring(data)
robots = Path("_site/robots.txt").read_text(encoding="utf-8")
if f"Sitemap: {site_base}/sitemap.xml" not in robots:
    raise SystemExit("robots.txt does not advertise the canonical sitemap.xml")
headers = Path("_site/_headers").read_text(encoding="utf-8")
for name in ("sitemap.xml", "sitemap-pixel.xml"):
    if f"/{name}\n  Content-Type: application/xml; charset=utf-8" not in headers:
        raise SystemExit(f"_headers does not set XML content type for {name}")
print("Sitemap XML, UTF-8, robots.txt and content-type checks passed.")
PY
printf 'Cloudflare Pages build completed: %s\n' "$PIXEL_SITE_BASE_URL"
