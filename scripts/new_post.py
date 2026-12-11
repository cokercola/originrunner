"""
Creates a new post from a small JSON spec and wires it into the site.

    python scripts/new_post.py posts/2026-12-16-turkey-chili.json

What it does:
  1. Writes the page (recipe -> food/<slug>.html, article -> the-long-run/<slug>.html,
     roundup -> weekly/<slug>.html) with the site header/footer, analytics,
     share tags and Google structured data.
  2. Draws a branded cover image if the spec has no "image" (scripts/make_cover.py).
  3. Adds the post to data/recipes.json / articles.json / roundups.json.
  4. Runs optimize_images.py and build_site.py (listings + sitemap).

Spec fields (all kinds): kind, slug, title, description (<=160 chars, for Google),
blurb (one line for cards), tag, date (YYYY-MM-DD), cover_sub (optional), image (optional).

recipe:  intro [paragraphs], why_runners [bullets], servings, prep_minutes, cook_minutes,
         ingredients [strings] or [{"heading": "...", "items": [...]}], steps [strings],
         notes [bullets], nutrition {calories, protein_g, carbs_g, fat_g}, meal_prep (paragraph),
         category, keywords
article: dek, sections [{"heading": "...", "paragraphs": [...], "bullets": [...]}], takeaway (optional)
roundup: dek, sections [same as article; each bullet may include an <a> link to its source].
         A "Coming up in South Carolina" section is added automatically from data/sc-races.json.

Text fields are plain text; "&" etc. are escaped for you. Bullets/paragraphs
may contain simple <a href>, <strong>, <em> tags, which are kept.
"""
import datetime as dt
import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from site_common import page  # noqa: E402

SITE = "https://originrunner.com/"
ALLOWED_TAGS = re.compile(r"</?(a|strong|em|b|i)(\s+href=\"[^\"]+\"(\s+(target|rel)=\"[^\"]+\")*)?\s*>", re.I)

KINDS = {
    "recipe": {"dir": "food", "data": "data/recipes.json", "color": "#E8622C", "cover": "recipe", "active": "/food.html"},
    "article": {"dir": "the-long-run", "data": "data/articles.json", "color": "#E8622C", "cover": "long-run",
                "active": "/the-long-run.html"},
    "roundup": {"dir": "weekly", "data": "data/roundups.json", "color": "#5A9BFF", "cover": "roundup",
                "active": "/news.html"},
}

AI_NOTE = {
    "recipe": "<strong>On the to-cook list:</strong> I haven't made this one yet, so treat the times and nutrition "
              "as estimates. Written with AI help. If you make it first, <a href=\"/contact.html\">tell me how it went</a>.",
    "article": "Written with AI assistance for OriginRunner. General information only, not medical or coaching "
               "advice. Spot something off? <a href=\"/contact.html\">Let me know</a>.",
    "roundup": "Compiled with AI assistance from the sources linked above. Always check race details on the "
               "race's own page.",
}


def rich(s):
    """Escape text but keep a few safe inline tags."""
    s = str(s)
    keep = {}

    def stash(m):
        key = f"\x00{len(keep)}\x00"
        keep[key] = m.group(0)
        return key
    s = ALLOWED_TAGS.sub(stash, s)
    s = html.escape(html.unescape(s), quote=False)
    for k, v in keep.items():
        s = s.replace(k, v)
    return s


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", str(s)))


def attr(s):
    return html.escape(plain(s), quote=True)


def ul(items):
    return "<ul>\n" + "\n".join(f"    <li>{rich(i)}</li>" for i in items) + "\n  </ul>"


def sections_html(sections):
    out = []
    for s in sections:
        out.append(f"  <h2>{rich(s['heading'])}</h2>")
        for p in s.get("paragraphs", []):
            out.append(f"  <p>{rich(p)}</p>")
        if s.get("bullets"):
            out.append("  " + ul(s["bullets"]))
    return "\n".join(out)


def iso_minutes(m):
    return f"PT{int(m)}M" if m else None


def nice_date(d):
    return dt.date.fromisoformat(d).strftime("%B %-d, %Y")


