"""
Builds data/sc-races.json: upcoming public running races anywhere in South
Carolina, from RunSignup's public race API (no key needed for public races).

Coverage note: only races registered through RunSignup appear here. Most
SC road races use it, but some events register elsewhere (RaceEntry,
UltraSignup, Active) and won't show up.

Run weekly by .github/workflows/update-sc-races.yml.
"""
import datetime as dt
import html
import json
import re
import time

import requests

API = "https://runsignup.com/Rest/races"
STATE = "SC"
DAYS_AHEAD = 180
PER_PAGE = 250
OUT = "data/sc-races.json"
PAGE = "races.html"
HEADERS = {"User-Agent": "OriginRunner race calendar (originrunner.com)"}

# Rough SC regions by city, so the page can filter "Pee Dee", "Lowcountry",
# etc. Anything not listed falls under "Other SC".
REGIONS = {
    "Pee Dee": ["florence", "darlington", "hartsville", "marion", "dillon", "mullins", "lake city",
                "bennettsville", "cheraw", "kingstree", "timmonsville", "lamar", "society hill"],
    "Grand Strand": ["myrtle beach", "north myrtle beach", "surfside beach", "conway", "murrells inlet",
                     "pawleys island", "little river", "georgetown", "garden city", "loris", "longs", "aynor"],
    "Lowcountry": ["charleston", "mount pleasant", "mt pleasant", "mt. pleasant", "summerville", "north charleston",
                   "goose creek", "james island", "johns island", "folly beach", "isle of palms",
                   "daniel island", "moncks corner", "ladson", "beaufort", "hilton head", "hilton head island",
                   "bluffton", "kiawah island", "seabrook island", "walterboro", "port royal", "sullivan's island",
                   "hanahan", "ridgeland"],
    "Midlands": ["columbia", "lexington", "irmo", "chapin", "west columbia", "cayce", "blythewood",
                 "camden", "sumter", "orangeburg", "aiken", "north augusta", "newberry", "elgin",
                 "lugoff", "fort jackson", "batesburg-leesville", "manning", "santee"],
    "Upstate": ["greenville", "spartanburg", "greer", "simpsonville", "mauldin", "fountain inn",
                "easley", "clemson", "anderson", "seneca", "travelers rest", "boiling springs",
                "gaffney", "rock hill", "fort mill", "tega cay", "york", "clover", "lancaster",
                "duncan", "pickens", "piedmont", "landrum", "greenwood", "chester", "union"],
}


def region_for(city):
    c = (city or "").strip().lower()
    for region, cities in REGIONS.items():
        if c in cities:
            return region
    return "Other SC"


def parse_date(s):
    """RunSignup dates look like 12/19/2026 (and event times 12/19/2026 09:30)."""
    if not s:
        return None
    for fmt in ("%m/%d/%Y %H:%M", "%m/%d/%Y"):
        try:
            return dt.datetime.strptime(s.strip(), fmt)
        except ValueError:
            pass
    return None


UNIT_KM = {"k": 1.0, "km": 1.0, "m": 0.001, "mi": 1.609344, "mile": 1.609344, "miles": 1.609344,
           "yd": 0.0009144, "yard": 0.0009144, "yards": 0.0009144}


def distance_km(distance):
    """'13.1 Miles' -> 21.08, '5K' -> 5.0, '400m' -> 0.4. None if unparseable."""
    m = re.match(r"^\s*([\d.]+)\s*([a-z]+)\s*$", (distance or "").lower())
    if not m or m.group(2) not in UNIT_KM:
        return None
    try:
        return float(m.group(1)) * UNIT_KM[m.group(2)]
    except ValueError:
        return None


