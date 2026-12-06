#!/usr/bin/env python3
"""Generate crawlable article pages, metadata, robots.txt and sitemap for GitHub Pages."""
import html, json, re
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://pixelfrancophone.github.io/pixel-francophone"
PUBLIC = [
    ("index.html", "2026-12-06", "weekly", "1.0"),
    ("actualites.html", "2026-12-06", "daily", "0.9"),
    ("guides.html", "2026-12-06", "monthly", "0.8"),
    ("cartes.html", "2026-12-06", "weekly", "0.9"),
    ("carte-leonida.html", "2026-12-06", "weekly", "0.9"),
    ("personnages.html", "2026-12-06", "monthly", "0.8"),
    ("apropos.html", "2026-12-06", "yearly", "0.5"),
    ("mentions-legales.html", "2026-12-06", "yearly", "0.2"),
]

def esc(value):
    return html.escape(str(value or ""), quote=True)

def article_html(a):
    title = esc(a.get("title"))
    desc = esc(a.get("excerpt") or a.get("title"))
    slug = a["slug"]
    url = f"{BASE}/articles/{slug}/"
    image = esc(a.get("image") or f"{BASE}/pixel-logo-final.png")
    date_value = a.get("date") or "2026-12-06"
    body = []
    for block in re.split(r"\n\s*\n", a.get("content", "").strip()):
        block = block.strip()
        if not block:
            continue
        if block.lower() == "le conseil pixel":
            body.append('<aside class="tip"><h2>Le conseil PIXEL</h2>')
        elif body and body[-1].startswith('<aside class="tip"') and not body[-1].endswith('</aside>'):
            body.append(f"<p>{esc(block).replace(chr(10), '<br>')}</p></aside>")
        elif len(block) < 90 and not re.search(r"[.!?]$", block) and "\n" not in block:
            body.append(f"<h2>{esc(block)}</h2>")
        else:
            body.append(f"<p>{esc(block).replace(chr(10), '<br>')}</p>")
    gallery = ""
    media = a.get("media") or []
    if media:
        figures = "".join(
            f'<figure><img loading="lazy" src="{esc(m.get("src"))}" alt="{esc(m.get("alt") or a.get("title"))}"><figcaption>{esc(m.get("caption") or "Capture du jeu")}</figcaption></figure>'
            for m in media if m.get("src")
        )
        gallery = f'<section><h2>Captures du jeu</h2><div class="gallery">{figures}</div><p>Images : Rockstar Games, <a href="https://www.rockstargames.com/VI/media/screenshots">galerie officielle</a>.</p></section>'
    source = ""
    if a.get("sourceUrl"):
        source = f'<p class="source">Source : <a href="{esc(a["sourceUrl"])}" rel="noopener">{esc(a.get("sourceLabel") or a["sourceUrl"])}</a></p>'
    schema = {
        "@context": "https://schema.org",
        "@type": "NewsArticle" if a.get("type") == "news" else "Article",
        "headline": a.get("title"),
        "description": a.get("excerpt"),
        "image": [a.get("image")] if a.get("image") else [],
        "datePublished": date_value,
        "dateModified": a.get("updated") or date_value,
        "inLanguage": "fr-FR",
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "author": {"@type": "Organization", "name": "PIXEL FRANCOPHONE"},
        "publisher": {"@type": "Organization", "name": "PIXEL FRANCOPHONE", "logo": {"@type": "ImageObject", "url": f"{BASE}/pixel-logo-final.png"}}
    }
    schema_json = json.dumps(schema, ensure_ascii=False)
    return f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — PIXEL FRANCOPHONE</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}"><meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="article"><meta property="og:site_name" content="PIXEL FRANCOPHONE"><meta property="og:locale" content="fr_FR"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}"><meta name="twitter:image" content="{image}">
