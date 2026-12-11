"""
Makes web-sized copies of every photo in assets/ and points the pages at them.

For each assets/<name>.png|.jpg|.jpeg (logos and social cards excluded) it writes:
  assets/<name>.webp       full width, max 1400px  - article/recipe pages
  assets/<name>-600.webp   600px wide              - cards and listing grids
  assets/<name>-og.jpg     1200px wide JPEG        - share previews (og:image)

Then it updates the HTML and data/*.json so they use those files, adds
width/height (stops the page jumping while images load) and lazy-loading
for everything except the first photo on each page.

Originals are left in place. Safe to run any number of times: it only
re-encodes images whose original is newer than its copies, and the page
rewrites are idempotent. A GitHub Action runs this automatically whenever
something under assets/ changes, so new photos get handled on push.

Run from the repo root:  python scripts/optimize_images.py
"""
import glob
import json
import os
import re

from PIL import Image, ImageOps

ASSETS = "assets"
FULL_MAX = 1400
CARD_W = 600
OG_W = 1200
SKIP = re.compile(r"^(logo|social-preview|favicon)", re.I)
SRC_EXT = (".png", ".jpg", ".jpeg")

# Pages whose <img> tags are cards/thumbnails rather than full-width photos.
CARD_PAGES = {"index.html", "food.html", "reviews.html", "the-long-run.html",
              "training-plans.html", "news.html", "weekly.html", "races.html"}


def is_photo(filename):
    stem, ext = os.path.splitext(os.path.basename(filename))
    return ext.lower() in SRC_EXT and not SKIP.match(stem) and not stem.endswith("-og")


def save_resized(img, path, width, fmt, **kw):
    if img.width > width:
        h = round(img.height * width / img.width)
        img = img.resize((width, h), Image.LANCZOS)
    if fmt == "JPEG" and img.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        img = bg
    elif img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGB")
    img.save(path, fmt, **kw)
    return img.size


def build_variants():
    sizes = {}
    made = 0
    for src in sorted(glob.glob(f"{ASSETS}/*")):
        if not is_photo(src):
            continue
        stem = os.path.splitext(os.path.basename(src))[0]
        outs = {
            "full": f"{ASSETS}/{stem}.webp",
            "card": f"{ASSETS}/{stem}-600.webp",
            "og": f"{ASSETS}/{stem}-og.jpg",
        }
        src_m = os.path.getmtime(src)
        stale = any(not os.path.exists(p) or os.path.getmtime(p) < src_m for p in outs.values())
        if stale:
            with Image.open(src) as im:
                im = ImageOps.exif_transpose(im)
                save_resized(im, outs["full"], FULL_MAX, "WEBP", quality=80, method=6)
                save_resized(im, outs["card"], CARD_W, "WEBP", quality=78, method=6)
                save_resized(im, outs["og"], OG_W, "JPEG", quality=82, optimize=True, progressive=True)
            made += 1
        for kind, p in outs.items():
            with Image.open(p) as im:
                sizes[p] = im.size
        sizes[stem] = outs
    print(f"Image variants: {made} re-encoded, {len([k for k in sizes if '/' not in k])} photos total.")
    return sizes


IMG_TAG = re.compile(r"<img\b[^>]*>", re.I)
SRC_ATTR = re.compile(r'\bsrc="([^"]*)"', re.I)


def rewrite_html(path, sizes):
    with open(path, encoding="utf-8") as f:
        html = f.read()
    original = html
    page = os.path.relpath(path).replace(os.sep, "/")
    use_card = page in CARD_PAGES
    first_photo_seen = False

    def fix(match):
        nonlocal first_photo_seen
        tag = match.group(0)
        m = SRC_ATTR.search(tag)
        if not m:
            return tag
        src = m.group(1)
        prefix, _, fname = src.rpartition("assets/")
        if not _:
            return tag  # not one of ours
        stem, ext = os.path.splitext(fname)
        base = re.sub(r"-600$", "", stem)
        if base not in sizes:
            return tag  # logo, external, etc.
        variant = sizes[base]["card" if use_card else "full"]
        new_src = prefix + "assets/" + os.path.basename(variant)
        tag = tag.replace(f'src="{src}"', f'src="{new_src}"')
        w, h = sizes[variant]
        if not re.search(r"\bwidth=", tag):
            tag = tag.replace("<img", f'<img width="{w}" height="{h}"', 1)
        if not first_photo_seen:
            first_photo_seen = True
            if not use_card:
                # Likely the main photo: let the browser fetch it early.
                tag = re.sub(r'\s+loading="lazy"', "", tag)
                if "fetchpriority" not in tag:
                    tag = tag.replace("<img", '<img fetchpriority="high"', 1)
                return tag
        if "loading=" not in tag:
            tag = tag.replace("<img", '<img loading="lazy" decoding="async"', 1)
        return tag

    html = IMG_TAG.sub(fix, html)
    if html != original:
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        return True
    return False


def rewrite_json(path, sizes):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    changed = False
    for item in data.get("items", []) if isinstance(data, dict) else []:
        img = item.get("image")
        if not isinstance(img, str) or "assets/" not in img or img.startswith("http"):
            continue
        prefix, _, fname = img.rpartition("assets/")
        base = re.sub(r"-600$", "", os.path.splitext(fname)[0])
        if base in sizes:
            new = prefix + "assets/" + os.path.basename(sizes[base]["card"])
            if new != img:
                item["image"] = new
                changed = True
    if changed:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return changed


def main():
    sizes = build_variants()
    pages = [p for p in glob.glob("**/*.html", recursive=True) if not p.startswith((".git", "node_modules", "templates"))]
    changed = [p for p in pages if rewrite_html(p, sizes)]
    changed += [p for p in ("data/recipes.json", "data/reviews.json", "data/articles.json", "data/roundups.json")
                if os.path.exists(p) and rewrite_json(p, sizes)]
    print(f"Updated {len(changed)} files: {', '.join(changed) if changed else 'none'}")


if __name__ == "__main__":
    main()
