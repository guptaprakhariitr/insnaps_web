#!/usr/bin/env python3
"""Test of the town feed: the same requests that the InSnaps app sends for the Local domain (news_rss_engine.dart), for many towns.

  python3 _scripts/town_test.py        about 9 minutes (slow on purpose: Google limits fast calls); writes _data/town-test.json

For each town it counts: stories of the last 7 days (week), of the last 24 hours (day), stories whose headline or
publisher names the town (named), and how many different publishers those have. These counts are the source of the tables on the answer pages: write the test date next to them.
Run it again before you change a number on a page. Never write a count that is not in the json.
"""
import datetime as dt, email.utils as eu, json, os, sys, time, unicodedata, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

PAUSE = 5.0
LOC = {"US": ("en-US", "US:en"), "GB": ("en-GB", "GB:en"), "CA": ("en-CA", "CA:en"), "AU": ("en-AU", "AU:en"),
       "NZ": ("en-NZ", "NZ:en"), "IE": ("en-IE", "IE:en"), "DE": ("de", "DE:de"), "FR": ("fr", "FR:fr"),
       "NL": ("nl", "NL:nl"), "NO": ("no", "NO:no"), "SE": ("sv", "SE:sv"), "ES": ("es", "ES:es"), "IT": ("it", "IT:it"),
       "DK": ("da", "DK:da"), "PL": ("pl", "PL:pl"), "IN": ("en-IN", "IN:en"), "ZA": ("en-ZA", "ZA:en"), "BR": ("pt-BR", "BR:pt-419"), "JP": ("ja", "JP:ja")}
TOWNS = {
    "US": ["Kearney", "Bozeman", "Duluth", "Flagstaff", "Dubuque", "Missoula"], "GB": ["Carlisle", "Inverness", "Shrewsbury", "Swansea", "Doncaster"],
    "CA": ["Red Deer", "Kamloops", "Moncton", "Thunder Bay"], "AU": ["Wagga Wagga", "Ballarat", "Cairns"], "NZ": ["Invercargill", "Rotorua"],
    "IE": ["Sligo", "Galway"], "NO": ["Tromsø", "Bodø"], "DE": ["Göttingen", "Passau"], "FR": ["Quimper", "Annecy"], "NL": ["Zwolle"],
    "SE": ["Kalmar"], "ES": ["Cáceres"], "IT": ["Trento"], "ZA": ["George"], "BR": ["Uberaba"], "IN": ["Nanded", "Bhilwara", "Jhunjhunu"]}
# One country with more towns, for a country page: town_test.py GB  ->  _data/town-test-gb.json
# Only names that mean one place: "Norwich", "Truro", "Hereford" or "Sudbury" also bring stories from towns with the same name elsewhere.
MORE = {
    "GB": ["Wrexham", "Inverness", "Swansea", "Doncaster", "Huddersfield", "Grimsby", "Llandudno", "Kirkcaldy", "Milton Keynes", "Enniskillen"],
    "CA": ["Red Deer", "Kamloops", "Moncton", "Thunder Bay", "Lethbridge", "Kelowna", "Fredericton", "Saskatoon", "Whitehorse", "Medicine Hat"],
    "US": ["Boise", "Chattanooga", "Tulsa", "Spokane", "Albuquerque", "Sioux Falls", "Anchorage", "Asheville", "Baton Rouge", "El Paso"],
    "IE": ["Galway", "Cork", "Limerick", "Tralee", "Sligo", "Letterkenny", "Dundalk", "Athlone", "Kilkenny", "Ennis"],
    "EU": {"DE": ["Heidelberg"], "FR": ["Grenoble"], "NL": ["Groningen"], "NO": ["Bergen"], "SE": ["Uppsala"], "ES": ["Zaragoza"], "IT": ["Bologna"],
           "IE": ["Galway"], "DK": ["Aarhus"], "PL": ["Gdańsk"]}}
fold = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.lower().replace("ø", "o")) if not unicodedata.combining(c))


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()


def one(cc, town):
    """The three requests of the app for the Local domain: the town section and two searches. One count per story."""
    hl, ceid = LOC[cc]
    tail = "hl=%s&gl=%s&ceid=%s" % (hl, cc, ceid)
    q = urllib.parse.quote
    urls = ["https://news.google.com/rss/headlines/section/geo/%s?%s" % (q(town), tail)]
    urls += ["https://news.google.com/rss/search?q=%s&%s" % (q(town + " " + kw), tail) for kw in ("local news", "city news")]
    now, seen, pubs, sample, week, day, named, geo = dt.datetime.now(dt.timezone.utc), set(), set(), [], 0, 0, 0, 0
    for i, u in enumerate(urls):
        body = get(u)
        time.sleep(PAUSE)
        for it in ET.fromstring(body).iter("item"):
            age = now - eu.parsedate_to_datetime(it.findtext("pubDate"))
            src, title = it.findtext("source") or "", it.findtext("title") or ""
            head = title[: -len(src) - 3] if src and title.endswith(src) else title
            if age > dt.timedelta(days=7) or fold(head) in seen:
                continue
            seen.add(fold(head))
            week += 1
            geo += i == 0
            day += age <= dt.timedelta(days=1)
            if fold(town) in fold(head) or fold(town) in fold(src):
                named += 1
                pubs.add(src)
                sample.append(title)
    return dict(town=town, cc=cc, week=week, day=day, geo=geo, named=named, publishers=len(pubs), sample=sample[:4], who=sorted(pubs)[:12])


def main():
    cc_only = sys.argv[1].upper() if len(sys.argv) > 1 else ""
    towns_by_cc = TOWNS if not cc_only else MORE[cc_only] if isinstance(MORE[cc_only], dict) else {cc_only: MORE[cc_only]}
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_data", "town-test%s.json" % ("-" + cc_only.lower() if cc_only else ""))
    today = dt.date.today().isoformat()
    old = json.load(open(out)) if os.path.exists(out) else {}
    rows = old.get("towns", []) if old.get("tested") == today else []   # a second run on one day goes on where it stopped
    have, bad = {(r["cc"], r["town"]) for r in rows}, 0
    for cc, towns in towns_by_cc.items():
        for town in towns:
            if (cc, town) in have:
                continue
            try:
                r = one(cc, town)
            except Exception as e:
                print(cc, town, str(e)[:80], flush=True)
                bad += 1
                if bad >= 3:
                    print("Google limits us: stop. Run it again in 15 minutes.")
                    return
                time.sleep(20)
                continue
            rows.append(r)
            json.dump({"tested": today, "towns": rows}, open(out, "w"), ensure_ascii=False, indent=1)
            print(cc, town, "week %(week)s day %(day)s geo %(geo)s named %(named)s pubs %(publishers)s" % r, "|", (r["sample"] or [""])[0][:70], flush=True)


if __name__ == "__main__":
    main()
