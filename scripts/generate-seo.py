#!/usr/bin/env python3
"""Build search-friendly static pages, metadata, feeds and sitemap for GitHub Pages."""
import html, json, re
from pathlib import Path
from datetime import date

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "_site"
BASE = "https://pixelfrancophone.github.io/pixel-francophone"
PRIVATE = ("compte.html", "profil.html", "abonnements.html", "abonnes.html", "fil-activite.html", "communaute.html")
NOINDEX = PRIVATE + ("article.html",)
PUBLIC = ("index.html", "actualites.html", "guides.html", "cartes.html", "carte-leonida.html", "personnages.html", "apropos.html", "mentions-legales.html")

VISITOR_COUNTER = "\n<!-- PIXEL FRANCOPHONE — compteur de visiteurs uniques -->\n<style>\n#pf-visitor-counter{display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap;margin:20px 0 14px;padding:15px 18px;border:1px solid #e8def2;border-radius:15px;background:linear-gradient(125deg,#fff 0%,#faf5ff 58%,#fff8fc 100%);box-shadow:0 8px 24px rgba(49,25,72,.06);color:#32283d}\n#pf-visitor-counter .pfvc-copy{display:flex;align-items:center;gap:13px;min-width:0}\n#pf-visitor-counter .pfvc-icon{display:grid;place-items:center;flex:0 0 40px;width:40px;height:40px;border-radius:12px;background:#f0e4ff;color:#7624bd;font-size:19px}\n#pf-visitor-counter .pfvc-label{font-size:12px;font-weight:800;letter-spacing:.09em;text-transform:uppercase;color:#65536f}\n#pf-visitor-counter .pfvc-number{font:700 27px/1.1 'Rajdhani',Inter,sans-serif;color:#7020c4;font-variant-numeric:tabular-nums}\n#pf-visitor-counter .pfvc-status{display:block;margin-top:3px;font-size:11px;line-height:1.45;color:#6b6371}\n#pf-visitor-counter button{min-height:36px;padding:7px 12px;border:1px solid #d9c8ea;border-radius:999px;background:#fff;color:#65308c;font:700 12px/1.2 Inter,Arial,sans-serif;cursor:pointer}\n#pf-visitor-counter button:hover{background:#f4eaff;border-color:#b98cdb}\n#pf-visitor-counter button:focus-visible{outline:3px solid #922bff;outline-offset:3px}\n@media(max-width:520px){#pf-visitor-counter{align-items:flex-start;padding:13px}#pf-visitor-counter button{width:100%}}\n</style>\n<section id=\"pf-visitor-counter\" aria-label=\"Compteur de visiteurs uniques\">\n  <div class=\"pfvc-copy\"><span class=\"pfvc-icon\" aria-hidden=\"true\">◉</span><div><div class=\"pfvc-label\">Visiteurs uniques · 13 mois</div><div class=\"pfvc-number\" id=\"pfvc-number\" aria-live=\"polite\">—</div><span class=\"pfvc-status\" id=\"pfvc-status\">Chargement du compteur…</span></div></div>\n  <button type=\"button\" id=\"pfvc-toggle\">Désactiver sur ce navigateur</button>\n</section>\n<script>\n(()=> {\n  const box=document.getElementById('pf-visitor-counter');\n  if(!box||box.dataset.ready==='1')return;\n  box.dataset.ready='1';\n  const number=box.querySelector('#pfvc-number');\n  const status=box.querySelector('#pfvc-status');\n  const toggle=box.querySelector('#pfvc-toggle');\n  const endpoint='https://gucodzwgpwkpdjggmqlx.supabase.co/functions/v1/site-visitor-counter';\n  const apiKey='sb_publishable_ghnFjAbQiBCD7WHjUJe72Q_xJ7mWRn0';\n  const idKey='pf_unique_visitor_id';\n  const disabledKey='pf_unique_visitor_disabled';\n  const format=value=>new Intl.NumberFormat('fr-FR').format(value);\n  function visitorId(){\n    let id=localStorage.getItem(idKey);\n    if(!id){id=crypto.randomUUID();localStorage.setItem(idKey,id)}\n    return id;\n  }\n  function showDisabled(){\n    number.textContent='—';\n    status.textContent='Comptage désactivé sur cet appareil.';\n    toggle.textContent='Réactiver le comptage';\n  }\n  async function count(){\n    try{\n      if(localStorage.getItem(disabledKey)==='1'){showDisabled();return}\n      if(!window.crypto||!crypto.randomUUID||!window.localStorage)throw new Error('stockage indisponible');\n      toggle.disabled=true;\n      status.textContent='Mise à jour…';\n      const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','apikey':apiKey},body:JSON.stringify({visitorId:visitorId()}),cache:'no-store'});\n      if(!response.ok)throw new Error('réponse '+response.status);\n      const data=await response.json();\n      if(!Number.isFinite(data.uniqueVisitors))throw new Error('compteur invalide');\n      number.textContent=format(data.uniqueVisitors);\n      status.textContent='Total estimé des navigateurs sur les 13 derniers mois.';\n      toggle.textContent='Désactiver sur ce navigateur';\n    }catch(error){\n      number.textContent='—';\n      status.textContent='Compteur momentanément indisponible.';\n      console.warn('Compteur PIXEL indisponible',error);\n    }finally{toggle.disabled=false}\n  }\n  toggle.addEventListener('click',()=>{\n    try{\n      if(localStorage.getItem(disabledKey)==='1'){\n        localStorage.removeItem(disabledKey);\n        count();\n      }else{\n        localStorage.setItem(disabledKey,'1');\n        localStorage.removeItem(idKey);\n        showDisabled();\n      }\n    }catch(error){status.textContent='Impossible de modifier ce réglage sur ce navigateur.'}\n  });\n  count();\n})();\n</script>\n<!-- Fin du compteur PIXEL -->\n"