<script type="application/ld+json">{schema_json}</script>
<style>
*{{box-sizing:border-box}}body{{margin:0;color:#17121f;font:17px/1.8 Inter,Arial,sans-serif}}header,main,footer{{width:min(820px,calc(100% - 36px));margin:auto}}header{{padding:22px 0;border-bottom:1px solid #ececf1}}header a{{font-weight:800;text-decoration:none;color:#922bff}}main{{padding:38px 0 70px}}.back{{color:#922bff;font-weight:700;text-decoration:none}}.tag{{color:#922bff;font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:1px}}h1{{font-size:clamp(34px,6vw,58px);line-height:1.05;margin:12px 0 18px}}.lead{{font-size:20px;color:#666;line-height:1.55}}.date{{font-size:13px;color:#777}}.hero{{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:16px;margin:20px 0}}h2{{margin:34px 0 10px;font-size:25px;line-height:1.2}}p{{margin:0 0 20px}}a{{color:#7624ca}}.tip{{padding:18px 22px;background:#f8f0ff;border-left:4px solid #922bff;margin:28px 0}}.tip h2{{margin:0 0 8px}}.gallery{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}}figure{{margin:0}}figure img{{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:10px}}figcaption,.source,footer{{font-size:13px;color:#777}}footer{{border-top:1px solid #ececf1;padding:20px 0 35px}}@media(max-width:600px){{.gallery{{grid-template-columns:1fr}}}}
</style></head><body><header><a href="{BASE}/">PIXEL FRANCOPHONE</a></header><main><a class="back" href="{BASE}/actualites.html">← Toutes les actualités</a><article><span class="tag">{esc(a.get("category") or "Gaming")}</span><h1>{title}</h1><p class="date">Publié le {esc(date_value)}</p><p class="lead">{desc}</p><img class="hero" src="{image}" alt="{title}">{''.join(body)}{gallery}{source}</article></main><footer>© PIXEL FRANCOPHONE · Média indépendant · Non affilié à Rockstar Games.</footer></body></html>'''

def add_page_meta(path, content):
    title = re.search(r"<title>(.*?)</title>", content, re.I | re.S)
    desc = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)["\']', content, re.I)
    if not title or not desc:
        return content
    page_url = f"{BASE}/" if path == "index.html" else f"{BASE}/{path}"
    t, d = title.group(1).strip(), desc.group(1).strip()
    image = f"{BASE}/pixel-logo-final.png"
    additions = f'''
<link rel="canonical" href="{page_url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="website"><meta property="og:site_name" content="PIXEL FRANCOPHONE"><meta property="og:locale" content="fr_FR"><meta property="og:title" content="{esc(t)}"><meta property="og:description" content="{esc(d)}"><meta property="og:url" content="{page_url}"><meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(t)}"><meta name="twitter:description" content="{esc(d)}"><meta name="twitter:image" content="{image}">
'''
    marker = re.search(r'<meta\s+name=["\']description["\'][^>]*>', content, re.I)
    if marker and 'rel="canonical"' not in content:
        content = content[:marker.end()] + additions + content[marker.end():]
    if path in {"compte.html", "profil.html", "abonnements.html", "abonnes.html", "fil-activite.html", "communaute.html"}:
        content = content.replace("</head>", '<meta name="robots" content="noindex,follow"></head>', 1)
    if path == "index.html" and 'application/ld+json' not in content:
        schema = {"@context":"https://schema.org","@type":"WebSite","name":"PIXEL FRANCOPHONE","url":f"{BASE}/","inLanguage":"fr-FR","description":d,"publisher":{"@type":"Organization","name":"PIXEL FRANCOPHONE"}}
        content = content.replace("</head>", f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script></head>', 1)
    return content

for rel, *_ in PUBLIC:
    p = ROOT / rel
    if p.exists():
        p.write_text(add_page_meta(rel, p.read_text(encoding="utf-8")), encoding="utf-8")

for rel in ("compte.html", "profil.html", "abonnements.html", "abonnes.html", "fil-activite.html", "communaute.html"):
    p = ROOT / rel
    if p.exists():
        p.write_text(add_page_meta(rel, p.read_text(encoding="utf-8")), encoding="utf-8")

articles = json.loads((ROOT / "content/articles.json").read_text(encoding="utf-8"))
published = [a for a in articles if a.get("published") is True and a.get("slug")]
urls = []
for a in published:
    target = ROOT / "articles" / a["slug"] / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(article_html(a), encoding="utf-8")
    urls.append((f"{BASE}/articles/{a['slug']}/", a.get("date") or "2026-12-06", "monthly", "0.7"))

today = date.today().isoformat()
sitemap_entries = []
for rel, lastmod, freq, priority in PUBLIC:
    if (ROOT / rel).exists():
        loc = f"{BASE}/" if rel == "index.html" else f"{BASE}/{rel}"
        sitemap_entries.append(f"<url><loc>{loc}</loc><lastmod>{today}</lastmod><changefreq>{freq}</changefreq><priority>{priority}</priority></url>")
for loc, lastmod, freq, priority in urls:
    sitemap_entries.append(f"<url><loc>{loc}</loc><lastmod>{esc(lastmod)}</lastmod><changefreq>{freq}</changefreq><priority>{priority}</priority></url>")
(ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(sitemap_entries) + "\n</urlset>\n", encoding="utf-8")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /pixel-francophone/\nDisallow: /pixel-francophone/compte.html\nDisallow: /pixel-francophone/profil.html\nDisallow: /pixel-francophone/abonnements.html\nDisallow: /pixel-francophone/abonnes.html\nDisallow: /pixel-francophone/fil-activite.html\nDisallow: /pixel-francophone/communaute.html\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
print(f"Generated {len(published)} static article pages and sitemap with {len(sitemap_entries)} URLs.")
