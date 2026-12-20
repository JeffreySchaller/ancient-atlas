#!/usr/bin/env python3
"""
build-seo-pages.py — static SEO page generator (2026-07-13)

WHY: theancientatlas.com is a single-page app; all 612 sites live inside JS
consts, so Google indexes ~1 page and a site: query returns nothing. This
generator turns the data layer into crawlable HTML — no infra change, Netlify
serves it as static files.

EMITS (all under public/):
  sites/<slug>.html   one page per site: unique <title>, meta description,
                      canonical, OG/Twitter tags, the site's desc as body
                      text, Look Closer criteria, walkthrough video links,
                      3 nearest sites (internal links), "Open in the Atlas"
                      deep link (/?site=NAME — already supported by the map),
                      schema.org JSON-LD (TouristAttraction + geo + videos)
  sites/index.html    A–Z directory grouped by region (crawl hub)
  sitemap.xml         root + static pages + library + all site pages
  robots.txt          allow-all + sitemap pointer

Idempotent: output is fully regenerated each run. Run AFTER build.py
(build.py invokes this automatically once the pipeline hook is in place).
"""
import html
import json
import math
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).parent.parent
SARDINIA_GUIDE_SITES = {film["site"] for film in json.loads((REPO_ROOT / "data" / "sardinia-guide.json").read_text())["films"]}
DATA = REPO_ROOT / "data"
OUT = REPO_ROOT / "public" / "sites"
BASE = "https://theancientatlas.com"

CRITERIA_LABELS = {
    "precision": "stones fitted without mortar, almost no gap",
    "hardness": "stone harder than steel",
    "scale": "stones heavier than the period's tools could lift",
    "polygonal": "polygonal, interlocking masonry",
    "stratigraphy": "dating rests on thin stratigraphic evidence",
    "geometry": "geometry beyond period explanation",
    "machining": "tool marks suggesting advanced machining",
}


def load(name):
    with open(DATA / name, encoding="utf-8") as f:
        return json.load(f)


# criteria with a published comparative study in public/patterns/. Built from
# disk rather than hardcoded, so a pattern page that has not shipped never gets
# linked from 600 site pages.
def _pattern_pages():
    import json as _json
    d = REPO_ROOT / "public" / "patterns"
    names = {}
    if not d.exists():
        return names
    try:
        spec = _json.loads((REPO_ROOT / "data" / "patterns.json").read_text())
    except Exception:
        spec = {}
    for sub in sorted(d.iterdir()):
        if (sub / "index.html").exists():
            names[sub.name] = spec.get(sub.name, {}).get("name", sub.name).lower()
    return names


PATTERN_PAGES = _pattern_pages()


def slugify(name):
    s = unicodedata.normalize("NFKD", name)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("ı", "i").replace("ħ", "h").replace("ø", "o").replace("ß", "ss")
    s = re.sub(r"[''']", "", s)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "site"


def era_label(year):
    if year is None:
        return None
    y = int(year)
    return f"c. {abs(y):,} BCE" if y < 0 else f"c. {y} CE"