def sc_races_section(post_date):
    """Next ~10 days of in-person SC races from data/sc-races.json."""
    try:
        with open("data/sc-races.json", encoding="utf-8") as f:
            races = json.load(f).get("races", [])
    except FileNotFoundError:
        return ""
    start = dt.date.fromisoformat(post_date)
    end = start + dt.timedelta(days=13)
    soon = [r for r in races if not r.get("virtual") and start.isoformat() <= r["date"] <= end.isoformat()]
    if not soon:
        return ""
    rows = []
    for r in soon[:15]:
        d = dt.date.fromisoformat(r["date"]).strftime("%a %b %-d")
        if r.get("end_date"):
            end = dt.date.fromisoformat(r["end_date"])
            d += "-" + end.strftime("%a %-d" if end.month == dt.date.fromisoformat(r["date"]).month else "%a %b %-d")
        kinds = ", ".join(t for t in r.get("types", []) if t != "Other")
        rows.append(f'    <li><strong>{d}</strong> &middot; <a href="{attr(r["url"])}" target="_blank" rel="noopener">'
                    f'{html.escape(r["name"])}</a> &middot; {html.escape(r.get("city") or "SC")}'
                    + (f" &middot; {html.escape(kinds)}" if kinds else "") + "</li>")
    more = f'<p>More dates on the <a href="/races.html">South Carolina race calendar</a>.</p>'
    return ("  <h2>Coming up in South Carolina</h2>\n  <ul class=\"sc-race-list\">\n" + "\n".join(rows)
            + "\n  </ul>\n  " + more)


