#!/usr/bin/env python3
"""Build search-friendly static pages, metadata, feeds and sitemap for GitHub Pages."""
import html, json, re, os
from pathlib import Path
from datetime import date
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "_site"
BASE = os.environ.get("PIXEL_SITE_BASE_URL", "https://pixelfrancophone.github.io/pixel-francophone").rstrip("/")
CLEAN_HTML_URLS = BASE.endswith(".pages.dev")

def public_page_url(rel):
    """Return the public canonical URL for a top-level HTML page."""
    if rel == "index.html":
        return BASE + "/"
    path = rel[:-5] if CLEAN_HTML_URLS and rel.endswith(".html") else rel
    return BASE + "/" + path
PRIVATE = ("compte.html", "profil.html", "abonnements.html", "abonnes.html", "fil-activite.html", "communaute.html")
NOINDEX = PRIVATE + ("article.html",)
NOINDEX_DESCRIPTIONS = {
    "compte.html": "Connectez-vous ou créez votre compte PIXEL FRANCOPHONE pour accéder aux fonctions communautaires.",
    "profil.html": "Consultez et gérez les informations de votre profil PIXEL FRANCOPHONE.",
    "abonnements.html": "Gérez vos abonnements et retrouvez les créateurs suivis sur PIXEL FRANCOPHONE.",
    "abonnes.html": "Consultez les membres qui suivent votre profil sur PIXEL FRANCOPHONE.",
    "fil-activite.html": "Retrouvez les publications et les activités récentes de la communauté PIXEL FRANCOPHONE.",
    "communaute.html": "Accédez aux échanges et aux activités de la communauté PIXEL FRANCOPHONE.",
    "article.html": "Consultez les articles et guides de PIXEL FRANCOPHONE sur GTA VI et les jeux vidéo.",
}
PUBLIC = ("index.html", "actualites.html", "mises-a-jour-gta-6.html", "guides.html", "cartes.html", "carte-leonida.html", "personnages.html", "apropos.html", "mentions-legales.html", "contact.html", "plan-du-site.html")

def esc(value):
    return html.escape(str(value or ""), quote=True)

def inline(value):
    """Escape article text, then render the supported safe Markdown inline syntax."""
    safe = esc(value)
    safe = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+)\)",
        r'<a href="\2" rel="noopener noreferrer">\1</a>',
        safe
    )
    safe = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)
    safe = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", safe)
    return safe

