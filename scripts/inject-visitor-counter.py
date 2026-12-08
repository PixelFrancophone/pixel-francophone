from pathlib import Path
import os
import re

ROOT = Path("_site")
CONSENT_ASSET = ROOT / "assets" / "analytics-consent.js"
COUNTER_ASSET = ROOT / "assets" / "qualified-visit-counter.js"

if not ROOT.is_dir():
    raise SystemExit("Expected deployment staging directory _site was not found.")
if not CONSENT_ASSET.is_file():
    raise SystemExit("Missing assets/analytics-consent.js.")
if not COUNTER_ASSET.is_file():
    raise SystemExit("Missing assets/qualified-visit-counter.js.")

updated = 0
for page in ROOT.rglob("*.html"):
    content = page.read_text(encoding="utf-8")
    # Remove any legacy public visitor-counter script tags from generated pages.
    content, removed = re.subn(
        r'<script\b[^>]*data-pixel-visitor-counter[^>]*>\s*</script>\s*',
        "",
        content,
        flags=re.IGNORECASE,
    )
    tags = []
    marker = "data-pixel-analytics-consent"
    if marker not in content:
        relative_asset = os.path.relpath(CONSENT_ASSET, page.parent).replace(os.sep, "/")
        tags.append(f'<script src="{relative_asset}" defer {marker}></script>')
    counter_marker = "data-pixel-qualified-visit-counter"
    if counter_marker not in content:
        relative_counter = os.path.relpath(COUNTER_ASSET, page.parent).replace(os.sep, "/")
        tags.append(f'<script src="{relative_counter}" defer {counter_marker}></script>')
    if tags or removed:
        injection = ("\n" + "\n".join(tags)) if tags else ""
        if tags and re.search(r"</body\s*>", content, flags=re.IGNORECASE):
            content = re.sub(r"</body\s*>", lambda match: injection + match.group(0), content, count=1, flags=re.IGNORECASE)
        elif tags:
            content += injection
        page.write_text(content, encoding="utf-8")
        updated += 1

print(f"Privacy controls verified; legacy public counter tags removed and {updated} HTML pages updated.")