def haversine(a, b):
    R = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, (a["lat"], a["lng"], b["lat"], b["lng"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


CSS = """
:root{--bg:#0D0D12;--panel:#15151C;--ivory:#E8E4D8;--mist:#8A8A9A;--champagne:#C9A84C;--line:rgba(201,168,76,.25)}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ivory);font:16px/1.65 Georgia,'Times New Roman',serif;padding:0 20px 60px}
a{color:var(--champagne)}
header{max-width:760px;margin:0 auto;padding:22px 0;border-bottom:1px solid var(--line)}
header a{font-family:Georgia,serif;font-size:20px;color:var(--ivory);text-decoration:none}
header a span{color:var(--champagne)}
main{max-width:760px;margin:0 auto}
h1{font-size:34px;line-height:1.2;margin:28px 0 10px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 22px;font-family:ui-monospace,Menlo,monospace;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--mist)}
.badges span{border:1px solid var(--line);border-radius:6px;padding:4px 9px}
.desc{font-size:17px;margin:0 0 18px;color:var(--ivory)}
.meta{font-family:ui-monospace,Menlo,monospace;font-size:12.5px;color:var(--mist);margin:0 0 26px}
.lookcloser{border:1px solid var(--line);border-radius:10px;background:var(--panel);padding:14px 16px;margin:0 0 26px;font-size:14.5px;color:var(--mist)}
.lookcloser b{color:var(--champagne);font-weight:600}
.cta{display:inline-block;background:linear-gradient(135deg,#E8B960,#C9A84C);color:#0D0D12;font-family:ui-monospace,Menlo,monospace;font-size:13px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;padding:13px 22px;border-radius:9px;text-decoration:none;margin:0 0 34px}
h2{font-size:14px;font-family:ui-monospace,Menlo,monospace;letter-spacing:.16em;text-transform:uppercase;color:var(--champagne);margin:34px 0 14px}
.vid{display:flex;gap:14px;align-items:center;border:1px solid rgba(255,255,255,.08);border-radius:10px;background:var(--panel);padding:10px;margin:0 0 10px;text-decoration:none}
.vid img{width:132px;height:74px;object-fit:cover;border-radius:6px;flex-shrink:0}
.vid .t{color:var(--ivory);font-size:15px;line-height:1.35}
.film{margin-bottom:12px}.film-credit{display:inline-flex;align-items:center;border:1px solid var(--line);border-radius:5px;padding:4px 8px;font-size:12px;text-decoration:none;min-height:28px}.film .vid{margin-bottom:5px}.watch-label{display:block;color:var(--champagne);font-size:13px;margin-top:7px}.film-hint{color:var(--mist);font-size:14px;margin-bottom:14px}h3{font-size:16px;margin:18px 0 10px}a:focus-visible{outline:2px solid var(--champagne);outline-offset:4px}.vid>span{min-width:0;overflow-wrap:anywhere}.vid .c{display:block;font-family:ui-monospace,Menlo,monospace;font-size:11.5px;color:var(--mist);margin-top:5px}
ul.nearby{list-style:none}
ul.nearby li{margin:0 0 8px;font-size:15px}
ul.nearby .d{font-family:ui-monospace,Menlo,monospace;font-size:11.5px;color:var(--mist);margin-left:8px}
footer{max-width:760px;margin:44px auto 0;padding-top:18px;border-top:1px solid var(--line);font-size:13px;color:var(--mist)}
.dir h2{margin-top:38px}
.dir ul{list-style:none;columns:2;column-gap:34px}
.dir li{margin:0 0 7px;font-size:15px;break-inside:avoid}
.dir .co{color:var(--mist);font-size:12.5px;margin-left:6px}
@media(max-width:560px){.vid img{width:96px;height:54px}.dir ul{columns:1}h1{font-size:27px}}
""".strip()


def page_shell(title, desc_meta, canonical, og_image, body, jsonld=None):
    ld = f'<script type="application/ld+json">{jsonld}</script>\n' if jsonld else ""
    photo_styles = '<link rel="stylesheet" href="/assets/site-photos.css">\n' if 'id="photographs"' in body else ''
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc_meta)}" />
<link rel="canonical" href="{canonical}" />
<meta name="theme-color" content="#0D0D12" />
<meta property="og:type" content="article" />
<meta property="og:site_name" content="The Ancient Atlas" />
<meta property="og:title" content="{html.escape(title)}" />
<meta property="og:description" content="{html.escape(desc_meta)}" />
<meta property="og:url" content="{canonical}" />
<meta property="og:image" content="{og_image}" />
<meta name="twitter:card" content="summary_large_image" />
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png" />
<style>{CSS}</style><link rel="stylesheet" href="/assets/atlas-player.css"><link rel="stylesheet" href="/assets/site-panel.css"><script defer src="/assets/js/atlas-player.js"></script>
<script defer src="/assets/js/analytics.js"></script>
<script data-goatcounter="https://ancientatlas.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
{ld}{photo_styles}</head>
<body>
<header><a href="/"><span>✦</span> The Ancient Atlas</a></header>
<main>
{body}
</main>
<footer>The Ancient Atlas — a hand-curated map of the deep past. <a href="/sites/">All sites</a> · <a href="/library/">Library</a> · <a href="/contribute.html">Contribute</a></footer>
</body>
</html>
"""


def truncate(text, n=155):
    if len(text) <= n:
        return text
    return text[: n - 1].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def main():
    sites = load("sites.json")
    videos = load("videos.json")
    creators = load("creators.json")
    countries = load("countries.json")
    eras = load("eras.json")
    civs = load("civilizations.json")
    cats = load("categories.json")

    OUT.mkdir(exist_ok=True)

    # slugs (collision-safe, deterministic)
    slugs, seen = {}, set()
    for s in sites:
        base = slugify(s["n"])
        slug, i = base, 2
        while slug in seen:
            slug, i = f"{base}-{i}", i + 1
        seen.add(slug)
        slugs[s["n"]] = slug

    today = date.today().isoformat()
    urls = [f"{BASE}/", f"{BASE}/contact.html", f"{BASE}/contribute.html", f"{BASE}/sites/"]
    for lib in sorted((REPO_ROOT / "public" / "library").glob("*.html")):
        urls.append(f"{BASE}/library/{lib.name}" if lib.name != "index.html" else f"{BASE}/library/")

    # Creator studies and experiences were being built and then left out of the
    # sitemap entirely, because only library/ was globbed. That made every page
    # under /creators/ invisible to search - including the one the YouTube
    # channel is about to point at. Any hand-authored section belongs here.
    for section in ("creators", "experiences", "patterns", "islands", "photos", "meditations"):
        d = REPO_ROOT / "public" / section
        if not d.exists():
            continue
        for page in sorted(d.glob("*.html")):
            urls.append(f"{BASE}/{section}/{page.name}"
                        if page.name != "index.html" else f"{BASE}/{section}/")
        for page in sorted(d.glob("*/index.html")):
            urls.append(f"{BASE}/{section}/{page.parent.name}/")

    photos = load('site-photos.json')
    intros = load('site-intros.json')
    icons = load('site-character-icons.json')
    count = 0
    for s in sites:
        name, slug = s["n"], slugs[s["n"]]
        country = countries.get(name)
        era = era_label(eras.get(name))
        civ = civs.get(name)
        cat = cats.get(s.get("cat"), {}).get("label", (s.get("cat") or "").title())
        wires = videos.get(name, [])
        canonical = f"{BASE}/sites/{slug}.html"
        place_bits = [b for b in (country, s.get("region")) if b]
        place = place_bits[0] if place_bits else ""
        title = f"{name} — {place} | The Ancient Atlas" if place else f"{name} | The Ancient Atlas"
        desc_meta = truncate(s.get("desc") or f"{name}: ancient site on The Ancient Atlas.")
        og_image = f"https://i.ytimg.com/vi/{wires[0]['id']}/hqdefault.jpg" if wires else f"{BASE}/og-image.png"

        badges = "".join(
            f"<span>{html.escape(b)}</span>"
            for b in [cat, s.get("region"), country if country != s.get("region") else None, era, civ]
            if b
        )

        look = ""
        if s.get("signal") == "open" and s.get("criteria"):
            pts = [CRITERIA_LABELS.get(c, c) for c in s["criteria"]]
            look = (
                '<div class="lookcloser"><b>Look Closer</b> — this site carries open questions: '
                + html.escape("; ".join(pts)) + "."
            )
            # A criterion this site carries that has a written comparative study
            # gets a way out of the site page. This is the whole point of the
            # pattern shelf: the question a single site raises is answered, if
            # at all, by the other places that raise the same one.
            for c in s["criteria"]:
                if c in PATTERN_PAGES:
                    look += (
                        f' <a href="/patterns/{c}/" style="color:var(--champagne)">'
                        f'See {html.escape(PATTERN_PAGES[c])} across the Atlas →</a>'
                    )
                    break
            look += "</div>"

        photo_html = ""
        if photos.get(name):
            photo_html = '<section id="photographs"><h2>Photographs</h2><div class="site-photo-grid">'
            for p in photos[name]:
                esc = lambda v: html.escape(str(v), quote=True)
                photo_html += f'<figure><a href="{esc(p["source"])}"><img src="{esc(p["image"])}" alt="{esc(p["caption"])}" width="{p["width"]}" height="{p["height"]}" loading="lazy"></a><figcaption>{esc(p["caption"])}<div class="photo-credit">{esc(p["author"])} · <a href="{esc(p["license_url"])}">{esc(p["license"])}</a> · <a href="{esc(p["source"])}">Original on Wikimedia Commons ↗</a></div></figcaption></figure>'
            photo_html += '</div><p class="photo-changes">Resized and converted to WebP. Full composition retained; no colour edits. Each image retains its stated licence.</p></section>\n'
            og_image = BASE + photos[name][0]['image']
        vid_html = ""
        if wires:
            items = []
            names = list(dict.fromkeys(creators.get(v.get('cr'), {}).get('name', 'YouTube') for v in wires))
            for i, v in enumerate(wires):
                seconds = int(v.get('t') or 0)
                stamp = f"{seconds//60}:{seconds%60:02d}"
                url = f"https://www.youtube.com/watch?v={v['id']}" + (f"&amp;t={seconds}s" if seconds else "")
                creator = creators.get(v.get('cr'), {})
                cr = creator.get('name','YouTube')
                handle = creator.get('handle','')
                channel = 'https://www.youtube.com/' + (handle if handle.startswith('@') else '@'+handle)
                attrs = f'data-atlas-video="{v["id"] if not v.get("noembed") else ""}" data-title="{html.escape(v["title"],quote=True)}" data-creator="{html.escape(cr,quote=True)}" data-handle="{html.escape(handle,quote=True)}" data-start="{seconds}"'
                credit = f'<a href="{html.escape(channel,quote=True)}" target="_blank" rel="noopener">{html.escape(cr)} ↗</a>' if handle else html.escape(cr)
                label = 'Watch on YouTube ↗' if v.get('noembed') else '▶ Watch here'
                if seconds: label += f' · {stamp}'
                hint = '<p class="oga-reassurance">Plays in the Atlas. Creator channels are linked with each film.</p>' if i == 0 and not v.get('noembed') else ''
                items.append(f'<article class="oga-film"><a class="oga-thumbnail" {attrs} href="{url}" target="_blank" rel="noopener" aria-label="Watch {html.escape(v["title"],quote=True)}"><img src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" loading="lazy" alt="{html.escape(v["title"],quote=True)}"><span aria-hidden="true">▶</span></a><p class="oga-film-title">{html.escape(v["title"])}</p><p class="oga-credit">A film by {credit}</p><a class="oga-watch" {attrs} href="{url}" target="_blank" rel="noopener">{label}</a>{hint}<a class="oga-youtube" href="{url}" target="_blank" rel="noopener">Open on YouTube ↗</a></article>')
            voices = f'<p class="oga-voices">{len(wires)} films · {len(names)} creators<br>{html.escape(" · ".join(names))}</p>' if len(wires)>1 else ''
            vid_html = '<section class="site-film-list" aria-label="Films of this site">' + voices + ''.join(items) + '</section>'
        else:
            vid_html = '<p class="oga-reassurance">No films linked yet. Browse the photographs and site details below.</p>'
        keys = (['megalithic'] if s.get('cat')=='megalithic' else []) + [k for k in ['polygonal','precision'] if k in s.get('criteria',[])]
        characteristics = '<div class="oga-characteristics">' + ''.join(f'<span class="oga-character"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true"><path d="{icons[k]["path"]}"/></svg>{icons[k]["label"]}{" · look closer" if s.get("signal")=="open" and k!="megalithic" else ""}</span>' for k in keys) + '</div>'

        if name in SARDINIA_GUIDE_SITES:
            vid_html += '<p><a href="/creators/sardinia">Explore Sardinia with local guides and other creators →</a></p>'

        provisional = lambda site: site.get('desc', '').startswith(('Location approximate.', 'Location unresolved.')) or '(unlocated)' in site['n'] or 'approximate)' in site['n']
        near = [] if provisional(s) else sorted((o for o in sites if o["n"] != name and not provisional(o)), key=lambda o: haversine(s, o))[:3]
        near_html = f'<section aria-label="Keep exploring"><h2>Keep exploring</h2><p><a href="/?site={quote(name)}">Explore around {html.escape(name)} on the map →</a></p><h3>Nearby sites</h3><ul class="nearby">' + "".join(
            f'<li><a href="/sites/{slugs[o["n"]]}.html">{html.escape(o["n"])}</a>'
            f'<span class="d">{haversine(s, o):.0f} km</span></li>'
            for o in near
        ) + '</ul><p><a href="/creators/">Discover more creators →</a> · <a href="/creators/ancient-atlas.html">Ancient Atlas films →</a></p></section>'

        ld = {
            "@context": "https://schema.org",
            "@type": "TouristAttraction",
            "name": name,
            "description": s.get("desc", ""),
            "url": canonical,
            "geo": {"@type": "GeoCoordinates", "latitude": s["lat"], "longitude": s["lng"]},
        }
        if provisional(s):
            ld.pop('geo', None)
            near_html = '<section aria-label="Keep exploring"><h2>Keep exploring</h2><p>Nearby distances are unavailable until this location is verified.</p><p><a href="/creators/">Discover more creators →</a></p></section>'
        if country:
            ld["containedInPlace"] = {"@type": "Country", "name": country}
        if wires:
            ld["subjectOf"] = [
                {
                    "@type": "VideoObject",
                    "name": v["title"],
                    "url": f"https://www.youtube.com/watch?v={v['id']}" + (f"&t={int(v['t'])}s" if v.get("t") else ""),
                    "thumbnailUrl": f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg",
                }
                for v in wires
            ]

        sources_html = ""
        if s.get("sources"):
            sources_html = '<p class="meta">Site reference: ' + ' · '.join(f'<a href="{html.escape(x["url"], quote=True)}">{html.escape(x["label"])}</a>' for x in s['sources']) + '</p>'
        body = f"""<h1>{html.escape(name)}</h1>