def inject_counter(content):
    if 'id="pf-visitor-counter"' in content:
        return content
    if re.search(r"</footer>", content, re.I):
        return re.sub(r"</footer>", lambda match: VISITOR_COUNTER + match.group(0), content, count=1, flags=re.I)
    return re.sub(r"</body>", lambda match: VISITOR_COUNTER + match.group(0), content, count=1, flags=re.I)

def esc(value):
    return html.escape(str(value or ""), quote=True)

def json_script(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")

def article_html(a, all_articles):
    title, desc = esc(a.get("title")), esc(a.get("excerpt") or a.get("title"))
    slug = a["slug"]
    url = f"{BASE}/articles/{slug}/"
    image_url = a.get("image")
    if image_url and not re.match(r"^(?:https?:)?//|^data:", image_url, re.I):
        image_url = BASE + "/" + image_url.lstrip("./")
    image = esc(image_url) if image_url else ""
    date_value = a.get("date") or ""
    body = []
    for block in re.split(r"\n\s*\n", (a.get("content") or "").strip()):
        block = block.strip()
        if not block:
            continue
        if block.lower() in ("le conseil pixel", "le conseil de pixel"):
            body.append('<aside class="tip"><h2>Le conseil PIXEL</h2>')
        elif body and body[-1].startswith('<aside class="tip"') and not body[-1].endswith('</aside>'):
            body.append(f"<p>{esc(block).replace(chr(10), '<br>')}</p></aside>")
        elif len(block) < 100 and not re.search(r"[.!?]$", block) and "\n" not in block:
            body.append(f"<h2>{esc(block)}</h2>")
        else:
            body.append(f"<p>{esc(block).replace(chr(10), '<br>')}</p>")
    gallery_items = []
    for m in a.get("media") or []:
        if m.get("src"):
            gallery_items.append(f'<figure><img loading="lazy" decoding="async" src="{esc(m["src"])}" alt="{esc(m.get("alt") or a.get("title"))}"><figcaption>{esc(m.get("caption") or "Capture du jeu")}</figcaption></figure>')
    gallery = ""
    if gallery_items:
        gallery = '<section aria-labelledby="gallery-title"><h2 id="gallery-title">Captures du jeu</h2><div class="gallery">' + "".join(gallery_items) + '</div><p class="source">Images : Rockstar Games, <a href="https://www.rockstargames.com/VI/media/screenshots" rel="noopener">galerie officielle</a>.</p></section>'
    source = f'<p class="source">Source : <a href="{esc(a["sourceUrl"])}" rel="noopener">{esc(a.get("sourceLabel") or a["sourceUrl"])}</a></p>' if a.get("sourceUrl") else ""
    # Build useful contextual links instead of showing the same unrelated articles everywhere.
    def terms(item):
        raw = " ".join(str(item.get(k) or "") for k in ("title", "excerpt", "category", "universe", "type"))
        words = re.findall(r"[a-zà-ÿ0-9]{3,}", raw.lower())
        stop = {"dans", "pour", "avec", "plus", "votre", "vous", "comment", "guide", "actualite", "actualité", "jeux", "video", "vidéo", "pixel", "francophone", "gta", "gta6", "gtaiv"}
        return set(words) - stop
    current_terms = terms(a)
    related_candidates = []
    for candidate in all_articles:
        if candidate.get("slug") == slug or candidate.get("published") is not True:
            continue
        shared = len(current_terms & terms(candidate))
        score = shared * 2
        if candidate.get("category") and candidate.get("category") == a.get("category"):
            score += 4
        if candidate.get("universe") and candidate.get("universe") == a.get("universe"):
            score += 2
        if candidate.get("type") == a.get("type"):
            score += 1
        related_candidates.append((score, candidate.get("date") or "", candidate))
    related_candidates.sort(key=lambda row: (row[0], row[1]), reverse=True)
    related = [row[2] for row in related_candidates[:3]]
    related_html = '<aside class="related"><h2>À lire aussi</h2><ul>' + "".join(f'<li><a href="{BASE}/articles/{esc(x["slug"])}/">{esc(x.get("title"))}</a></li>' for x in related) + '</ul></aside>' if related else ""
    schema = {
        "@context": "https://schema.org", "@type": "NewsArticle" if a.get("type") == "news" else "Article",
        "headline": a.get("title"), "description": a.get("excerpt"), "articleSection": a.get("category"), "keywords": [x for x in (a.get("universe"), a.get("category"), "GTA VI", "jeux vidéo") if x],
        "datePublished": date_value, "dateModified": a.get("updated") or date_value, "inLanguage": "fr-FR",
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "author": {"@type": "Organization", "name": "PIXEL FRANCOPHONE", "url": BASE + "/apropos.html"},
        "publisher": {"@type": "Organization", "name": "PIXEL FRANCOPHONE", "logo": {"@type": "ImageObject", "url": BASE + "/pixel-logo-final.png"}},
        "isAccessibleForFree": True
    }
    if image_url:
        schema["image"] = [image_url]
    og_image_meta = f'<meta property="og:image" content="{image}">' if image_url else ""
    twitter_image_meta = f'<meta name="twitter:image" content="{image}">' if image_url else ""
    parent_name = "Guides GTA VI" if a.get("type") == "guide" or a.get("category") == "Guides & astuces" else "Actualités"
    parent_path = "/guides.html" if parent_name == "Guides GTA VI" else "/actualites.html"
    parent_url = BASE + parent_path
    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": parent_name, "item": parent_url},
        {"@type": "ListItem", "position": 3, "name": a.get("title"), "item": url}
    ]}
    ld, breadcrumb_ld = json_script(schema), json_script(breadcrumb)
    hero_alt = esc(a.get('imageAlt') or a.get('title'))
    hero = f'<img class="hero" src="{image}" alt="{hero_alt}" fetchpriority="high">' if image_url else ""
    return inject_counter(f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — PIXEL FRANCOPHONE</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}"><link rel="icon" type="image/png" href="{BASE}/pixel-logo-final.png"><link rel="apple-touch-icon" href="{BASE}/pixel-logo-final.png"><meta name="robots" content="index,follow,max-image-preview:large">