def distance_bucket(distance):
    d = (distance or "").lower()
    if "half" in d:
        return "Half marathon"
    if "marathon" in d:
        return "Marathon"
    km = distance_km(distance)
    if km is None:
        return "Other"
    if km <= 2.5:
        return "1 mile / fun run"
    if 4.8 <= km <= 5.2:
        return "5K"
    if 9.8 <= km <= 10.2:
        return "10K"
    if 20.9 <= km <= 21.3:
        return "Half marathon"
    if 42.0 <= km <= 42.4:
        return "Marathon"
    if km > 42.4:
        return "Ultra"
    return "Other"


def clean_text(s, limit=220):
    t = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    t = re.sub(r"\s+", " ", t).strip()
    return (t[:limit].rsplit(" ", 1)[0] + "…") if len(t) > limit else t


def fetch_all():
    today = dt.date.today()
    params = {
        "format": "json",
        "state": STATE,
        "start_date": today.isoformat(),
        "end_date": (today + dt.timedelta(days=DAYS_AHEAD)).isoformat(),
        "events": "T",
        "results_per_page": PER_PAGE,
    }
    races, page = [], 1
    while True:
        params["page"] = page
        for attempt in range(3):
            try:
                r = requests.get(API, params=params, headers=HEADERS, timeout=45)
                r.raise_for_status()
                batch = r.json().get("races", [])
                break
            except (requests.RequestException, ValueError) as e:
                if attempt == 2:
                    raise
                print(f"page {page} attempt {attempt + 1} failed ({e}); retrying")
                time.sleep(5 * (attempt + 1))
        races += [b.get("race", b) for b in batch]
        print(f"page {page}: {len(batch)} races")
        if len(batch) < PER_PAGE or page >= 20:
            break
        page += 1
    return races


def esc(s):
    return html.escape(s or "", quote=True)


def date_badge(d, end):
    if not end:
        return (f'      <div class="race-date"><div class="dow">{d.strftime("%a")}</div><div class="day">{d.day}</div>'
                f'<div class="mon">{d.strftime("%b")}</div></div>\n')
    mon = d.strftime("%b") if end.month == d.month else f'{d.strftime("%b")}-{end.strftime("%b")}'
    return (f'      <div class="race-date range"><div class="dow">{d.strftime("%a")}-{end.strftime("%a")}</div>'
            f'<div class="day">{d.day}-{end.day}</div><div class="mon">{mon}</div></div>\n')


def render_page(data):
    """Writes the race list into races.html between the RACES markers as
    plain HTML (so search engines can read it), plus SportsEvent structured
    data for the next 60 races. The page's own script adds the filters."""
    races = data["races"]
    parts = []
    if not races:
        parts.append('  <p>No upcoming races found right now. Check back soon.</p>')
    by_month = {}
    for r in races:
        by_month.setdefault(r["date"][:7], []).append(r)
    for ym, rs in by_month.items():
        label = dt.date.fromisoformat(ym + "-01").strftime("%B %Y")
        parts.append(f'  <section class="race-month"><h2>{label}</h2>')
        for r in rs:
            d = dt.date.fromisoformat(r["date"])
            end = dt.date.fromisoformat(r["end_date"]) if r.get("end_date") else None
            if end:
                # One chip per day, e.g. "Sat: Marathon, Half marathon"
                by_day = {}
                for e in r["events"]:
                    if e["start"] and e["type"] != "Other":
                        by_day.setdefault(e["start"][:10], set()).add(e["type"])
                chips = "".join(
                    f'<span class="race-chip">{dt.date.fromisoformat(day).strftime("%a")}: '
                    f'{esc(", ".join(sorted(kinds)))}</span>'
                    for day, kinds in sorted(by_day.items()))
            else:
                chips = "".join(f'<span class="race-chip">{esc(x)}</span>' for x in r["types"] if x != "Other")
            if not r["registration_open"]:
                chips += '<span class="race-chip closed">registration closed</span>'
            text = f'{r["name"]} {r["city"]} {r["region"]}'.lower()
            where = esc(r["city"] or "South Carolina") + (" · " + esc(r["region"]) if r["region"] != "Other SC" else "")
            parts.append(
                f'    <article class="race-item" data-region="{esc(r["region"])}" data-types="{esc("|".join(r["types"]))}" '
                f'data-virtual="{1 if r["virtual"] else 0}" data-text="{esc(text)}">\n'
                + date_badge(d, end) +
                f'      <div class="race-info"><h3><a href="{esc(r["url"])}" target="_blank" rel="noopener">{esc(r["name"])}</a></h3>\n'
                f'        <p class="race-where">{where}</p><div class="race-chips">{chips}</div></div>\n'
                f'    </article>')
        parts.append('  </section>')
    events = []
    for r in [x for x in races if not x["virtual"]][:60]:
        events.append({
            "@type": "SportsEvent",
            "name": r["name"],
            "startDate": min((e["start"] for e in r["events"] if e["start"]), default=r["date"]),
            "endDate": max((e["start"] for e in r["events"] if e["start"]), default=r.get("end_date") or r["date"]),
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": {"@type": "Place", "name": r["city"] or "South Carolina",
                         "address": {"@type": "PostalAddress", "addressLocality": r["city"],
                                     "addressRegion": "SC", "addressCountry": "US"}},
            "url": r["url"],
            "sport": "Running",
        })
    ld = json.dumps({"@context": "https://schema.org", "@graph": events}, ensure_ascii=False)
    parts.append(f'  <script type="application/ld+json">{ld}</script>')
    block = "\n".join(parts)
    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    page = re.sub(r"<!--RACES:START-->.*?<!--RACES:END-->",
                  lambda m: "<!--RACES:START-->\n" + block + "\n<!--RACES:END-->", page, flags=re.S)
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Rendered {len(races)} races into {PAGE}")