def json_script(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")

def article_html(a, all_articles):
    title, desc = esc(a.get("title")), esc(a.get("seoDescription") or a.get("excerpt") or a.get("title"))
    slug = a["slug"]
    seo_title = {
        "sauvegarder-progression-carte-gta-vi": "GTA VI : sauvegarder ses favoris sur la carte",
        "rechercher-filtrer-lieux-carte-gta-vi": "Carte GTA VI : rechercher et filtrer les lieux",
        "suivre-armes-uniques-scans-waink-gta-vi": "GTA VI : armes uniques et scans WAiNK sur la carte",
        "utiliser-carte-interactive-gta-vi-leonida": "Carte interactive GTA VI : explorer Leonida en 7 étapes",
        "gta-vi-archives-bibliotheque-nationale-france": "GTA VI : les archives rejoignent la BnF",
        "explorer-la-carte-gta-6": "Carte GTA 6 : explorer Leonida et garder ses repères",
        "gta-vi-reglages-metriques-francais": "GTA VI : kilomètres, Celsius et heure sur 24 h",
        "bande-originale-gta-vi-34-morceaux": "GTA VI : l’album Deluxe affiche 63 titres",
        "bien-commencer-gta-6": "GTA 6 : bien commencer à Leonida, guide pratique",
        "comparer-vehicules-gta-6": "GTA 6 : comparer les véhicules rares",
        "gta-vi-disponible-leonida-ouvre-ses-portes": "GTA VI : Leonida ouvre ses portes",
        "gta-6-plateformes-editions-ps5-xbox": "GTA 6 : plateformes, éditions et version Ultimate",
        "gta-6-liste-randy-emplacements-voitures-recompenses": "GTA 6 : voitures de Randy, emplacements et récompenses",
        "monster-futo-gta-6-port-gellhorn": "GTA 6 : trouver la Karin Monster Futo",
        "truffade-thrax-andrew-node-gta-6-no-flusher": "GTA 6 : obtenir la Truffade Thrax d’Andrew Node",
        "gta-vi-mise-a-jour-23-novembre-correctifs": "GTA VI : correctifs de la mise à jour du 23 novembre",
    }.get(slug, a.get("seoTitle") or title)
    url = f"{BASE}/articles/{slug}/"
    image_url = a.get("image")
    if image_url and not re.match(r"^(?:https?:)?//|^data:", image_url, re.I):
        image_url = BASE + "/" + image_url.lstrip("./")
    image = esc(image_url) if image_url else ""
    date_value = a.get("date") or ""
    body = []
    heading_items = []
    for block in re.split(r"\n\s*\n", (a.get("content") or "").strip()):
        block = block.strip()
        if not block:
            continue
        # The content editor uses explicit Markdown H2 markers. Strip the marker
        # before rendering so headings are semantic H2 elements, never visible hashes.
        explicit_heading = block.startswith("## ")
        if explicit_heading:
            block = block[3:].strip()
        if block.lower() == "réponse rapide":
            body.append('<aside class="quick-answer"><h2>À retenir en 20 secondes</h2>')
        elif body and body[-1].startswith('<aside class="quick-answer"') and not body[-1].endswith('</aside>'):
            body.append(f"<p>{inline(block).replace(chr(10), '<br>')}</p></aside>")
        elif block.lower() in ("le conseil pixel", "le conseil de pixel"):
            body.append('<aside class="tip"><h2>Le conseil PIXEL</h2>')
        elif body and body[-1].startswith('<aside class="tip"') and not body[-1].endswith('</aside>'):
            body.append(f"<p>{inline(block).replace(chr(10), '<br>')}</p></aside>")
        elif explicit_heading or (len(block) < 100 and len(block.split()) <= 12 and not re.search(r"[.!?]$", block) and "\n" not in block):
            heading_id = f"section-{len(heading_items) + 1}"
            heading_items.append((heading_id, block))
            body.append(f'<h2 id="{heading_id}">{esc(block)}</h2>')
            matching_media = [m for m in (a.get("media") or []) if m.get("afterHeading") == block and m.get("src")]
            if matching_media:
                figures = []
                for media_item in matching_media:
                    media_src = media_item["src"]
                    if not re.match(r"^(?:https?:)?//|^data:", media_src, re.I):
                        media_src = BASE + "/" + media_src.lstrip("./")
                    figures.append(
                        f'<figure class="inline-media"><img loading="lazy" decoding="async" src="{esc(media_src)}" alt="{esc(media_item.get("alt") or block)}"><figcaption>{esc(media_item.get("caption") or "")}</figcaption></figure>'
                    )
                body.append('<div class="editorial-visuals">' + "".join(figures) + '</div>')
        elif len(block.splitlines()) > 1 and all(line.strip().startswith("- ") for line in block.splitlines()):
            items = "".join(
                f"<li>{inline(line.strip()[2:])}</li>"
                for line in block.splitlines()
            )
            body.append(f'<ul class="guide-bullets">{items}</ul>')
        elif len(block.splitlines()) > 1 and all(re.match(r"^\d+\.\s+", line.strip()) for line in block.splitlines()):
            items = "".join(
                f"<li>{inline(line.strip().split('.', 1)[1].strip())}</li>"
                for line in block.splitlines()
            )
            body.append(f'<ol class="guide-steps">{items}</ol>')
        else:
            body.append(f"<p>{inline(block).replace(chr(10), '<br>')}</p>")
    reading_minutes = max(1, round(len(re.findall(r"\w+", a.get("content") or "")) / 190))
    toc = ""
    if a.get("type") in ("guide", "news") and len(heading_items) >= 3:
        toc = '<nav class="guide-toc" aria-label="Sommaire de l’article"><strong>Dans cet article</strong><ol>' + "".join(
            f'<li><a href="#{heading_id}">{esc(label)}</a></li>' for heading_id, label in heading_items
        ) + '</ol></nav>'
    guide_cta = ""
    if a.get("type") == "guide":
        guide_cta = '<aside class="guide-cta"><div><span>À VOUS DE JOUER</span><h2>Envie de mettre ce guide en pratique ?</h2><p>Ouvrez la carte interactive de Leonida et explorez les repères à votre rythme.</p></div><a href="' + BASE + '/carte-leonida.html">Ouvrir l’Atlas interactif ↗</a></aside>'
    gallery_items = []
    for m in a.get("media") or []:
        if m.get("src") and not m.get("afterHeading"):
            gallery_items.append(f'<figure><img loading="lazy" decoding="async" src="{esc(m["src"])}" alt="{esc(m.get("alt") or a.get("title"))}"><figcaption>{esc(m.get("caption") or "Capture du jeu")}</figcaption></figure>')
    gallery = ""
    if gallery_items:
        gallery = '<section aria-labelledby="gallery-title"><h2 id="gallery-title">Captures du jeu</h2><div class="gallery">' + "".join(gallery_items) + '</div><p class="source">Images : Rockstar Games, <a href="https://www.rockstargames.com/VI/media/screenshots" rel="noopener">galerie officielle</a>.</p></section>'
    source_items = []
    if a.get("sourceUrl"):
        source_items.append((a["sourceUrl"], a.get("sourceLabel") or a["sourceUrl"]))
    for item in a.get("sourceLinks") or []:
        if item.get("url") and item.get("label") and item["url"] not in [url for url, _ in source_items]:
            source_items.append((item["url"], item["label"]))
    source = '<p class="source">Sources et références : ' + ' · '.join(
        f'<a href="{esc(url)}" rel="noopener">{esc(label)}</a>'
        for url, label in source_items
    ) + '</p>' if source_items else ""
    # Build useful contextual links instead of showing the same unrelated articles everywhere.
    def terms(item):
        raw = " ".join(str(item.get(k) or "") for k in ("title", "excerpt", "category", "universe", "type"))
        words = re.findall(r"[a-zà-ÿ0-9]{3,}", raw.lower())
        stop = {"dans", "pour", "avec", "plus", "votre", "vous", "comment", "guide", "actualite", "actualité", "jeux", "video", "vidéo", "pixel", "francophone", "gta", "gta6", "gtaiv"}
        return set(words) - stop
    current_terms = terms(a)
    published_by_slug = {
        item.get("slug"): item for item in all_articles
        if item.get("slug") and item.get("published") is True
    }
    curated_slugs = a.get("relatedArticles") or []
    related = [
        published_by_slug[related_slug]
        for related_slug in curated_slugs
        if related_slug != slug and related_slug in published_by_slug
    ][:3]
    if not related:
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
            if score >= 5:
                related_candidates.append((score, candidate.get("date") or "", candidate))
        related_candidates.sort(key=lambda row: (row[0], row[1]), reverse=True)
        related = [row[2] for row in related_candidates[:3]]
    related_html = '<aside class="related"><h2>À lire aussi</h2><ul>' + "".join(f'<li><a href="{BASE}/articles/{esc(x["slug"])}/">{esc(x.get("title"))}</a></li>' for x in related) + '</ul></aside>' if related else ""
    schema = {
        "@context": "https://schema.org", "@type": "NewsArticle" if a.get("type") == "news" else "Article",
        "headline": a.get("title"), "description": a.get("seoDescription") or a.get("excerpt"), "articleSection": a.get("category"), "keywords": a.get("keywords") or [x for x in (a.get("universe"), a.get("category"), "GTA VI", "jeux vidéo") if x],
        "datePublished": date_value, "dateModified": a.get("updated") or date_value, "inLanguage": "fr-FR",
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "author": {"@type": "Organization", "name": "PIXEL FRANCOPHONE", "url": BASE + "/apropos.html"},
        "publisher": {"@type": "Organization", "name": "PIXEL FRANCOPHONE", "logo": {"@type": "ImageObject", "url": BASE + "/pixel-logo-final.png"}},
        "isAccessibleForFree": True
    }
    schema_images = [image_url] if image_url else []
    for media_item in (a.get("media") or []):
        media_src = media_item.get("src")
        if media_src:
            if not re.match(r"^(?:https?:)?//|^data:", media_src, re.I):
                media_src = BASE + "/" + media_src.lstrip("./")
            if media_src not in schema_images:
                schema_images.append(media_src)
    if schema_images:
        schema["image"] = schema_images
    og_image_meta = f'<meta property="og:image" content="{image}">' if image_url else ""
    twitter_image_meta = f'<meta name="twitter:image" content="{image}">' if image_url else ""
    parent_name = "Cartes" if a.get("type") == "dossier" else ("Guides GTA VI" if a.get("type") == "guide" or a.get("category") == "Guides & astuces" else "Actualités")
    parent_path = "/guides.html" if parent_name == "Guides GTA VI" else "/actualites.html"
    parent_url = BASE + (parent_path[:-5] if CLEAN_HTML_URLS and parent_path.endswith(".html") else parent_path)
    breadcrumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": parent_name, "item": parent_url},
        {"@type": "ListItem", "position": 3, "name": a.get("title"), "item": url}
    ]}
    ld, breadcrumb_ld = json_script(schema), json_script(breadcrumb)
    faq_items = [item for item in (a.get("faq") or []) if item.get("question") and item.get("answer")]
    faq_html = ""
    faq_ld = ""
    if faq_items:
        faq_html = '<section class="article-faq" aria-labelledby="faq-title"><h2 id="faq-title">Questions fréquentes</h2>' + "".join(
            f'<details><summary>{esc(item["question"])}</summary><p>{esc(item["answer"])}</p></details>'
            for item in faq_items
        ) + '</section>'
        faq_schema = {
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": item["question"],
                 "acceptedAnswer": {"@type": "Answer", "text": item["answer"]}}
                for item in faq_items
            ]
        }
        faq_ld = f'<script type="application/ld+json">{json_script(faq_schema)}</script>'
    hero_alt = esc(a.get('imageAlt') or a.get('title'))
    hero = f'<img class="hero" src="{image}" alt="{hero_alt}" fetchpriority="high">' if image_url else f'<div class="hero-placeholder" role="img" aria-label="{hero_alt}"><span>PIXEL FRANCOPHONE · GTA VI</span><strong>{esc(a.get("heroLabel") or "ACTUALITÉ GTA VI")}</strong><small>{esc(a.get("category") or "Gaming")}</small></div>'
    modified_date = a.get("updated") or date_value
    date_display = f'<p class="date"><time datetime="{esc(date_value)}">Publié le {esc(date_value)}</time>'
    if modified_date and modified_date != date_value:
        date_display += f' · <time datetime="{esc(modified_date)}">Mis à jour le {esc(modified_date)}</time>'
    date_display += f' · {reading_minutes} min de lecture</p>'
    return f'''<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{seo_title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{url}"><link rel="icon" type="image/png" href="{BASE}/pixel-logo-final.png"><link rel="apple-touch-icon" href="{BASE}/pixel-logo-final.png"><meta name="robots" content="index,follow,max-image-preview:large">
<link rel="alternate" type="application/atom+xml" title="PIXEL FRANCOPHONE — Actualités" href="{BASE}/feed.xml">
<meta property="og:type" content="article"><meta property="og:site_name" content="PIXEL FRANCOPHONE"><meta property="og:locale" content="fr_FR"><meta property="og:title" content="{seo_title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="article:published_time" content="{esc(date_value)}"><meta property="article:modified_time" content="{esc(modified_date)}">{og_image_meta}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{seo_title}"><meta name="twitter:description" content="{desc}">{twitter_image_meta}
<script type="application/ld+json">{ld}</script><script type="application/ld+json">{breadcrumb_ld}</script>{faq_ld}
<style>
*{{box-sizing:border-box}}html{{scroll-padding-top:104px;scroll-behavior:smooth}}#reading-progress{{position:fixed;inset:0 auto auto 0;width:0;height:4px;background:linear-gradient(90deg,#ec00c8,#922bff 60%,#ff7135);z-index:2000;transition:width .08s linear}}body{{margin:0;color:#201b28;background:#fcfbfe;font:17px/1.85 Inter,Arial,sans-serif;-webkit-font-smoothing:antialiased}}header{{position:sticky;top:0;z-index:1000;width:100%;margin:0;padding:0 20px;background:rgba(255,255,255,.94);border-bottom:1px solid #eee8f4;box-shadow:0 5px 22px rgba(32,18,48,.045);backdrop-filter:blur(14px)}}.header-inner{{width:min(1120px,100%);min-height:72px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:24px}}header .brand{{flex:0 0 auto;font-weight:900;letter-spacing:.025em;text-decoration:none;color:#8127dc;font-size:16px;white-space:nowrap}}.site-nav{{display:flex;align-items:center;justify-content:flex-end;gap:6px;min-width:0}}.site-nav a{{display:inline-flex;align-items:center;min-height:42px;padding:0 12px;border-radius:9px;color:#4c4356;text-decoration:none;font-size:13px;font-weight:750;white-space:nowrap;transition:background .18s ease,color .18s ease}}.site-nav a:hover,.site-nav a[aria-current=page]{{background:#f4eaff;color:#7020c4}}main,footer{{width:min(820px,calc(100% - 36px));margin:auto}}main{{padding:42px 0 76px}}.crumbs{{font-size:13px;color:#696271;margin:0 0 24px;line-height:1.7}}.crumbs a{{font-weight:700;text-decoration:underline;text-underline-offset:3px}}.tag{{display:inline-flex;padding:7px 12px;border-radius:30px;background:#f2e7ff;color:#7020c4;font-size:11px;font-weight:850;text-transform:uppercase;letter-spacing:1.1px}}h1{{font-size:clamp(36px,5.2vw,58px);letter-spacing:-.035em;line-height:1.07;margin:14px 0 16px;max-width:18ch}}.lead{{font-size:clamp(18px,2vw,21px);color:#575160;line-height:1.65;margin:16px 0 22px;max-width:68ch}}.date{{font-size:13px;color:#686171;margin:0 0 16px}}.hero{{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;object-position:center;border-radius:18px;margin:26px 0 34px;box-shadow:0 18px 48px rgba(34,20,48,.12)}}.hero-placeholder{{display:flex;position:relative;overflow:hidden;isolation:isolate;aspect-ratio:16/9;min-height:210px;flex-direction:column;justify-content:flex-end;gap:12px;padding:clamp(24px,6vw,58px);margin:26px 0 34px;border:1px solid #5b347b;border-radius:18px;background:radial-gradient(ellipse at 78% 18%,rgba(244,0,190,.48),transparent 35%),radial-gradient(ellipse at 15% 90%,rgba(43,190,255,.24),transparent 42%),linear-gradient(125deg,#151020,#302044 56%,#101b31);color:#fff;box-shadow:0 18px 48px rgba(34,20,48,.16)}}.hero-placeholder:after{{content:"VI";position:absolute;z-index:-1;right:5%;top:-20%;font-size:clamp(160px,35vw,360px);font-weight:950;line-height:1;color:rgba(255,255,255,.055);letter-spacing:-.1em}}.hero-placeholder span{{font-size:11px;font-weight:850;letter-spacing:2px;color:#eacbff}}.hero-placeholder strong{{max-width:16ch;font-size:clamp(28px,5vw,54px);line-height:1.04;letter-spacing:-.04em}}.hero-placeholder small{{width:max-content;padding:6px 11px;border:1px solid rgba(255,255,255,.28);border-radius:99px;background:rgba(255,255,255,.09);font-size:12px;font-weight:750}}.article-body{{max-width:72ch;margin:auto;color:#292431;font-size:18px;line-height:1.9}}.article-body p{{margin:0 0 1.45em}}.article-body strong{{color:#4d176e;font-weight:800}}.article-body .guide-bullets{{display:grid;gap:9px;margin:16px 0 28px;padding:0;list-style:none}}.article-body .guide-bullets li{{position:relative;padding:11px 15px 11px 38px;border:1px solid #ece4f3;border-radius:12px;background:#fff;line-height:1.65}}.article-body .guide-bullets li:before{{content:"";position:absolute;left:16px;top:20px;width:8px;height:8px;border-radius:50%;background:#922bff}}.article-body .guide-steps{{counter-reset:guide-step;display:grid;gap:11px;margin:18px 0 30px;padding:0;list-style:none}}.article-body .guide-steps li{{counter-increment:guide-step;position:relative;padding:15px 18px 15px 58px;border:1px solid #e8def2;border-radius:14px;background:linear-gradient(120deg,#fff,#fcf9ff);box-shadow:0 7px 18px rgba(35,18,50,.035);line-height:1.75}}.article-body .guide-steps li:before{{content:counter(guide-step);position:absolute;left:15px;top:14px;display:grid;place-items:center;width:29px;height:29px;border-radius:9px;background:#f1e4ff;color:#7020c4;font-size:13px;font-weight:850}}.share-tools{{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:34px 0;padding:16px 18px;border:1px solid #e8def1;border-radius:14px;background:#faf7fd}}.share-tools strong{{font-size:14px;color:#40334d}}.share-tools button{{min-height:42px;padding:0 15px;border:1px solid #d8c6e8;border-radius:999px;background:#fff;color:#6423a0;font:700 14px Inter,Arial,sans-serif;cursor:pointer}}.share-tools button:focus-visible{{outline:3px solid #9a55dc;outline-offset:3px}}.share-status{{flex-basis:100%;margin:0;color:#51465c;font-size:13px}}.article-body h2{{margin:2.1em 0 .7em;padding-left:14px;border-left:4px solid #922bff;font-size:clamp(25px,3vw,31px);letter-spacing:-.02em;line-height:1.2;color:#211a2b;scroll-margin-top:125px}}.guide-toc{{margin:28px 0 34px;padding:22px 24px;border:1px solid #e8def2;border-radius:17px;background:linear-gradient(135deg,#fff,#faf5ff);box-shadow:0 12px 30px rgba(35,18,50,.045)}}.guide-toc strong{{display:block;margin-bottom:10px;color:#33243f;font-size:17px}}.guide-toc ol{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 24px;margin:0;padding-left:22px;color:#7020c4}}.guide-toc li{{padding-left:3px;line-height:1.5}}.guide-toc a{{font-size:14px;font-weight:650;text-decoration:underline;text-underline-offset:3px}}.guide-cta{{display:flex;align-items:center;justify-content:space-between;gap:22px;margin:44px 0;padding:25px 28px;border-radius:20px;background:linear-gradient(115deg,#241532,#49215e 62%,#7d2c9c);color:#fff;box-shadow:0 16px 38px rgba(45,19,66,.16)}}.guide-cta span{{font-size:11px;font-weight:850;letter-spacing:1.8px;color:#e8c9ff}}.guide-cta h2{{margin:7px 0 5px;font-size:clamp(23px,3vw,30px);line-height:1.15}}.guide-cta p{{margin:0;color:#eee3f6;font-size:14px;line-height:1.65}}.guide-cta a{{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:12px 18px;border-radius:999px;background:#fff;color:#5e1b91;font-size:13px;font-weight:850;text-decoration:none}}.guide-cta a:hover{{background:#f4e7ff}}.guide-cta a:focus-visible,.guide-toc a:focus-visible{{outline:3px solid #edb9ff;outline-offset:3px}}a{{color:#7020c4;text-underline-offset:3px}}.tip{{padding:22px 24px;background:linear-gradient(135deg,#faf5ff,#f3eaff);border:1px solid #eadcf9;border-left:4px solid #922bff;border-radius:0 14px 14px 0;margin:32px 0;color:#292333}}.quick-answer{{margin:26px 0 34px;padding:22px 25px;border:1px solid #dfcef1;border-left:5px solid #922bff;border-radius:0 18px 18px 0;background:linear-gradient(125deg,#f8f0ff,#fff 78%);box-shadow:0 12px 30px rgba(49,20,75,.07)}}.quick-answer h2{{margin:0 0 9px;padding:0;border:0;color:#7020c4;font-size:21px;letter-spacing:-.01em}}.quick-answer p{{margin:0;font-size:16px;line-height:1.75;color:#40364a}}.tip h2{{margin:0 0 8px;color:#7020c4}}.gallery{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}}figure{{margin:0;min-width:0}}figure img{{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:12px}}.inline-media{{margin:24px 0 34px;border:1px solid #e8def2;border-radius:18px;overflow:hidden;background:#fff;box-shadow:0 12px 30px rgba(35,18,50,.06)}}.inline-media img{{display:block;width:100%;height:auto;aspect-ratio:auto;object-fit:contain;background:#f7f2fb}}.inline-media figcaption{{padding:11px 16px 13px;font-size:13px;color:#625b69;line-height:1.55}}figcaption,.source,footer{{font-size:13px;color:#625b69;line-height:1.65}}.source{{margin-top:16px}}.related{{border:1px solid #eee6f5;background:#fff;border-radius:16px;margin-top:42px;padding:20px 24px}}.related h2{{margin:0 0 12px;font-size:24px}}.related ul{{margin:0;padding-left:20px}}.related li{{margin:9px 0}}footer{{border-top:1px solid #eee8f4;padding:22px 0 35px}}footer nav{{display:flex;flex-wrap:wrap;gap:8px 16px;margin-top:10px}}footer nav a{{font-weight:650}}@media(max-width:720px){{header{{padding:0 14px}}.header-inner{{min-height:66px;display:block;padding:10px 0 8px}}header .brand{{display:block;margin:0 0 7px;font-size:14px}}.site-nav{{justify-content:flex-start;overflow-x:auto;overflow-y:hidden;scrollbar-width:none;gap:3px;padding-bottom:2px;overscroll-behavior-x:contain}}.site-nav::-webkit-scrollbar{{display:none}}.site-nav a{{min-height:36px;padding:0 10px;font-size:12px}}html{{scroll-padding-top:112px}}main{{padding:28px 0 56px}}.gallery{{grid-template-columns:1fr}}.guide-toc ol{{grid-template-columns:1fr}}.guide-cta{{align-items:flex-start;flex-direction:column;padding:22px}}.guide-cta a{{width:100%}}.hero{{border-radius:13px;margin:20px 0 27px}}.article-body{{font-size:17px;line-height:1.85}}.related{{padding:18px}}}}@media(prefers-reduced-motion:reduce){{*{{scroll-behavior:auto!important;transition:none!important}}}}
.article-faq{{margin:42px 0;padding:24px;border:1px solid #e9e1f1;border-radius:16px;background:#fff}}.article-faq h2{{margin:0 0 16px;font:700 30px/1.1 Rajdhani,Arial,sans-serif;color:#21152d}}.article-faq details{{border-top:1px solid #eee8f4;padding:15px 0}}.article-faq summary{{cursor:pointer;color:#292033;font-weight:750;line-height:1.5}}.article-faq details p{{margin:10px 0 0;color:#51495b;font-size:16px;line-height:1.75}}.article-faq summary:focus-visible{{outline:3px solid #922bff;outline-offset:4px;border-radius:4px}}@media(max-width:600px){{.article-faq{{padding:18px;margin:32px 0}}.article-faq h2{{font-size:27px}}.article-faq details p{{font-size:15px}}}}

/* PIXEL — Finition éditoriale premium des pages d'articles */
body{{background:radial-gradient(ellipse at 50% 0%,#f7f0ff 0,transparent 560px),#fbfafd}}
main{{width:min(980px,calc(100% - 34px));margin:34px auto 80px;padding:clamp(22px,5vw,58px);background:#fff;border:1px solid #eee7f4;border-radius:26px;box-shadow:0 22px 70px rgba(39,20,58,.07)}}
.crumbs{{margin:0 auto 24px;color:#786d82;font-size:13px}}
article h1{{max-width:820px;margin:17px 0 12px;font-size:clamp(42px,7vw,72px);line-height:.98;letter-spacing:-.02em;color:#1b1424}}
.tag{{background:#f4eaff;color:#7020bd;padding:8px 14px;border-radius:999px;font-weight:800;letter-spacing:1px}}
.date{{display:inline-flex;padding:7px 12px;border-radius:999px;background:#f7f4fa;color:#766b80;font-size:12px}}
.lead{{max-width:760px;font-size:clamp(18px,2.1vw,22px);line-height:1.65;color:#62576e}}
.hero{{border:1px solid #e8def1;border-radius:20px;box-shadow:0 24px 55px rgba(28,16,43,.16)}}
.article-body h2{{position:relative;margin:2.1em 0 .8em;padding:0 0 12px;border:0;border-bottom:1px solid #eee6f4;font-size:clamp(29px,4vw,38px);line-height:1.08}}
.article-body h2:after{{content:"";position:absolute;left:0;bottom:-1px;width:74px;height:3px;border-radius:3px;background:linear-gradient(110deg,#ed35b9,#8d42e8,#ff8655)}}
.quick-answer,.tip{{margin:30px 0;padding:22px 25px;border:1px solid #e9dafa;border-left:5px solid #8e3cda;border-radius:0 17px 17px 0;background:linear-gradient(120deg,#faf5ff,#fff)}}
.quick-answer h2,.tip h2{{margin:0 0 10px;font-size:29px}}
.guide-toc{{padding:24px 26px;border:1px solid #e9def4;border-radius:18px;background:linear-gradient(145deg,#fcfaff,#f5edff)}}
.guide-toc strong{{font-size:25px}}
.guide-toc ol{{columns:2;column-gap:30px}}
.guide-toc li{{break-inside:avoid;padding:3px 0}}.editorial-visuals{{margin:30px 0 38px}}.editorial-visuals .inline-media{{margin:0;border:1px solid #e8def1;border-radius:20px;overflow:hidden;background:#17152d;box-shadow:0 16px 38px rgba(35,18,50,.10)}}.editorial-visuals .inline-media img{{display:block;width:100%;height:auto;aspect-ratio:auto;object-fit:contain;background:#17152d}}.editorial-visuals figcaption{{padding:13px 17px 15px;background:#fff;color:#655b70;font-size:13px}}.article-body>h2{{scroll-margin-top:135px}}.article-body>p:first-child{{font-size:19px;color:#43384d}}.article-body>p:first-child::first-letter{{float:left;margin:8px 10px 0 0;color:#8d3dd0;font-size:3.3em;font-weight:900;line-height:.75}}
.related,.article-faq{{margin:40px 0;padding:24px;border:1px solid #e9e1f1;border-radius:18px;background:#fcfaff}}
.related h2,.article-faq h2{{margin-top:0}}
.related a{{color:#7020c4;font-weight:750}}
.gallery img{{border-radius:15px}}
@media(max-width:620px){{main{{width:calc(100% - 20px);margin:18px auto 48px;padding:20px 17px;border-radius:19px}}article h1{{font-size:clamp(39px,11vw,52px)}}.guide-toc ol{{columns:1}}.hero{{aspect-ratio:4/3}}}}

</style></head><body><div id="reading-progress" role="progressbar" aria-label="Progression de lecture" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"></div><header><div class="header-inner"><a class="brand" href="{BASE}/">PIXEL FRANCOPHONE</a><nav class="site-nav" aria-label="Navigation principale"><a href="{BASE}/actualites.html"{' aria-current="page"' if parent_name == "Actualités" else ""}>Actualités</a><a href="{BASE}/guides.html"{' aria-current="page"' if parent_name == "Guides GTA VI" else ""}>Guides</a><a href="{BASE}/cartes.html">Cartes</a><a href="{BASE}/personnages.html">Personnages</a><a href="{BASE}/communaute.html">Communauté</a></nav></div></header><main><nav class="crumbs" aria-label="Fil d’Ariane"><a href="{BASE}/">Accueil</a> › <a href="{parent_url}">{parent_name}</a> › {title}</nav><article><span class="tag">{esc(a.get("category") or "Gaming")}</span><h1>{title}</h1>{date_display}<p class="lead">{desc}</p>{hero}{toc}<div class="article-body">{''.join(body)}</div>{faq_html}<section class="share-tools" aria-label="Partager cet article"><strong>Vous avez aimé cet article ?</strong><button type="button" id="share-native">Partager</button><button type="button" id="share-copy">Copier le lien</button><p class="share-status" id="share-status" aria-live="polite"></p></section>{guide_cta}{gallery}{source}{related_html}</article></main><footer><a href="{BASE}/">PIXEL FRANCOPHONE</a> · Média indépendant · Non affilié à Rockstar Games.<nav aria-label="Explorer le site"><a href="{BASE}/guides.html">Guides GTA VI</a> · <a href="{BASE}/cartes.html">Carte interactive de Leonida</a> · <a href="{BASE}/personnages.html">Personnages GTA VI</a> · <a href="{BASE}/actualites.html">Actualités jeux vidéo</a> · <a href="{BASE}/mentions-legales.html">Mentions légales</a></nav></footer><script>(function(){{const bar=document.getElementById("reading-progress");const article=document.querySelector("article");if(!bar||!article)return;function update(){{const rect=article.getBoundingClientRect();const total=article.offsetHeight-window.innerHeight;const passed=Math.max(0,Math.min(total,-rect.top));const value=total>0?Math.round(passed/total*100):100;bar.style.width=value+"%";bar.setAttribute("aria-valuenow",String(value));}}window.addEventListener("scroll",update,{{passive:true}});window.addEventListener("resize",update);update();}})();(function(){{const share=document.getElementById("share-native");const copy=document.getElementById("share-copy");const status=document.getElementById("share-status");if(!share||!copy||!status)return;const data={{title:document.title,url:window.location.href}};function fallbackCopy(){{const field=document.createElement("textarea");field.value=data.url;field.setAttribute("readonly","");field.style.position="fixed";field.style.opacity="0";document.body.appendChild(field);field.focus();field.select();field.setSelectionRange(0,field.value.length);let ok=false;try{{ok=document.execCommand("copy");}}catch(error){{ok=false;}}field.remove();return ok;}}function copyLink(){{if(navigator.clipboard&&window.isSecureContext){{return navigator.clipboard.writeText(data.url).then(()=>true).catch(()=>fallbackCopy());}}return Promise.resolve(fallbackCopy());}}copy.addEventListener("click",()=>{{copyLink().then(ok=>{{status.textContent=ok?"Lien copié. Vous pouvez le partager !":"Copie automatique indisponible : copiez l’adresse depuis la barre du navigateur.";}});}});share.addEventListener("click",()=>{{if(navigator.share){{try{{const result=navigator.share(data);if(result&&typeof result.catch==="function")result.catch(error=>{{if(error&&error.name!=="AbortError")status.textContent="Le partage n’a pas pu être ouvert.";}});}}catch(error){{status.textContent="Le partage n’a pas pu être ouvert.";}}}}else{{copyLink().then(ok=>{{status.textContent=ok?"Lien copié. Vous pouvez le partager !":"Partage indisponible : copiez l’adresse depuis la barre du navigateur.";}});}}}});}})();</script></body></html>'''