def build(spec):
    kind = spec["kind"]
    k = KINDS[kind]
    slug = re.sub(r"[^a-z0-9-]", "", spec["slug"].lower())
    path = f'{k["dir"]}/{slug}.html'
    date = spec["date"]
    dt.date.fromisoformat(date)  # validate
    title = spec["title"]

    # cover image
    image_stem = None
    if spec.get("image"):
        image_stem = os.path.splitext(os.path.basename(spec["image"]))[0]
    else:
        image_stem = f"{slug}-cover"
        subprocess.run([sys.executable, os.path.join(HERE, "make_cover.py"), "--kind", k["cover"],
                        "--title", plain(title), "--sub", plain(spec.get("cover_sub", "")),
                        "--out", f"assets/{image_stem}.png"], check=True)
    subprocess.run([sys.executable, os.path.join(HERE, "optimize_images.py")], check=True)

    og_image = SITE + f"assets/{image_stem}-og.jpg"
    hero_img = (f'<img fetchpriority="high" src="/assets/{image_stem}.webp" alt="{attr(spec.get("image_alt", title))}" '
                f'style="width:100%; border-radius:14px; margin:20px 0;">')
    author = {"@type": "Organization", "name": "OriginRunner"}
    publisher = {"@type": "Organization", "name": "OriginRunner",
                 "logo": {"@type": "ImageObject", "url": SITE + "assets/logo-icon-color.png"}}

    if kind == "recipe":
        ing = spec["ingredients"]
        if ing and isinstance(ing[0], dict):
            ing_html = "\n".join((f"  <h3>{rich(g['heading'])}</h3>\n" if g.get("heading") else "") + "  " + ul(g["items"])
                                 for g in ing)
            flat = [i for g in ing for i in g["items"]]
        else:
            ing_html, flat = "  " + ul(ing), ing
        n = spec.get("nutrition", {})
        total = (spec.get("prep_minutes") or 0) + (spec.get("cook_minutes") or 0)
        facts = [f'{spec["servings"]} servings', f"{total} min total" if total else None,
                 f'~{n["protein_g"]}g protein' if n.get("protein_g") else None,
                 f'~{n["calories"]} cal' if n.get("calories") else None]
        facts_html = ('<div class="recipe-facts"><span class="to-cook">On the to-cook list</span>'
                      + "".join(f"<span>{f}</span>" for f in facts if f) + "</div>")
        body = f'''<main class="section plain" style="max-width:720px; margin:0 auto;">
  <p class="eyebrow">From the kitchen</p>
  <h1>{rich(title)}</h1>
  <p>{rich(spec["blurb"])}</p>
  {facts_html}
  {hero_img}
{"".join(f"  <p>{rich(p)}</p>" + chr(10) for p in spec.get("intro", []))}
  <h2>Why it works for runners</h2>
  {ul(spec.get("why_runners", []))}

  <h2>Ingredients <span style="font-weight:400; color:#888;">({spec["servings"]} servings)</span></h2>
{ing_html}

  <h2>Instructions</h2>
  <ol>
{chr(10).join(f"    <li>{rich(s)}</li>" for s in spec["steps"])}
  </ol>
{("  <h2>Notes &amp; swaps</h2>" + chr(10) + "  " + ul(spec["notes"])) if spec.get("notes") else ""}
{("  <h2>Approximate nutrition <span style=\"font-weight:400; color:#888;\">(per serving)</span></h2>" + chr(10) + "  " + ul([f"Calories: ~{n['calories']}", f"Protein: {n['protein_g']}g", f"Carbohydrates: {n['carbs_g']}g", f"Fat: {n['fat_g']}g"])) if n else ""}
{("  <h2>Meal-prep tip</h2>" + chr(10) + f"  <p>{rich(spec['meal_prep'])}</p>") if spec.get("meal_prep") else ""}
  <p class="ai-note">{AI_NOTE["recipe"]}</p>
</main>'''
        ld = {
            "@context": "https://schema.org", "@type": "Recipe", "name": plain(title),
            "description": plain(spec["description"]), "image": [og_image, SITE + f"assets/{image_stem}.webp"],
            "author": author, "publisher": publisher, "datePublished": date,
            "prepTime": iso_minutes(spec.get("prep_minutes")), "cookTime": iso_minutes(spec.get("cook_minutes")),
            "totalTime": iso_minutes(total), "recipeYield": f'{spec["servings"]} servings',
            "recipeCategory": spec.get("category", spec.get("tag")), "keywords": spec.get("keywords"),
            "recipeIngredient": [plain(i) for i in flat],
            "recipeInstructions": [{"@type": "HowToStep", "text": plain(s)} for s in spec["steps"]],
        }
        if n:
            ld["nutrition"] = {"@type": "NutritionInformation", "servingSize": "1 serving",
                               "calories": f'{n["calories"]} calories', "proteinContent": f'{n["protein_g"]}g',
                               "carbohydrateContent": f'{n["carbs_g"]}g', "fatContent": f'{n["fat_g"]}g'}
        og_type = "article"
    else:
        eyebrow = "Life outside the splits" if kind == "article" else "The Weekly Mile"
        crumb = ('<a href="/the-long-run.html">The Long Run</a>' if kind == "article"
                 else '<a href="/weekly.html">Weekly roundup</a>')
        extra = sc_races_section(date) if kind == "roundup" else ""
        takeaway = (f'  <div class="pull-quote">{rich(spec["takeaway"])}</div>' if spec.get("takeaway") else "")
        body = f'''<div class="breadcrumb"><a href="/">Home</a> / {crumb} / {rich(title)}</div>
<main class="section plain" style="max-width:720px; margin:0 auto;">
  <p class="eyebrow">{eyebrow}</p>
  <h1>{rich(title)}</h1>
  <p class="article-dek">{rich(spec.get("dek", spec["blurb"]))}</p>
  <p class="article-byline">OriginRunner &middot; {nice_date(date)}</p>
  {hero_img}
{sections_html(spec["sections"])}
{extra}
{takeaway}
  <p class="ai-note">{AI_NOTE[kind]}</p>
</main>'''
        ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": plain(title),
              "description": plain(spec["description"]), "image": [og_image], "author": author,
              "publisher": publisher, "datePublished": date, "mainEntityOfPage": SITE + path}
        og_type = "article"

    ld = {key: v for key, v in ld.items() if v}
    head = '\n<script type="application/ld+json">\n' + json.dumps(ld, indent=2, ensure_ascii=False) + "\n</script>"
    html_page = page(path, f"{plain(title)} | OriginRunner", attr(spec["description"]), body,
                     active=k["active"], og_image=og_image, og_type=og_type, extra_head=head)
    os.makedirs(k["dir"], exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html_page)
    print("wrote", path)

    # data entry
    with open(k["data"], encoding="utf-8") as f:
        data = json.load(f)
    entry = {"title": html.escape(plain(title), quote=False), "blurb": html.escape(plain(spec["blurb"]), quote=False),
             "url": path, "image": f"assets/{image_stem}-600.webp", "alt": plain(spec.get("image_alt", title)),
             "tag": spec.get("tag", kind), "tag_color": k["color"], "date": date}
    if kind == "roundup":
        entry["display_date"] = dt.date.fromisoformat(date).strftime("%b %-d, %Y")
    entry["ai_assisted"] = True
    data["items"] = [i for i in data.get("items", []) if i.get("url") != path] + [entry]
    with open(k["data"], "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    # second pass now the page exists: adds width/height to its images
    subprocess.run([sys.executable, os.path.join(HERE, "optimize_images.py")], check=True)
    subprocess.run([sys.executable, os.path.join(HERE, "build_site.py")], check=True)
    return path


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        build(json.load(f))
