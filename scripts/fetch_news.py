"""
Fetches the latest headlines from a handful of real running-news RSS feeds
and writes the newest ones to data/news.json. /news.html lists them all; the
homepage picks three, from three different sources where it can. Run automatically once a day by .github/workflows/update-news.yml
"""

import html
import json
import re
import sys
from calendar import timegm
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse, quote

import feedparser
import requests

# Only sites that let automated readers fetch their feed. All tested from GitHub
# Actions on Dec 20, 2026.
FEEDS = [
    {"url": "https://runblogrun.com/feed", "source": "RunBlogRun", "color": "#85B7EB", "reposts": True},
    {"url": "https://www.letsrun.com/feed/", "source": "LetsRun", "color": "#F2C14E"},
    {"url": "https://www.irunfar.com/feed", "source": "iRunFar", "color": "#97C459"},
    {"url": "https://run.outsideonline.com/feed/", "source": "Outside Run", "color": "#B79CED"},
    {"url": "https://trailrunnermag.com/feed/", "source": "Trail Runner", "color": "#F0997B"},
    {"url": "https://athleticsweekly.com/feed/", "source": "Athletics Weekly", "color": "#6CC5B9"},
    {"url": "https://trackandfieldnews.com/feed/", "source": "Track & Field News", "color": "#E58FB1"},
    {"url": "https://www.rrca.org/feed/", "source": "RRCA", "color": "#A9B4C6"},
]

# Product roundups and paid posts aren't news.
SKIP_LINK_PARTS = ("/gear/", "/shoe-reviews/", "/aw-promotion/", "/sponsored/")

MAX_ITEMS = 16
MAX_PER_SOURCE = 2
MAX_AGE_DAYS = 30
EXCERPT_LEN = 160
REQUEST_HEADERS = {
    "User-Agent": "OriginRunnerNews/1.0 (+https://originrunner.com/about.html)",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def clean_text(value):
    """Plain text: no tags, no &#8217; style codes, no doubled spaces."""
    text = html.unescape(re.sub(r"<[^<]+?>", " ", value or ""))
    text = html.unescape(re.sub(r"</?[a-zA-Z][^<>]*>", " ", text))
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"\s+([,.;:!?])", r"\1", text)


def clean_excerpt(summary):
    text = clean_text(summary)
    text = re.sub(r"\s*The post .{0,300} (?:appeared )?first (?:appeared )?on .*$", "", text)
    text = re.sub(r"\s*(?:\[(?:…|\.{3})\]|(?:…|\.{3})?\s*Read [Mm]ore\W*)$", "...", text)
    if len(text) > EXCERPT_LEN:
        text = text[:EXCERPT_LEN].rsplit(" ", 1)[0].rstrip(" ,.;:") + "..."
    return text


def is_repost(title, summary, this_year):
    """
    For feeds marked "reposts": True, which re-date old stories as new. Skips a
    story that says it was posted before, or whose title or opening lines
    mention a year at least two years back.
    """
    text = title + " " + clean_text(summary)[:300]
    if re.search(r"\b(re-?posted|re-?published|originally (posted|published|ran|appeared))\b", text, re.I):
        return True
    return any(int(y) <= this_year - 2 for y in re.findall(r"\b(?:19|20)\d\d\b", text))


def get_image_from_feed(entry):
    """Look for an image already embedded in the RSS entry itself (fast, no extra request)."""
    image = None
    if getattr(entry, "media_content", None):
        image = entry.media_content[0].get("url")
    elif getattr(entry, "media_thumbnail", None):
        image = entry.media_thumbnail[0].get("url")
    else:
        for link in getattr(entry, "links", []):
            if link.get("type", "").startswith("image"):
                image = link.get("href")
                break
        if not image:
            for link in getattr(entry, "links", []):
                if link.get("rel") == "enclosure" and link.get("type", "").startswith("image"):
                    image = link.get("href")
                    break
        if not image:
            blobs = []
            if entry.get("summary"):
                blobs.append(entry.get("summary"))
            if entry.get("content"):
                for c in entry.get("content"):
                    if c.get("value"):
                        blobs.append(c.get("value"))
            for blob in blobs:
                match = re.search(r'<img[^>]+src="([^"]+)"', blob)
                if match:
                    image = match.group(1)
                    break

    if image and entry.get("link"):
        image = urljoin(entry.get("link"), image)

    return image


