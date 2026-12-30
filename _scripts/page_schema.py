#!/usr/bin/env python3
"""Complete the JSON-LD of answer, blog and conflict pages from what the page itself shows.

Runs after the generators and before check_site.py. It adds, only where missing:
FAQPage (question headings + the visible text under them), BreadcrumbList, citation (the
sources linked in the text), speakable (the short answer), about/mentions (the entity, with
its Wikipedia page from _data/entities.json), wordCount, dateModified, and a Dataset for
pages with our own town test. /news/ has its own complete graph and is not touched.
Nothing goes into the data that a reader cannot see on the page. Safe to run twice.
"""
import csv, glob, html, io, json, os, re, sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from groups import EXPLAIN  # noqa: E402  the same words are visible on the page

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://insnaps.app"
ORG, APP = SITE + "/#organization", SITE + "/#app"
# Typed as a plain Thing: a SoftwareApplication node without a rating is reported as an error by Google.
APP_REF = {"@type": "Thing", "@id": APP, "name": "InSnaps", "url": SITE + "/"}
# On a page that shows the explanation of InSnaps, the data explains it too.
APP_FULL = dict(APP_REF, additionalType="https://schema.org/MobileApplication", description=EXPLAIN,
                subjectOf={"@type": "WebPage", "@id": SITE + "/answers/what-is-insnaps/", "name": "What is InSnaps?"},
                sameAs=["https://apps.apple.com/us/app/insnaps-read-share-world-news/id6762338049",
                        "https://play.google.com/store/apps/details?id=com.prakshaappthree.appthree"],
                potentialAction={"@type": "DownloadAction", "name": "Get InSnaps", "target": [
                    "https://apps.apple.com/us/app/insnaps-read-share-world-news/id6762338049",
                    "https://play.google.com/store/apps/details?id=com.prakshaappthree.appthree"]})
ARTICLE = ("Article", "BlogPosting", "NewsArticle")
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
SKIP_HOSTS = ("insnaps.app", "play.google.com", "apps.apple.com", "x.com", "instagram.com", "fonts.g")
TESTS = {"news-app-uk": ("town-test-gb.json", "United Kingdom"),
         "news-app-canada": ("town-test-ca.json", "Canada"),
         "us-news-app": ("town-test-us.json", "United States"),
         "european-news-app": ("town-test-eu.json", "Europe"),
         "local-news-by-town": ("town-test-all.json", None),
         "news-app-that-covers-my-town": ("town-test.json", None)}


def load(p, d):
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def text(s):
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", s, flags=re.S)
    s = re.sub(r"</(li|p|td|th|tr|h\d)>", " ", s)
    s = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()
    s = re.sub(r"^(The )?[Ss]hort answer:\s*", "", s)
    return s[:1].upper() + s[1:]


def body(page):
    m = re.search(r"<main\b.*?</main>", page, re.S)
    return re.sub(r"<(nav|aside|footer)\b.*?</\1>", " ", m.group(0), flags=re.S) if m else ""


def shorten(s, n=700):
    if len(s) <= n:
        return s
    cut = s[:n]
    end = max(cut.rfind(". "), cut.rfind("? "))
    return cut[:end + 1] if end > 120 else ""


def questions(main):
    """(question, answer) for each heading that is a question: the first paragraph or list under it."""
    out = []
    parts = re.split(r"(<h[1-3]\b[^>]*>.*?</h[1-3]>)", main, flags=re.S)
    for i in range(1, len(parts) - 1, 2):
        q = text(parts[i])
        if not q.endswith("?") or q in [x for x, _ in out]:
            continue
        first = re.search(r"<(p|ul|ol|table)\b(?![^>]*(?:-meta|post-back))", parts[i + 1])
        if first and first.group(1) == "table":
            continue  # the answer is the table; the paragraph after it is about something else
        lead = re.search(r'<p class="ans-lead"[^>]*>(.*?)</p>', parts[i + 1], re.S)
        block = lead or next((m for m in re.finditer(r"<(?:p|ul|ol)\b(?![^>]*(?:-meta|post-back))[^>]*>(.*?)</(?:p|ul|ol)>",
                                                    parts[i + 1], re.S) if len(text(m.group(1))) > 20), None)
        a = shorten(text(block.group(1))) if block else ""
        if a and not a.endswith(":"):
            out.append((q, a))
    return out