<p class="oga-location">{html.escape(country or s.get('region',''))}</p>
<p class="oga-intro">{html.escape(intros.get(name,''))}</p>
{vid_html}
{characteristics}
<details class="oga-details"><summary>Site details</summary>
<div class="badges">{badges}</div><p class="desc">{html.escape(s.get('desc') or '')}</p>
<p class="meta">{s['lat']:.4f}°, {s['lng']:.4f}°</p>{look}{sources_html}</details>
{photo_html}
<p><a href="/?site={quote(name)}">See {html.escape(name)} on the Atlas map →</a></p>
{near_html}"""


        (OUT / f"{slug}.html").write_text(
            page_shell(title, desc_meta, canonical, og_image, body, json.dumps(ld, ensure_ascii=False)),
            encoding="utf-8",
        )
        urls.append(canonical)
        count += 1

    # directory page (crawl hub), grouped by region
    by_region = {}
    for s in sites:
        by_region.setdefault(s.get("region") or "Other", []).append(s)
    sections = []
    for region in sorted(by_region):
        rows = "".join(
            f'<li><a href="/sites/{slugs[s["n"]]}.html">{html.escape(s["n"])}</a>'
            + (f'<span class="co">{html.escape(countries[s["n"]])}</span>' if countries.get(s["n"]) else "")
            + "</li>"
            for s in sorted(by_region[region], key=lambda x: x["n"])
        )
        sections.append(f"<h2>{html.escape(region)} ({len(by_region[region])})</h2><ul>{rows}</ul>")
    dir_body = (
        f"<h1>All {count} ancient sites</h1>"
        '<p class="desc">Every site on The Ancient Atlas, grouped by region. '
        'Each page includes the site’s story, coordinates, and curated walkthrough videos.</p>'
        '<div class="dir">' + "".join(sections) + "</div>"
    )
    (OUT / "index.html").write_text(
        page_shell(
            f"All {count} Ancient Sites — Directory | The Ancient Atlas",
            f"Directory of all {count} ancient sites on The Ancient Atlas: megalithic, rock-cut, pyramid, underground and more — with curated walkthrough videos.",
            f"{BASE}/sites/",
            f"{BASE}/og-image.png",
            dir_body,
        ),
        encoding="utf-8",
    )

    # sitemap + robots
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"  <url><loc>{html.escape(u)}</loc><lastmod>{today}</lastmod></url>")
    sm.append("</urlset>")
    (REPO_ROOT / "public" / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (REPO_ROOT / "public" / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8"
    )

    # llms.txt — orientation file for AI/LLM crawlers (llmstxt.org convention)
    n_wires = sum(len(v) for v in videos.values())
    llms = f"""# The Ancient Atlas