def get_image_from_page(article_url):
    """Fall back to visiting the article and reading its og:image meta tag."""
    try:
        resp = requests.get(article_url, headers=REQUEST_HEADERS, timeout=10)
        resp.raise_for_status()
        match = re.search(
            r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', resp.text
        )
        if not match:
            match = re.search(
                r'<meta[^>]+content="([^"]+)"[^>]+property="og:image"', resp.text
            )
        if match:
            return urljoin(article_url, match.group(1))
    except requests.RequestException:
        pass
    return None


def proxy_image(url):
    """
    Route the image through images.weserv.nl, a free image proxy.
    This fetches the image server-side and re-serves it with proper headers,
    which avoids browser-side blocking (hotlink protection, ORB, etc.) that
    happens when embedding images directly from another site.
    """
    if not url:
        return url
    parsed = urlparse(url)
    domain_and_path = parsed.netloc + parsed.path
    if parsed.query:
        domain_and_path += "?" + parsed.query
    prefix = "ssl:" if parsed.scheme == "https" else ""
    return "https://images.weserv.nl/?url=" + quote(prefix + domain_and_path, safe=":/")


def main():
    items = []
    dead = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)
    for feed in FEEDS:
        entries, problem = [], ""
        try:
            resp = requests.get(feed["url"], headers=REQUEST_HEADERS, timeout=20)
            resp.raise_for_status()
            entries = feedparser.parse(resp.content).entries
            problem = "" if entries else "no stories in the feed"
        except requests.RequestException as err:
            problem = str(err)
        print(f"{feed['source']}: {len(entries)} entries {problem}")
        if problem:
            dead.append(feed["source"])
            # Shows as a yellow warning on the run's page in GitHub Actions.
            print(f"::warning title=News source not working::{feed['source']}: {problem}")
        for entry in entries:
            link = entry.get("link", "")
            pub = entry.get("published_parsed") or entry.get("updated_parsed")
            title = clean_text(entry.get("title", ""))
            if not (pub and title and link.startswith(("https://", "http://"))):
                continue
            if any(part in link for part in SKIP_LINK_PARTS):
                continue
            pub_dt = datetime.fromtimestamp(timegm(pub), tz=timezone.utc)
            if pub_dt < cutoff:
                continue
            if feed.get("reposts") and is_repost(title, entry.get("summary", ""), pub_dt.year):
                print(f"  skipped repost: {title}")
                continue
            items.append(
                {
                    "title": title,
                    "link": link,
                    "excerpt": clean_excerpt(entry.get("summary", "")),
                    "source": feed["source"],
                    "source_color": feed["color"],
                    "date": pub_dt.strftime("%b %d, %Y").upper(),
                    "timestamp": pub_dt.isoformat(),
                    "image": get_image_from_feed(entry),
                }
            )

    if not items:
        print("::error::Every news source failed; keeping the old headlines.")
        sys.exit(1)

    items.sort(key=lambda x: x["timestamp"], reverse=True)

    # Cap how many any single source can contribute so the list isn't dominated
    # by whichever feed happens to post most frequently
    per_source_count = {}
    diverse_items = []
    for item in items:
        count = per_source_count.get(item["source"], 0)
        if count < MAX_PER_SOURCE:
            diverse_items.append(item)
            per_source_count[item["source"]] = count + 1
        if len(diverse_items) >= MAX_ITEMS:
            break

    items = diverse_items[:MAX_ITEMS]

    # Only hit the network for full pages on the handful of items we're actually keeping
    for item in items:
        if not item["image"]:
            item["image"] = get_image_from_page(item["link"])
        item["image"] = proxy_image(item["image"])

    output = {"updated": datetime.now(timezone.utc).isoformat(), "items": items}

    with open("data/news.json", "w") as f:
        json.dump(output, f, indent=2)

    print(f"Wrote {len(items)} headlines to data/news.json")


if __name__ == "__main__":
    main()
