from pathlib import Path
import os
import re

ROOT = Path("_site")
ASSET = ROOT / "assets" / "visitor-counter.js"

if not ROOT.is_dir():
    raise SystemExit("Expected deployment staging directory _site was not found.")
if not ASSET.is_file():
    raise SystemExit("Missing assets/visitor-counter.js.")

updated = 0
for page in ROOT.rglob("*.html"):
    content = page.read_text(encoding="utf-8")
    if "data-pixel-visitor-counter" in content:
        continue
    relative_asset = os.path.relpath(ASSET, page.parent).replace(os.sep, "/")
    tag = f'<script src="{relative_asset}" defer data-pixel-visitor-counter></script>'
    if re.search(r"</body\\s*>", content, flags=re.IGNORECASE):
        content = re.sub(r"</body\\s*>", tag + "</body>", content, count=1, flags=re.IGNORECASE)
    else:
        content += tag
    page.write_text(content, encoding="utf-8")
    updated += 1

print(f"Visitor counter injected into {updated} HTML pages.")