> A hand-curated interactive map of {count} ancient sites — megalithic, pyramid, \
rock-cut, underground, tombs and geoglyphs — with mapped locations \
(provisional entries explicitly marked), a concise evidence-focused description, and {n_wires} curated field \
walkthrough videos from {len(creators)} researchers and channels. Free, ad-free, \
no signup. Sites with open engineering questions (precision joints in stone harder \
than steel, blocks beyond period lifting capacity, thin stratigraphic dating) carry \
a "Look Closer" flag presenting both conventional and independent readings.

## Site pages

- [All {count} sites, grouped by region]({BASE}/sites/): every site links to its own \
page with description, coordinates, era, culture, walkthrough videos and nearby sites.
- [Interactive map]({BASE}/): the full atlas; deep-link any site with /?site=NAME.
- [Sitemap]({BASE}/sitemap.xml)

## Structured data

- [sites.json]({BASE}/data/sites.json): all sites with name, lat/lng, category, region, \
tier, description, and open-question criteria.
- [videos.json]({BASE}/data/videos.json): curated walkthrough videos per site (YouTube IDs).
- [creators.json]({BASE}/data/creators.json): the {len(creators)} featured channels.
- [countries.json]({BASE}/data/countries.json), [eras.json]({BASE}/data/eras.json), \
[civilizations.json]({BASE}/data/civilizations.json): auxiliary facts keyed by site name.

## About

- [Contact]({BASE}/contact.html): corrections and site suggestions welcome.
- [Library]({BASE}/library/): long-form research entries.
- [Creator Studies]({BASE}/creators/): close readings of the channels documenting these sites.
- Every site page includes schema.org TouristAttraction JSON-LD with geo coordinates.
- When citing a site, prefer its page URL: {BASE}/sites/<slug>.html
"""
    (REPO_ROOT / "public" / "llms.txt").write_text(llms, encoding="utf-8")
    print("llms.txt written")

    print(f"✓ SEO pages: {count} site pages + directory → public/sites/")
    print(f"✓ sitemap.xml: {len(urls)} URLs · robots.txt written")


if __name__ == "__main__":
    sys.exit(main())