def main():
    raw = fetch_all()
    out = []
    for r in raw:
        if r.get("is_draft_race") == "T" or r.get("is_private_race") == "T":
            continue
        addr = r.get("address") or {}
        if (addr.get("state") or "").upper() != STATE:
            continue
        when = parse_date(r.get("next_date"))
        # Some listings are ongoing programs or teams with a stale next_date;
        # only keep races actually coming up.
        if not when or when.date() < dt.date.today():
            continue
        events = []
        for e in r.get("events") or []:
            ename = (e.get("name") or "").strip()
            # Skip placeholder events and virtual add-ons of in-person races.
            if re.search(r"\btest event\b", ename, re.I) or "virtual" in ename.lower():
                continue
            start = parse_date(e.get("start_time"))
            events.append({
                "name": ename,
                "distance": e.get("distance"),
                "type": distance_bucket(e.get("distance")),
                "start": start.strftime("%Y-%m-%dT%H:%M") if start else None,
            })
        types = sorted({e["type"] for e in events if e["type"]})
        is_virtual = "virtual" in (r.get("name") or "").lower()
        # Multi-day race weekends (e.g. a Friday 5K + Saturday marathon):
        # RunSignup's next_date is the FIRST day. Keep that for sorting, but
        # record the last day too so the page can show the whole range and
        # which event falls on which day.
        event_days = sorted({e["start"][:10] for e in events if e["start"]})
        end_date = event_days[-1] if event_days and event_days[-1] > when.date().isoformat() else None
        out.append({
            "id": r.get("race_id"),
            "name": html.unescape(r.get("name") or ""),
            "date": when.date().isoformat(),
            "end_date": end_date,
            "city": (addr.get("city") or "").strip(),
            "region": region_for(addr.get("city")),
            "url": r.get("url"),
            "registration_open": r.get("is_registration_open") == "T",
            "virtual": is_virtual,
            "types": types,
            "events": events,
            "blurb": clean_text(r.get("description")),
        })
    out.sort(key=lambda x: (x["date"], x["name"]))
    data = {
        "updated": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "source": "RunSignup",
        "state": STATE,
        "count": len(out),
        "races": out,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {len(out)} South Carolina races to {OUT}")
    render_page(data)


if __name__ == "__main__":
    main()
