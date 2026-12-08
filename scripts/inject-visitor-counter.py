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

COUNTER_MARKUP = """
<div class="px-public-visit-counter" data-pixel-public-visit-counter aria-label="Fréquentation du site">
  <span class="px-public-visit-counter-title">Fréquentation</span>
  <span class="px-public-visit-counter-item">Aujourd’hui : <strong data-pixel-visit-today>—</strong> visites</span>
  <span class="px-public-visit-counter-item">Au total : <strong data-pixel-visit-total>—</strong> visites</span>
</div>
<style>
.px-public-visit-counter{display:flex;flex-wrap:wrap;align-items:center;gap:6px 18px;margin-top:16px;margin-bottom:76px;padding-top:13px;border-top:1px solid #eee8f4;color:#746b7b;font-size:12px;line-height:1.6}
.px-public-visit-counter-title{font-weight:800;letter-spacing:.04em;text-transform:uppercase;color:#62566d}
.px-public-visit-counter strong{color:#7020c4;font-variant-numeric:tabular-nums}
@media(max-width:520px){.px-public-visit-counter{gap:5px 12px}.px-public-visit-counter-title{flex-basis:100%}}
</style>
"""

updated = 0
for page in ROOT.rglob("*.html"):
    content = page.read_text(encoding="utf-8")
    content, removed = re.subn(
        r'<script\b[^>]*data-pixel-visitor-counter[^>]*>\s*</script>\s*',
        "",
        content,
        flags=re.IGNORECASE,
    )
    if "data-pixel-public-visit-counter" not in content:
        content, footer_count = re.subn(
            r"</footer\s*>",
            lambda match: COUNTER_MARKUP + match.group(0),
            content,
            count=1,
            flags=re.IGNORECASE,
        )
    else:
        footer_count = 0

    tags = []
    marker = "data-pixel-analytics-consent"
    if marker not in content:
        relative_asset = os.path.relpath(CONSENT_ASSET, page.parent).replace(os.sep, "/")
        tags.append(f'<script src="{relative_asset}" defer {marker}></script>')
    counter_marker = "data-pixel-qualified-visit-counter"
    if counter_marker not in content:
        relative_counter = os.path.relpath(COUNTER_ASSET, page.parent).replace(os.sep, "/")
        tags.append(f'<script src="{relative_counter}" defer {counter_marker}></script>')

    if tags:
        injection = "\n" + "\n".join(tags)
        if re.search(r"</body\s*>", content, flags=re.IGNORECASE):
            content = re.sub(r"</body\s*>", lambda match: injection + match.group(0), content, count=1, flags=re.IGNORECASE)
        else:
            content += injection
    if tags or removed or footer_count:
        page.write_text(content, encoding="utf-8")
        updated += 1

print(f"Privacy controls and public visit counter injected into {updated} HTML pages.")