def citations(main):
    seen, out = set(), []
    for u, t in re.findall(r'<a\b[^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', main, re.S):
        u = html.unescape(u)
        host = u.split("/")[2]
        if u in seen or any(host == h or host.endswith("." + h) or host.startswith(h) for h in SKIP_HOSTS):
            continue
        seen.add(u)
        out.append({"@type": "CreativeWork", "name": text(t) or host, "url": u})
    return out


def dataset(slug, url, date):
    name, country = TESTS[slug]
    d = load("_data/" + name, None)
    if not d or not d.get("towns"):
        return None
    # Shrewsbury (UK) mixes in Shrewsbury, Massachusetts; the page leaves it out too.
    rows = sorted((r for r in d["towns"] if r["town"] != "Shrewsbury"), key=lambda r: -r["week"])
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["town", "country", "stories_last_7_days", "stories_last_24_hours", "headline_or_outlet_names_town", "tested"])
    for r in rows:
        w.writerow([r["town"], r["cc"], r["week"], r["day"], r["named"], d["tested"]])
    rel = "answers/%s/local-news-test.csv" % slug
    with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as out:
        out.write(f.getvalue())
    where = country or "several countries"
    n = {"@type": "Dataset", "@id": url + "#dataset",
         "name": "Local news stories per town, %s, %s" % (where, d["tested"]),
         "description": "How many local news stories InSnaps found for %d towns and cities in %s in the last 7 days and "
                        "the last 24 hours. Each story is counted once. Tested on %s." % (len(rows), where, d["tested"]),
         "url": url, "creator": {"@id": ORG}, "datePublished": d["tested"], "isAccessibleForFree": True,
         "variableMeasured": ["Stories in the last 7 days", "Stories in the last 24 hours",
                              "Stories whose headline or outlet names the town"],
         "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": SITE + "/" + rel}]}
    if country:
        n["spatialCoverage"] = country
    return n


