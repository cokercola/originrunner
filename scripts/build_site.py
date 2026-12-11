"""
Rebuilds the parts of the site that list other pages, from the data files:

  data/recipes.json   -> food.html grid
  data/reviews.json   -> reviews.html grid
  data/articles.json  -> the-long-run.html grid
  data/roundups.json  -> weekly.html list
  everything          -> sitemap.xml

Each listing lives between <!--LIST:START--> and <!--LIST:END--> markers in
its page; everything else on the page is left alone. Newest first by "date".
The homepage reads the same JSON files directly in the browser.

Run after adding or editing any post:  python scripts/build_site.py
(The "Build site" GitHub Action also runs it on every push.)
"""
import glob
import html
import json
import os
import re

SITE = "https://originrunner.com/"

LISTINGS = [
    ("data/recipes.json", "food.html"),
    ("data/reviews.json", "reviews.html"),
    ("data/articles.json", "the-long-run.html"),
]


def load(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        items = json.load(f).get("items", [])
    return sorted(items, key=lambda i: i.get("date", ""), reverse=True)


def card(item):
    url = "/" + item["url"].lstrip("/")
    img = "/" + item["image"].lstrip("/") if item.get("image") else ""
    color = item.get("tag_color", "#E8622C")
    # Titles/blurbs in the JSON are already HTML-safe text (e.g. "&amp;").
    alt = html.escape(html.unescape(item.get("alt") or item["title"]), quote=True)
    image = (f'<div class="listing-image"><img loading="lazy" decoding="async" width="600" height="375" '
             f'src="{img}" alt="{alt}"></div>') if img else ""
    return f'''    <a href="{url}" class="listing-card">
      {image}
      <div class="listing-body">
        <span class="card-tag" style="background:{color}22; color:{color};">{item.get("tag", "")}</span>
        <h3>{item["title"]}</h3>
        <p>{item.get("blurb", "")}</p>
      </div>
    </a>'''


def roundup_row(item):
    url = "/" + item["url"].lstrip("/")
    return f'''    <a href="{url}" class="roundup-row">
      <span class="roundup-date">{item.get("display_date", item.get("date", ""))}</span>
      <span class="roundup-title">{item["title"]}</span>
      <span class="roundup-blurb">{item.get("blurb", "")}</span>
    </a>'''


def replace_block(page, inner):
    with open(page, encoding="utf-8") as f:
        t = f.read()
    if "<!--LIST:START-->" not in t:
        print(f"skip {page}: no LIST markers")
        return
    new = re.sub(r"<!--LIST:START-->.*?<!--LIST:END-->",
                 lambda m: "<!--LIST:START-->\n" + inner + "\n<!--LIST:END-->", t, flags=re.S)
    if new != t:
        with open(page, "w", encoding="utf-8") as f:
            f.write(new)
        print("updated", page)


def build_listings():
    for data, page in LISTINGS:
        items = load(data)
        if items:
            replace_block(page, '  <div class="listing-grid">\n' + "\n".join(card(i) for i in items) + "\n  </div>")
    rounds = load("data/roundups.json")
    if os.path.exists("weekly.html"):
        inner = ('  <div class="roundup-list">\n' + "\n".join(roundup_row(i) for i in rounds) + "\n  </div>") if rounds \
            else '  <p>The first weekly roundup is on its way.</p>'
        replace_block("weekly.html", inner)


def build_sitemap():
    dates = {}
    for data in ("data/recipes.json", "data/reviews.json", "data/articles.json", "data/roundups.json"):
        for i in load(data):
            dates[i["url"].lstrip("/")] = i.get("date")
    newest = max([d for d in dates.values() if d] or ["2026-12-10"])
    pages = sorted(glob.glob("*.html") + glob.glob("*/*.html"))
    urls = []
    for path in pages:
        with open(path, encoding="utf-8") as f:
            t = f.read()
        if 'http-equiv="refresh"' in t or 'name="robots" content="noindex"' in t \
                or path.startswith(("google", "youtube-pipeline", "templates/")):
            continue
        loc = SITE if path == "index.html" else SITE + path
        if path in ("index.html", "food.html", "reviews.html", "the-long-run.html", "weekly.html",
                    "races.html", "news.html"):
            lastmod = newest  # listing pages change whenever something new is posted
        else:
            lastmod = dates.get(path, "2026-12-10")
        pri = "1.0" if path == "index.html" else ("0.8" if "/" in path else "0.6")
        if path in ("privacy.html", "terms.html", "contact.html", "about.html"):
            pri = "0.3"
        urls.append(f"  <url>\n    <loc>{loc}</loc>\n    <lastmod>{lastmod}</lastmod>\n    <priority>{pri}</priority>\n  </url>")
    with open("sitemap.xml", "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")
    print(f"sitemap.xml: {len(urls)} pages")


if __name__ == "__main__":
    build_listings()
    build_sitemap()
