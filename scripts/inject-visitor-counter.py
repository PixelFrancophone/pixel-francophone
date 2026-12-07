from pathlib import Path
import os
import re

ROOT = Path("_site")
COUNTER_ASSET = ROOT / "assets" / "visitor-counter.js"
CONSENT_ASSET = ROOT / "assets" / "analytics-consent.js"

if not ROOT.is_dir():
    raise SystemExit("Expected deployment staging directory _site was not found.")
for asset in (COUNTER_ASSET, CONSENT_ASSET):
    if not asset.is_file():
        raise SystemExit(f"Missing {asset.relative_to(ROOT)}.")

updated = 0
for page in ROOT.rglob("*.html"):
    content = page.read_text(encoding="utf-8")
    tags = []
    for asset, marker in (
        (COUNTER_ASSET, "data-pixel-visitor-counter"),
        (CONSENT_ASSET, "data-pixel-analytics-consent"),
    ):
        if marker not in content:
            relative_asset = os.path.relpath(asset, page.parent).replace(os.sep, "/")
            tags.append(f'<script src="{relative_asset}" defer {marker}></script>')
    if tags:
        injection = "\\n" + "\\n".join(tags)
        if re.search(r"</body\\s*>", content, flags=re.IGNORECASE):
            content = re.sub(r"</body\\s*>", lambda match: injection + match.group(0), content, count=1, flags=re.IGNORECASE)
        else:
            content += injection
        page.write_text(content, encoding="utf-8")
        updated += 1

print(f"Visitor counter and privacy controls verified; updated {updated} HTML pages.")