def iso(s):
    for fmt in ("%d %B %Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s or "", fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass


def enrich(path, conflicts, entities):
    section, slug = path.split("/")[-3:-1]
    page = open(path, encoding="utf-8").read()
    blocks, graph = LD.findall(page), []
    for b in blocks:
        d = json.loads(b)
        graph += d["@graph"] if isinstance(d, dict) and "@graph" in d else d if isinstance(d, list) else [d]
    art = next((n for n in graph if n.get("@type") in ARTICLE), None)
    main = body(page)
    if not art or not main:
        return None
    url = "%s/%s/%s/" % (SITE, section, slug)
    h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", main, re.S)
    c = conflicts.get(slug, {}) if section == "conflicts" else {}
    art["@id"] = url + "#article"
    if h1:
        art["headline"] = text(h1.group(1))
    if iso(c.get("reviewed")):
        art["dateModified"] = iso(c["reviewed"])
    if c.get("published"):
        art["datePublished"] = c["published"]
    art["wordCount"] = len(text(main).split())
    art["isPartOf"] = {"@type": "WebSite", "@id": SITE + "/#website", "name": "InSnaps", "url": SITE + "/"}
    cites = citations(main)
    if cites:
        art["citation"] = cites
    sel = ".conflict-summary p" if section == "conflicts" else ".ans-lead"
    if sel == ".conflict-summary p" or 'class="ans-lead"' in main:
        art["speakable"] = {"@type": "SpeakableSpecification", "cssSelector": ["h1", sel]}
    ent = entities.get(slug)
    if ent:
        art["about"] = [{"@type": "Thing", "name": e["name"], "sameAs": e["sameAs"]} for e in ent]
    if section == "answers":
        art["about"] = art.get("about") if ent else {"@id": APP}
    art["mentions"] = [APP_FULL if EXPLAIN in html.unescape(page) else APP_REF]

    qs = questions(main)
    faq = next((n for n in graph if n.get("@type") == "FAQPage"), None)
    if qs and not faq:
        faq = {"@type": "FAQPage", "mainEntity": []}
        graph.append(faq)
    if faq:
        have = {re.sub(r"\W+", "", q["name"].lower()) for q in faq["mainEntity"]}
        new = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
               for q, a in qs if re.sub(r"\W+", "", q.lower()) not in have]
        faq["mainEntity"] = new + faq["mainEntity"] if section != "answers" else \
            [q for q in new if h1 and q["name"] == text(h1.group(1))] + faq["mainEntity"] + \
            [q for q in new if not (h1 and q["name"] == text(h1.group(1)))]
        for q in faq["mainEntity"]:
            a = q["acceptedAnswer"]
            a["text"] = re.sub(r"\[([^\]]+)\]\(https?://[^)]+\)", r"\1", a["text"])
    if not any(n.get("@type") == "BreadcrumbList" for n in graph):
        names = [("Home", SITE + "/"), (section.capitalize(), "%s/%s/" % (SITE, section)), (c.get("title") or art["headline"], url)]
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(names)]})
    if section == "answers" and slug in TESTS:
        graph = [n for n in graph if n.get("@type") != "Dataset"]
        d = dataset(slug, url, None)
        if d:
            graph.append(d)
    for n in graph:
        n.pop("@context", None)
    one = '<script type="application/ld+json">%s</script>' % json.dumps(
        {"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    first = [True]

    def put(_):
        if first[0]:
            first[0] = False
            return one
        return ""
    new = LD.sub(put, page)
    if new != page:
        open(path, "w", encoding="utf-8").write(new)
    return len(faq["mainEntity"]) if faq else 0, len(cites), "about" in art


def main():
    data = load("_data/conflicts.json", [])
    data = data if isinstance(data, list) else list(data.values())[0]
    conflicts = {c["slug"]: c for c in data}
    entities = load("_data/entities.json", {})
    n = 0
    for sec in ("answers", "blog", "conflicts"):
        for p in sorted(glob.glob(os.path.join(ROOT, sec, "*", "index.html"))):
            r = enrich(p, conflicts, entities)
            if r:
                n += 1
                if "-v" in sys.argv:
                    print("  %-62s %2d questions, %2d sources%s" % (os.path.relpath(p, ROOT), r[0], r[1], "" if r[2] else ", NO ENTITY"))
    n += collection("conflicts", "Conflicts", [
        {"@type": "ListItem", "position": i + 1, "name": c["title"], "url": "%s/conflicts/%s/" % (SITE, c["slug"])}
        for i, c in enumerate(c for c in data if not c.get("movedTo"))])
    n += collection("live", "Live", [])
    print("  page data completed on %d pages" % n)


def collection(section, name, items):
    """A list page: CollectionPage, BreadcrumbList and, if given, its ItemList. Keeps an authored FAQPage."""
    path = os.path.join(ROOT, section, "index.html")
    page = open(path, encoding="utf-8").read()
    url = "%s/%s/" % (SITE, section)
    title = html.unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1)).split(" | ")[0]
    desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', page).group(1))
    graph = []
    for b in LD.findall(page):
        d = json.loads(b)
        graph += d.get("@graph", [d])
    graph = [n for n in graph if n.get("@type") not in ("CollectionPage", "BreadcrumbList")]
    for n in graph:
        n.pop("@context", None)
    col = {"@type": "CollectionPage", "@id": url + "#page", "name": title, "description": desc, "url": url,
           "inLanguage": "en", "isPartOf": {"@id": SITE + "/#website"}, "publisher": {"@id": ORG}}
    if items:
        col["mainEntity"] = {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": items}
    graph = [col, {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": name, "item": url}]}] + graph
    one = '<script type="application/ld+json">%s</script>' % json.dumps(
        {"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("</", "<\\/")
    rest = LD.sub("", page)
    new = rest.replace("</head>", "  " + one + "\n</head>", 1)
    if new != page:
        open(path, "w", encoding="utf-8").write(re.sub(r"\n[ \t]*\n(  <script type=.application/ld)", r"\n\1", new))
    return 1


if __name__ == "__main__":
    main()
