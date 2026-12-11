"""
Draws a branded cover image for a post that has no photo:
  python scripts/make_cover.py --kind recipe --title "Sweet potato black bean chili" \
      --sub "35g protein · 45 min · freezes well" --out assets/sweet-potato-chili-cover.png

kind: recipe | long-run | roundup | races   (sets the label and accent color)
Then run scripts/optimize_images.py (or just push) to get the WebP versions.
"""
import argparse
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_BOLD = os.path.join(HERE, "fonts", "Inter-ExtraBold.otf")
FONT_SEMI = os.path.join(HERE, "fonts", "Inter-SemiBold.otf")
LOGO = os.path.join(HERE, "..", "assets", "logo-icon.png")

NAVY = (11, 31, 58)
NAVY_2 = (19, 41, 79)
ORANGE = (232, 98, 44)
BLUE = (90, 155, 255)
WHITE = (255, 255, 255)
KINDS = {
    "recipe": ("FROM THE KITCHEN", ORANGE),
    "long-run": ("THE LONG RUN", ORANGE),
    "roundup": ("WEEKLY ROUNDUP", BLUE),
    "races": ("SOUTH CAROLINA RACES", BLUE),
}
W, H = 1600, 1000


def wrap(draw, text, font, max_w):
    words, lines, line = text.split(), [], ""
    for w in words:
        test = (line + " " + w).strip()
        if draw.textlength(test, font=font) <= max_w:
            line = test
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True, choices=KINDS)
    ap.add_argument("--title", required=True)
    ap.add_argument("--sub", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    label, accent = KINDS[a.kind]

    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    # soft diagonal band + zigzag "route" line, seeded by title so each cover differs a bit
    rnd = random.Random(a.title)
    d.polygon([(W * 0.55, 0), (W, 0), (W, H), (W * 0.35, H)], fill=NAVY_2)
    pts, x = [], -20
    base = H * 0.80
    while x < W + 60:
        pts.append((x, base + rnd.uniform(-45, 45)))
        x += rnd.randint(70, 130)
    d.line(pts, fill=accent, width=10, joint="curve")

    margin = 110
    d.text((margin, 120), label, font=ImageFont.truetype(FONT_SEMI, 34), fill=accent)
    size = 104
    while True:
        f = ImageFont.truetype(FONT_BOLD, size)
        lines = wrap(d, a.title, f, W - 2 * margin)
        if len(lines) <= 4 or size <= 60:
            break
        size -= 6
    y = 190
    for ln in lines:
        d.text((margin, y), ln, font=f, fill=WHITE)
        y += int(size * 1.15)
    if a.sub:
        fs = ImageFont.truetype(FONT_SEMI, 40)
        for ln in wrap(d, a.sub, fs, W - 2 * margin)[:2]:
            d.text((margin, y + 24), ln, font=fs, fill=(201, 210, 224))
            y += 52
    # brand
    if os.path.exists(LOGO):
        logo = Image.open(LOGO).convert("RGBA").resize((64, 64))
        img.paste(logo, (W - margin - 330, H - 120), logo)
    fb = ImageFont.truetype(FONT_BOLD, 38)
    d.text((W - margin - 250, H - 110), "ORIGIN", font=fb, fill=WHITE)
    d.text((W - margin - 250 + d.textlength("ORIGIN", font=fb), H - 110), "RUNNER", font=fb, fill=BLUE)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    img.save(a.out, optimize=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