<link rel="alternate" type="application/atom+xml" title="PIXEL FRANCOPHONE — Actualités" href="{BASE}/feed.xml">
<meta property="og:type" content="article"><meta property="og:site_name" content="PIXEL FRANCOPHONE"><meta property="og:locale" content="fr_FR"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}">{og_image_meta}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title}"><meta name="twitter:description" content="{desc}">{twitter_image_meta}
<script type="application/ld+json">{ld}</script><script type="application/ld+json">{breadcrumb_ld}</script>
<style>
*{{box-sizing:border-box}}html{{scroll-padding-top:104px}}body{{margin:0;color:#201b28;background:#fcfbfe;font:17px/1.85 Inter,Arial,sans-serif;-webkit-font-smoothing:antialiased}}header{{position:sticky;top:0;z-index:1000;width:100%;margin:0;padding:0 20px;background:rgba(255,255,255,.94);border-bottom:1px solid #eee8f4;box-shadow:0 5px 22px rgba(32,18,48,.045);backdrop-filter:blur(14px)}}.header-inner{{width:min(1120px,100%);min-height:72px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:24px}}header .brand{{flex:0 0 auto;font-weight:900;letter-spacing:.025em;text-decoration:none;color:#8127dc;font-size:16px;white-space:nowrap}}.site-nav{{display:flex;align-items:center;justify-content:flex-end;gap:6px;min-width:0}}.site-nav a{{display:inline-flex;align-items:center;min-height:42px;padding:0 12px;border-radius:9px;color:#4c4356;text-decoration:none;font-size:13px;font-weight:750;white-space:nowrap;transition:background .18s ease,color .18s ease}}.site-nav a:hover,.site-nav a[aria-current=page]{{background:#f4eaff;color:#7020c4}}main,footer{{width:min(820px,calc(100% - 36px));margin:auto}}main{{padding:42px 0 76px}}.crumbs{{font-size:13px;color:#696271;margin:0 0 24px;line-height:1.7}}.crumbs a{{font-weight:700;text-decoration:underline;text-underline-offset:3px}}.tag{{display:inline-flex;padding:7px 12px;border-radius:30px;background:#f2e7ff;color:#7020c4;font-size:11px;font-weight:850;text-transform:uppercase;letter-spacing:1.1px}}h1{{font-size:clamp(36px,5.2vw,58px);letter-spacing:-.035em;line-height:1.07;margin:14px 0 16px;max-width:18ch}}.lead{{font-size:clamp(18px,2vw,21px);color:#575160;line-height:1.65;margin:16px 0 22px;max-width:68ch}}.date{{font-size:13px;color:#686171;margin:0 0 16px}}.hero{{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;object-position:center;border-radius:18px;margin:26px 0 34px;box-shadow:0 18px 48px rgba(34,20,48,.12)}}.article-body{{max-width:72ch;margin:auto;color:#292431;font-size:18px;line-height:1.9}}.article-body p{{margin:0 0 1.45em}}.article-body h2{{margin:2.1em 0 .7em;font-size:clamp(25px,3vw,31px);letter-spacing:-.02em;line-height:1.2;color:#211a2b}}a{{color:#7020c4;text-underline-offset:3px}}.tip{{padding:22px 24px;background:linear-gradient(135deg,#faf5ff,#f3eaff);border:1px solid #eadcf9;border-left:4px solid #922bff;border-radius:0 14px 14px 0;margin:32px 0;color:#292333}}.tip h2{{margin:0 0 8px;color:#7020c4}}.gallery{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}}figure{{margin:0;min-width:0}}figure img{{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:12px}}figcaption,.source,footer{{font-size:13px;color:#625b69;line-height:1.65}}.source{{margin-top:16px}}.related{{border:1px solid #eee6f5;background:#fff;border-radius:16px;margin-top:42px;padding:20px 24px}}.related h2{{margin:0 0 12px;font-size:24px}}.related ul{{margin:0;padding-left:20px}}.related li{{margin:9px 0}}footer{{border-top:1px solid #eee8f4;padding:22px 0 35px}}footer nav{{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:10px}}footer nav a{{font-weight:650}}@media(max-width:720px){{header{{padding:0 14px}}.header-inner{{min-height:66px;display:block;padding:10px 0 8px}}header .brand{{display:block;margin:0 0 7px;font-size:14px}}.site-nav{{justify-content:flex-start;overflow-x:auto;overflow-y:hidden;scrollbar-width:none;gap:3px;padding-bottom:2px;overscroll-behavior-x:contain}}.site-nav::-webkit-scrollbar{{display:none}}.site-nav a{{min-height:36px;padding:0 10px;font-size:12px}}html{{scroll-padding-top:112px}}main{{padding:28px 0 56px}}.gallery{{grid-template-columns:1fr}}.hero{{border-radius:13px;margin:20px 0 27px}}.article-body{{font-size:17px;line-height:1.85}}.related{{padding:18px}}}}@media(prefers-reduced-motion:reduce){{*{{scroll-behavior:auto!important;transition:none!important}}}}
</style></head><body><header><div class="header-inner"><a class="brand" href="{BASE}/">PIXEL FRANCOPHONE</a><nav class="site-nav" aria-label="Navigation principale"><a href="{BASE}/actualites.html"{' aria-current="page"' if parent_name == "Actualités" else ""}>Actualités</a><a href="{BASE}/guides.html"{' aria-current="page"' if parent_name == "Guides GTA VI" else ""}>Guides</a><a href="{BASE}/cartes.html">Cartes</a><a href="{BASE}/personnages.html">Personnages</a><a href="{BASE}/communaute.html">Communauté</a></nav></div></header><main><nav class="crumbs" aria-label="Fil d’Ariane"><a href="{BASE}/">Accueil</a> › <a href="{parent_url}">{parent_name}</a> › {title}</nav><article><span class="tag">{esc(a.get("category") or "Gaming")}</span><h1>{title}</h1><p class="date">Publié le {esc(date_value)}</p><p class="lead">{desc}</p>{hero}<div class="article-body">{''.join(body)}</div>{gallery}{source}{related_html}</article></main><footer><a href="{BASE}/">PIXEL FRANCOPHONE</a> · Média indépendant · Non affilié à Rockstar Games.<nav aria-label="Explorer le site"><a href="{BASE}/guides.html">Guides GTA VI</a> · <a href="{BASE}/cartes.html">Carte interactive de Leonida</a> · <a href="{BASE}/personnages.html">Personnages GTA VI</a> · <a href="{BASE}/actualites.html">Actualités jeux vidéo</a> · <a href="{BASE}/mentions-legales.html">Mentions légales</a></nav></footer></body></html>''')

def add_page_meta(path, content):
    if path in NOINDEX:
        if not re.search(r'<meta\s+name=["\']robots["\']', content, re.I):
            content = re.sub(r"</head>", '<meta name="robots" content="noindex,follow"></head>', content, count=1, flags=re.I)
        return content
    title = re.search(r"<title>(.*?)</title>", content, re.I | re.S)
    desc = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)["\']', content, re.I)
    if not title or not desc:
        return content
    page_url = BASE + "/" if path == "index.html" else BASE + "/" + path
    t, d = title.group(1).strip(), desc.group(1).strip()
    image = {
        "index.html": "https://www.rockstargames.com/VI/_next/static/media/Jason_and_Lucia_01.0naeahss9-1x6.jpg?akim=1&imdensity=1&imwidth=1600",
        "actualites.html": "https://www.rockstargames.com/VI/_next/static/media/Mount_Kalaga_National_Park_02.0f24dhopdprvx.jpg?akim=1&imdensity=1&imwidth=1600",
        "guides.html": BASE + "/assets/Jason_and_Lucia_02_With_Logos_landscape.jpg",
        "cartes.html": "https://www.rockstargames.com/VI/_next/static/media/Leonida_Keys_07.0z9tb69ssp4rq.jpg?akim=1&imdensity=1&imwidth=1600",
        "carte-leonida.html": "https://www.rockstargames.com/VI/_next/static/media/Leonida_Keys_07.0z9tb69ssp4rq.jpg?akim=1&imdensity=1&imwidth=1600",
        "personnages.html": "https://www.rockstargames.com/VI/_next/static/media/mobile.07_8xvc_cedh..jpg?akim=1&imdensity=1&imwidth=1600",
    }.get(path, BASE + "/pixel-logo-final.png")
    additions = f'''
<link rel="canonical" href="{page_url}">\n<link rel="icon" type="image/png" href="{BASE}/pixel-logo-final.png"><link rel="apple-touch-icon" href="{BASE}/pixel-logo-final.png">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="alternate" type="application/atom+xml" title="PIXEL FRANCOPHONE — Actualités" href="{BASE}/feed.xml">
<meta property="og:type" content="website"><meta property="og:site_name" content="PIXEL FRANCOPHONE"><meta property="og:locale" content="fr_FR"><meta property="og:title" content="{esc(t)}"><meta property="og:description" content="{esc(d)}"><meta property="og:url" content="{page_url}"><meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(t)}"><meta name="twitter:description" content="{esc(d)}"><meta name="twitter:image" content="{image}">
'''
    marker = re.search(r'<meta\s+name=["\']description["\'][^>]*>', content, re.I)
    if marker and not re.search(r'<link\s+rel=["\']canonical["\']', content, re.I):
        content = content[:marker.end()] + additions + content[marker.end():]
    if 'application/ld+json' not in content:
        page_schema = {"@type": "WebPage", "name": t, "description": d, "url": page_url, "inLanguage": "fr-FR", "primaryImageOfPage": {"@type": "ImageObject", "url": image}}
        graph = [page_schema]
        if path == "index.html":
            organization = {"@type": "Organization", "name": "PIXEL FRANCOPHONE", "url": BASE + "/", "logo": BASE + "/pixel-logo-final.png"}
            website = {"@type": "WebSite", "name": "PIXEL FRANCOPHONE", "url": BASE + "/", "inLanguage": "fr-FR", "description": d, "publisher": {"@type": "Organization", "name": "PIXEL FRANCOPHONE"}}
            graph = [organization, website, page_schema]
        else:
            breadcrumb_names = {
                "actualites.html": "Actualités jeux vidéo",
                "guides.html": "Guides GTA VI",
                "cartes.html": "Cartes de jeux vidéo",
                "carte-leonida.html": "Carte interactive de Leonida",
                "personnages.html": "Personnages de GTA VI",
                "apropos.html": "À propos",
                "mentions-legales.html": "Mentions légales"
            }
            breadcrumb = {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Accueil", "item": BASE + "/"},
                    {"@type": "ListItem", "position": 2, "name": breadcrumb_names.get(path, t), "item": page_url}
                ]
            }
            graph.append(breadcrumb)
        ld = json_script({"@context": "https://schema.org", "@graph": graph})
        content = content.replace("</head>", f'<script type="application/ld+json">{ld}</script></head>', 1)
    return content

if not ROOT.exists():
    raise SystemExit("Expected deployment staging directory _site was not found.")
for rel in PUBLIC + NOINDEX:
    p = ROOT / rel
    if p.exists():
        p.write_text(inject_counter(add_page_meta(rel, p.read_text(encoding="utf-8"))), encoding="utf-8")

articles = json.loads((ROOT / "content" / "articles.json").read_text(encoding="utf-8"))
published = [a for a in articles if a.get("published") is True and a.get("slug")]
for a in published:
    target = ROOT / "articles" / a["slug"] / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(article_html(a, published), encoding="utf-8")

news_page = ROOT / "actualites.html"
if news_page.exists():
    content = news_page.read_text(encoding="utf-8")
    cards = []
    for a in sorted(published, key=lambda x: x.get("date") or "", reverse=True):
        image = f'<img loading="lazy" decoding="async" src="{esc(a.get("image"))}" alt="{esc(a.get("title"))}">' if a.get("image") else ""
        cards.append(f'<article class="article-card">{image}<div><span class="tag">{esc(a.get("category") or "Gaming")}</span><h2><a href="{BASE}/articles/{esc(a["slug"])}/">{esc(a.get("title"))}</a></h2><p>{esc(a.get("excerpt"))}</p><a class="back" href="{BASE}/articles/{esc(a["slug"])}/">Lire l’article ↗</a></div></article>')
    content = content.replace('<div id="articles" class="article-grid"></div>', '<div id="articles" class="article-grid">' + "".join(cards) + '</div>')
    news_page.write_text(content, encoding="utf-8")

# Pre-render the homepage publication cards so article links exist in source HTML.
home_page = ROOT / "index.html"
if home_page.exists():
    content = home_page.read_text(encoding="utf-8")
    cards = []
    for a in sorted(published, key=lambda x: x.get("date") or "", reverse=True):
        image = f'<img class="article-image" loading="lazy" decoding="async" src="{esc(a.get("image"))}" alt="{esc(a.get("title"))}">' if a.get("image") else f'<div class="thumb">{esc(a.get("category") or "Gaming")}</div>'
        published_date = esc(a.get("date"))
        cards.append(f'<article class="card">{image}<div class="card-body"><span class="tag">{esc(a.get("category") or "Gaming")}</span><p class="card-date"><time datetime="{published_date}">Publié le {published_date}</time></p><h3>{esc(a.get("title"))}</h3><p>{esc(a.get("excerpt"))}</p><a class="text-link" href="{BASE}/articles/{esc(a["slug"])}/">Lire l’article ↗</a></div></article>')
    content = content.replace('<div class="cards" id="articleCards"></div>', '<div class="cards" id="articleCards">' + "".join(cards) + '</div>')
    home_page.write_text(content, encoding="utf-8")

entries = []
for rel in PUBLIC:
    if (ROOT / rel).exists():
        loc = BASE + "/" if rel == "index.html" else BASE + "/" + rel
        entries.append(f"<url><loc>{loc}</loc></url>")
for a in published:
    loc = BASE + "/articles/" + a["slug"] + "/"
    lastmod = f"<lastmod>{esc(a['updated'])}</lastmod>" if a.get("updated") else ""
    images = ([a["image"]] if a.get("image") else []) + [m["src"] for m in (a.get("media") or []) if m.get("src")]
    image_xml = "".join(f"<image:image><image:loc>{esc(src)}</image:loc></image:image>" for src in images)
    entries.append(f"<url><loc>{loc}</loc>{lastmod}{image_xml}</url>")
sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + "\n".join(entries) + "\n</urlset>\n"
(ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")

feed_entries = []
for a in sorted(published, key=lambda x: x.get("date") or "", reverse=True):
    published_at = (a.get("date") or date.today().isoformat()) + "T12:00:00Z"
    link = BASE + "/articles/" + a["slug"] + "/"
    feed_entries.append(f'<entry><title>{esc(a.get("title"))}</title><id>{link}</id><link href="{link}"/><published>{published_at}</published><updated>{published_at}</updated><summary type="text">{esc(a.get("excerpt"))}</summary></entry>')
feed = '<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>PIXEL FRANCOPHONE — Actualités jeux vidéo</title><id>' + BASE + '/</id><link href="' + BASE + '/feed.xml" rel="self"/><link href="' + BASE + '/actualites.html"/><updated>' + date.today().isoformat() + 'T12:00:00Z</updated><subtitle>Actualités, guides et analyses gaming en français.</subtitle>' + "".join(feed_entries) + '</feed>\n'
(ROOT / "feed.xml").write_text(feed, encoding="utf-8")
print(f"SEO build: {len(PUBLIC)} pages, {len(published)} static articles, {len(entries)} sitemap URLs, Atom feed generated in {ROOT}.")