def add_page_meta(path, content):
    if path in NOINDEX:
        robots_tag = '<meta name="robots" content="noindex,follow">'
        if re.search(r'<meta\s+name=["\']robots["\'][^>]*>', content, re.I):
            content = re.sub(r'<meta\s+name=["\']robots["\'][^>]*>', robots_tag, content, count=1, flags=re.I)
        else:
            content = re.sub(r"</head>", robots_tag + "</head>", content, count=1, flags=re.I)
        if not re.search(r'<meta\s+name=["\']description["\']', content, re.I):
            description = esc(NOINDEX_DESCRIPTIONS.get(path, "Espace privé PIXEL FRANCOPHONE."))
            description_tag = '<meta name="description" content="' + description + '">'
            content = re.sub(r"</head>", description_tag + "</head>", content, count=1, flags=re.I)
        return content
    title = re.search(r"<title>(.*?)</title>", content, re.I | re.S)
    desc = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)["\']', content, re.I)
    if not title or not desc:
        return content
    page_url = public_page_url(path)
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
<link rel="icon" type="image/png" href="{BASE}/pixel-logo-final.png"><link rel="apple-touch-icon" href="{BASE}/pixel-logo-final.png">
<meta name="robots" content="index,follow,max-image-preview:large">
<link rel="alternate" type="application/atom+xml" title="PIXEL FRANCOPHONE — Actualités" href="{BASE}/feed.xml">
<meta property="og:type" content="website"><meta property="og:site_name" content="PIXEL FRANCOPHONE"><meta property="og:locale" content="fr_FR"><meta property="og:title" content="{esc(t)}"><meta property="og:description" content="{esc(d)}"><meta property="og:url" content="{page_url}"><meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(t)}"><meta name="twitter:description" content="{esc(d)}"><meta name="twitter:image" content="{image}">
'''
    marker = re.search(r'<meta\s+name=["\']description["\'][^>]*>', content, re.I)
    if marker:
        content = content[:marker.end()] + additions + content[marker.end():]
    # Enforce one page-specific canonical URL, replacing any stale or incorrect tag.
    content = re.sub(r'<link\b(?=[^>]*\brel=["\']canonical["\'])[^>]*>', "", content, flags=re.I)
    content = content.replace("</head>", f'<link rel="canonical" href="{page_url}">\n</head>', 1)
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
        p.write_text(add_page_meta(rel, p.read_text(encoding="utf-8")), encoding="utf-8")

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
    card_markup = "".join(
        '<article class="article-card">'
        + (f'<img loading="lazy" decoding="async" src="{esc((BASE + "/" + str(a.get("image")).lstrip("./")) if a.get("image") and not re.match(r"^(?:https?:)?//|^data:", str(a.get("image")), re.I) else a.get("image"))}" alt="{esc(a.get("imageAlt") or a.get("title"))}">' if a.get("image") else "")
        + '<div><span class="tag">' + esc(a.get("category") or "Gaming") + '</span>'
        + '<h2><a href="' + BASE + '/articles/' + esc(a["slug"]) + '/">' + esc(a.get("title")) + '</a></h2>'
        + '<p>' + esc(a.get("excerpt")) + '</p>'
        + '<a class="back" href="' + BASE + '/articles/' + esc(a["slug"]) + '/">Lire l’article ↗</a></div></article>'
        for a in sorted(published, key=lambda x: x.get("date") or "", reverse=True)
    )
    marker_start = "<!-- PIXEL_ARTICLE_CARDS -->"
    marker_end = "<!-- /PIXEL_ARTICLE_CARDS -->"
    if marker_start in content and marker_end in content:
        before, remainder = content.split(marker_start, 1)
        _, after = remainder.split(marker_end, 1)
        content = before + marker_start + card_markup + marker_end + after
    else:
        content = content.replace(
            '<div id="articles" class="article-grid"></div>',
            '<div id="articles" class="article-grid">' + card_markup + '</div>'
        )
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


# Build a crawlable HTML directory so every public destination has a plain anchor path.
site_map_page = ROOT / "plan-du-site.html"
if site_map_page.exists():
    content = site_map_page.read_text(encoding="utf-8")
    content = content.replace("https://pixelfrancophone.github.io/pixel-francophone", BASE)
    article_links = "\n".join(
        f'<li><a href="{BASE}/articles/{esc(a["slug"])}/">{esc(a.get("title"))}</a><span>{esc(a.get("excerpt") or "")}</span></li>'
        for a in sorted(published, key=lambda x: x.get("date") or "", reverse=True)
    )
    if "<!-- PIXEL_ARTICLE_SITEMAP -->" not in content:
        raise SystemExit("HTML sitemap article-list insertion marker is missing.")
    content = content.replace("<!-- PIXEL_ARTICLE_SITEMAP -->", article_links, 1)
    site_map_page.write_text(content, encoding="utf-8")

# Add a consistent, crawlable HTML-sitemap path to public and article footers.
footer_targets = [ROOT / rel for rel in PUBLIC]
footer_targets.extend((ROOT / "articles").glob("*/index.html"))
for page in footer_targets:
    if not page.is_file():
        continue
    content = page.read_text(encoding="utf-8")
    if "plan-du-site.html" in content:
        continue
    footer_end = content.rfind("</footer>")
    if footer_end < 0:
        continue
    nav_end = content.rfind("</nav>", 0, footer_end)
    link = f'<a href="{BASE}/plan-du-site.html">Plan du site</a>'
    if nav_end >= 0:
        content = content[:nav_end] + link + content[nav_end:]
    else:
        content = content[:footer_end] + f'<p><a href="{BASE}/plan-du-site.html">Plan du site</a></p>' + content[footer_end:]
    page.write_text(content, encoding="utf-8")

def absolute_sitemap_image(src):
    """Return an absolute HTTP(S) URL for an image sitemap entry."""
    src = str(src or "").strip()
    if not src or src.lower().startswith("data:"):
        return ""
    if re.match(r"^https?://", src, re.I):
        return src
    if src.startswith("//"):
        return "https:" + src
    # Site-root-relative assets must retain the GitHub Pages project prefix.
    return urljoin(BASE + "/", src.lstrip("/"))

entries = []
for rel in PUBLIC:
    if (ROOT / rel).exists():
        loc = public_page_url(rel)
        entries.append(f"<url><loc>{loc}</loc></url>")

# Normalize canonical URLs for the separately built Atlas and expose its public routes.
atlas_routes = ("", "about/", "documentation/", "credits/", "contributing/", "changelog/", "licenses/")
atlas_urls = []
for route in atlas_routes:
    page = ROOT / "atlas" / route / "index.html"
    if not page.exists():
        continue
    canonical = BASE + "/atlas/" + route
    content = page.read_text(encoding="utf-8")
    if not route:
        # The upstream Atlas is English-first. Localize its static entry page and
        # search metadata for PIXEL's French-speaking audience without changing
        # the interactive application or its underlying data.
        localized_copy = {
            'aria-label="Project pages"': 'aria-label="Pages de l’Atlas"',
            '<span class="project-brand">LEONIDA ATLAS</span>': '<span class="project-brand">ATLAS DE LEONIDA</span>',
            '<p class="project-eyebrow">INDEPENDENT COMMUNITY PROJECT</p>': '<p class="project-eyebrow">PROJET COMMUNAUTAIRE INDÉPENDANT</p>',
            '<h1 id="atlas-introduction-title">GTA 6 Leonida Atlas</h1>': '<h1 id="atlas-introduction-title">Atlas interactif de GTA 6 : Leonida</h1>',
            '<p class="project-lead">Explore an approximate community map of Leonida, inspect cited location evidence and keep personal favorites, notes and collections in your browser.</p>': '<p class="project-lead">Explorez la carte communautaire indicative de Leonida, consultez les sources des lieux et organisez vos favoris, notes et collections dans votre navigateur.</p>',
            '<h2>Sources and approximate geography</h2>': '<h2>Sources et géographie indicative</h2>',
            '<p>The map uses Yanis v16 cartography and GTADB landmark records. Community-estimated positions are distinct from official Rockstar location evidence. This is not an official map, and absent coverage remains unknown.</p>': '<p>La carte s’appuie sur la cartographie Yanis v16 et les fiches de lieux de GTADB. Les positions estimées par la communauté sont distinguées des éléments visuels officiels de Rockstar. PIXEL FRANCOPHONE est un projet indépendant, non affilié à Rockstar Games ; les zones qui ne sont pas documentées restent signalées comme inconnues.</p>',
            'Read the map guide and evidence labels': 'Consulter le guide de la carte et les niveaux de fiabilité',
            'inspect the map sources and attribution': 'consulter les sources et les crédits cartographiques',
            '<h2>Your personal atlas</h2>': '<h2>Votre Atlas personnel</h2>',
            'The interactive map opens with JavaScript. Explore as a guest, save favorites, write notes and organize collections locally in this browser. An optional 3D reconstruction uses the same approximate coordinate frame.': 'La carte interactive se charge avec JavaScript. Vous pouvez l’explorer sans compte, enregistrer des favoris, rédiger des notes et organiser vos collections dans ce navigateur. Une reconstruction 3D facultative utilise le même repère de coordonnées indicatif.',
            'Open the optional 3D explorer': 'Ouvrir l’explorateur 3D (optionnel)',
            'About the GTA 6 Leonida Atlas': 'À propos de l’Atlas de Leonida',
            'How to Use the GTA 6 Leonida Atlas': 'Guide d’utilisation de l’Atlas',
            'Yanis v16 and Leonida Atlas Credits': 'Sources et crédits cartographiques',
            'Contributing to the Leonida Atlas': 'Contribuer à l’Atlas',
            'Leonida Atlas Release History': 'Historique des mises à jour',
            'Leonida Atlas Code and Content Licenses': 'Licences du code et des contenus',
        }
        for original, translated in localized_copy.items():
            if original not in content:
                raise SystemExit(f"Expected Atlas entry copy not found for localization: {original}")
            content = content.replace(original, translated, 1)
        first_label = "Consulter le guide de la carte et les niveaux de fiabilité"
        second_label = "consulter les sources et les crédits cartographiques"
        first_start = content.index(first_label)
        second_start = content.index(second_label, first_start + len(first_label))
        link_section = content[first_start + len(first_label):second_start]
        link_section, conjunction_count = re.subn(r'\bor\b', 'ou', link_section, count=1, flags=re.I)
        if conjunction_count != 1:
            raise SystemExit("Expected English conjunction between Atlas documentation links was not found.")
        content = content[:first_start + len(first_label)] + link_section + content[second_start:]
        content, lang_count = re.subn(r'<html\s+lang="[^"]+"', '<html lang="fr"', content, count=1, flags=re.I)
        if lang_count != 1:
            raise SystemExit("Atlas entry HTML language attribute could not be localized.")
        metadata = (
            (r'<title>.*?</title>', '<title>Carte interactive GTA 6 de Leonida | PIXEL FRANCOPHONE</title>', "title"),
            (r'<meta\b(?=[^>]*\bname="description")[^>]*>', '<meta content="Carte communautaire de GTA 6 : explorez Leonida, consultez les sources des lieux et organisez vos découvertes avec l’Atlas interactif de PIXEL FRANCOPHONE." name="description"/>', "description"),
            (r'<meta\b(?=[^>]*\bproperty="og:title")[^>]*>', '<meta content="Carte interactive GTA 6 de Leonida | PIXEL FRANCOPHONE" property="og:title"/>', "Open Graph title"),
            (r'<meta\b(?=[^>]*\bproperty="og:description")[^>]*>', '<meta content="Carte communautaire de GTA 6 : explorez Leonida, consultez les sources des lieux et organisez vos découvertes avec l’Atlas interactif de PIXEL FRANCOPHONE." property="og:description"/>', "Open Graph description"),
            (r'<meta\b(?=[^>]*\bname="twitter:title")[^>]*>', '<meta content="Carte interactive GTA 6 de Leonida | PIXEL FRANCOPHONE" name="twitter:title"/>', "Twitter title"),
            (r'<meta\b(?=[^>]*\bname="twitter:description")[^>]*>', '<meta content="Carte communautaire de GTA 6 : explorez Leonida, consultez les sources des lieux et organisez vos découvertes avec l’Atlas interactif de PIXEL FRANCOPHONE." name="twitter:description"/>', "Twitter description"),
        )
        for pattern, replacement, label in metadata:
            content, count = re.subn(pattern, replacement, content, count=1, flags=re.I)
            if count != 1:
                raise SystemExit(f"Expected Atlas {label} metadata not found.")
        if 'property="og:locale"' not in content:
            content = content.replace("</head>", '<meta content="fr_FR" property="og:locale"/></head>', 1)
        if 'application/ld+json' not in content:
            atlas_schema = {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": "Carte interactive GTA 6 de Leonida | PIXEL FRANCOPHONE",
                "description": "Carte communautaire de GTA 6 : explorez Leonida, consultez les sources des lieux et organisez vos découvertes avec l’Atlas interactif de PIXEL FRANCOPHONE.",
                "url": canonical,
                "inLanguage": "fr-FR",
                "isPartOf": {"@type": "WebSite", "name": "PIXEL FRANCOPHONE", "url": BASE + "/"}
            }
            atlas_ld = json_script(atlas_schema)
            content = content.replace("</head>", f'<script type="application/ld+json">{atlas_ld}</script></head>', 1)
        atlas_guide = """<section class="atlas-seo-guide" aria-labelledby="atlas-use-title">
<h2 id="atlas-use-title">Comment utiliser la carte GTA 6 de Leonida</h2>
<p>Recherchez un lieu par son nom, sa catégorie, ses étiquettes ou sa référence de source. Affinez les résultats avec les filtres, puis sélectionnez un marqueur pour consulter sa fiche, ses coordonnées et les éléments qui documentent son emplacement. L’Atlas utilise un repère de coordonnées propre à la carte du jeu : les axes X et Y ne correspondent pas à des coordonnées GPS. Un lieu peut être identifié sans que sa position exacte soit confirmée ; consultez donc toujours les indications de fiabilité et les sources associées.</p>
<h2>Comprendre les niveaux de fiabilité</h2>
<p><strong>Confirmé</strong> indique qu’une source visuelle officielle étaye l’identité ou l’existence d’un lieu, sans garantir automatiquement la précision de son positionnement communautaire. <strong>Étayé</strong> désigne une fiche communautaire accompagnée d’éléments de contexte exploitables. <strong>Approximatif</strong> signale une position estimée, une carte généralisée ou une géométrie reconstituée. <strong>Inconnu</strong> signifie qu’un nom, une coordonnée ou une source reste manquant ou incertain. Ces libellés décrivent le niveau de preuve disponible : ils ne constituent pas une note de qualité.</p>
<h2>Organiser son exploration</h2>
<p>Utilisez les favoris et les listes de suivi disponibles pour retrouver vos découvertes, notamment les armes uniques et les scans WAiNK. L’Atlas propose aussi des outils de sauvegarde locale : exportez régulièrement vos données au format JSON si vous souhaitez conserver une copie ou la transférer vers un autre navigateur. Gardez votre fichier de sauvegarde dans un emplacement sûr.</p>
<h2>Guides pratiques pour la carte interactive</h2>
<ul>
<li><a href="/pixel-francophone/articles/utiliser-carte-interactive-gta-vi-leonida/">Prendre en main la carte de Leonida en sept étapes</a></li>
<li><a href="/pixel-francophone/articles/rechercher-filtrer-lieux-carte-gta-vi/">Rechercher un lieu et filtrer les repères</a></li>
<li><a href="/pixel-francophone/articles/sauvegarder-progression-carte-gta-vi/">Sauvegarder ses favoris et sa progression</a></li>
<li><a href="/pixel-francophone/articles/suivre-armes-uniques-scans-waink-gta-vi/">Suivre les armes uniques et les scans WAiNK</a></li>
<li><a href="/pixel-francophone/articles/comparer-vehicules-gta-6/">Repérer et comparer les véhicules remarquables</a></li>
</ul>
<p>Pour le détail des commandes et de la méthode de vérification, consultez la <a href="/pixel-francophone/atlas/documentation/">documentation de l’Atlas</a>. Les sources cartographiques, révisions du jeu de données et crédits sont présentés dans les <a href="/pixel-francophone/atlas/credits/">crédits et sources de la carte</a>. Vous pouvez aussi retrouver les autres <a href="/pixel-francophone/cartes.html">cartes de PIXEL</a> et nos <a href="/pixel-francophone/guides.html">guides GTA 6</a>.</p>
</section>"""
        content = content.replace("</article>", atlas_guide + "</article>", 1)
    canonical_tag = f'<link rel="canonical" href="{canonical}">'
    if '<link rel="canonical"' in content:
        content = re.sub(r'<link rel="canonical"[^>]*>', lambda _: canonical_tag, content, count=1, flags=re.I)
    else:
        content = content.replace("</head>", canonical_tag + "</head>", 1)
    og_url_tag = f'<meta property="og:url" content="{canonical}">'
    if '<meta property="og:url"' in content:
        content = re.sub(r'<meta property="og:url"[^>]*>', lambda _: og_url_tag, content, count=1, flags=re.I)
    else:
        content = content.replace("</head>", og_url_tag + "</head>", 1)
    page.write_text(content, encoding="utf-8")
    atlas_urls.append(canonical)
    entries.append(f"<url><loc>{canonical}</loc></url>")

for a in published:
    loc = BASE + "/articles/" + a["slug"] + "/"
    lastmod = f"<lastmod>{esc(a['updated'])}</lastmod>" if a.get("updated") else ""
    # Keep only canonical page URLs while isolating the sitemap parsing issue.
    entries.append(f"<url><loc>{loc}</loc>{lastmod}</url>")
sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(entries) + "\n</urlset>\n"
(ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
# Publish an alternate filename to bypass a potentially cached fetch failure.
(ROOT / "sitemap-pixel.xml").write_text(sitemap, encoding="utf-8")
# Plain-text URL list: independent fallback for crawlers that fail to parse XML.
plain_urls = (
    [public_page_url(rel) for rel in PUBLIC if (ROOT / rel).exists()]
    + atlas_urls
    + [BASE + "/articles/" + a["slug"] + "/" for a in published]
)
(ROOT / "sitemap.txt").write_text("\n".join(plain_urls) + "\n", encoding="utf-8")
(ROOT / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n",
    encoding="utf-8"
)

feed_entries = []
for a in sorted(published, key=lambda x: x.get("date") or "", reverse=True):
    published_at = (a.get("date") or date.today().isoformat()) + "T12:00:00Z"
    updated_at = (a.get("updated") or a.get("date") or date.today().isoformat()) + "T12:00:00Z"
    link = BASE + "/articles/" + a["slug"] + "/"
    feed_entries.append(f'<entry><title>{esc(a.get("title"))}</title><id>{link}</id><link href="{link}"/><published>{published_at}</published><updated>{updated_at}</updated><summary type="text">{esc(a.get("excerpt"))}</summary></entry>')
feed = '<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom"><title>PIXEL FRANCOPHONE — Actualités jeux vidéo</title><id>' + BASE + '/</id><link href="' + BASE + '/feed.xml" rel="self"/><link href="' + public_page_url("actualites.html") + '"/><updated>' + date.today().isoformat() + 'T12:00:00Z</updated><subtitle>Actualités, guides et analyses gaming en français.</subtitle>' + "".join(feed_entries) + '</feed>\n'
(ROOT / "feed.xml").write_text(feed, encoding="utf-8")
print(f"SEO build: {len(PUBLIC)} pages, {len(published)} static articles, {len(entries)} sitemap URLs, Atom feed generated in {ROOT}.")


# Publish a concise, machine-readable content guide for AI-assisted discovery.
# This is an optional convention, not an indexing protocol or a ranking guarantee.
llms_lines = [
    "# PIXEL FRANCOPHONE",
    "",
    "> Média indépendant francophone consacré à GTA VI : actualités, guides, analyses et outils pour explorer Leonida.",
    "",
    "Site : " + BASE + "/",
    "",
    "## Pages principales",
]
llms_pages = [
    ("Accueil", "index.html", "Présentation du média et dernières publications."),
    ("Actualités GTA VI", "actualites.html", "Actualités et informations datées sur GTA VI."),
    ("Guides GTA VI", "guides.html", "Guides pratiques et explications en français."),
    ("Carte interactive de Leonida", "carte-leonida.html", "Carte interactive et repères communautaires de Leonida."),
    ("Cartes et Atlas", "cartes.html", "Accès aux cartes et à l'Atlas."),
    ("Personnages", "personnages.html", "Informations sur les personnages de GTA VI."),
    ("À propos", "apropos.html", "Présentation du projet et de sa ligne éditoriale."),
    ("Documentation de l'Atlas", "atlas/documentation/", "Fonctionnement, filtres et méthode de lecture des données de l'Atlas."),
    ("Sources et crédits de l'Atlas", "atlas/credits/", "Sources cartographiques, crédits et attribution."),
]
for label, path, description in llms_pages:
    target = ROOT / path / "index.html" if path.endswith("/") else ROOT / path
    if target.exists():
        url = public_page_url(path)
        llms_lines.append(f"- [{label}]({url}) : {description}")
llms_lines.extend(["", "## Articles publiés", ""])
for a in sorted(published, key=lambda x: x.get("date") or "", reverse=True):
    url = BASE + "/articles/" + a["slug"] + "/"
    summary = re.sub(r"\s+", " ", str(a.get("excerpt") or "")).strip()
    llms_lines.append(f"- [{a.get('title')}]({url})" + (f" : {summary}" if summary else ""))
llms_lines.extend([
    "",
    "## Flux et index",
    f"- Flux Atom : {BASE}/feed.xml",
    f"- Sitemap XML : {BASE}/sitemap.xml",
    "",
    "## Principes éditoriaux",
    "- Privilégier les sources officielles et les références vérifiables.",
    "- Distinguer les faits confirmés, les informations rapportées et les hypothèses.",
    "- Les positions ou données cartographiques incertaines doivent être présentées comme approximatives ou inconnues.",
    "- Les espaces de compte et les contenus privés ne sont pas des ressources publiques.",
    "- PIXEL FRANCOPHONE est un projet indépendant de fans, non affilié à Rockstar Games ni à Take-Two Interactive.",
    "",
    "Ce fichier est un guide facultatif destiné à faciliter la compréhension du site. Il ne remplace ni robots.txt, ni sitemap.xml, et ne garantit pas l'exploration, l'indexation ou la citation.",
    ""
])
(ROOT / "llms.txt").write_text("\n".join(llms_lines), encoding="utf-8")
