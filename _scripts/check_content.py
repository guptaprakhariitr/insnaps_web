#!/usr/bin/env python3
"""Content standard, the points a script can check, on the BUILT pages (blog, answers, news, conflicts).

  python3 _scripts/check_content.py            table of pages with a fault, lowest score first
  python3 _scripts/check_content.py --csv F    all pages: path, score, faults (for docs/content-score.csv of the app repo)

It reports; it does not stop the build. A point needs a person: a low score says where to look, not that a page is bad.
Points: answer (a first answer of 40 to 75 words), title (25 to 60 characters without the brand), desc (70 to 160), structure (2 or more
h2, a list or table), questions (2 or more h2 as questions; answers and blog only), sources (1 or more outside links),
faq (FAQPage equals the visible text), schema (Article with dateModified, one Organization), date (dateModified is visible),
links (3 or more links in the text to other pages of ours), image (own picture with alt text), store (both store links)."""
import glob, html, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KINDS = ("answers", "blog", "news", "conflicts")
MONTHS = "January February March April May June July August September October November December".split()


def text(h):
    h = re.sub(r"(?s)<(script|style|svg)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def squeeze(s):
    return re.sub(r"[^a-z0-9]+", "", text(s).lower())


def check(path):
    raw = open(path, encoding="utf-8").read()
    url = "/" + os.path.relpath(os.path.dirname(path), ROOT) + "/"
    kind = url.split("/")[1]
    if 'http-equiv="refresh"' in raw or 'content="noindex' in raw:
        return None
    nodes = []
    for block in re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', raw):
        d = json.loads(block)
        nodes += d.get("@graph", [d]) if isinstance(d, dict) else d
    typ = lambda n: n.get("@type") if isinstance(n.get("@type"), list) else [n.get("@type")]
    m = re.search(r"(?s)<main\b.*?</main>", raw)
    main = m.group(0) if m else raw
    seen = squeeze(main)
    bad = []
    first = next((text(p) for p in re.findall(r"(?s)<p\b[^>]*>(.*?)</p>", main) if len(text(p).split()) >= 25), "")
    n = len(first.split())
    if not 40 <= n <= 75:
        bad.append("answer %d words" % n)
    title = re.sub(r"\s*[|–-]\s*InSnaps.*$", "", html.unescape(re.search(r"(?s)<title>(.*?)</title>", raw).group(1))).strip()
    if not 25 <= len(title) <= 60:
        bad.append("title %d" % len(title))
    d = re.search(r'<meta name="description" content="([^"]*)"', raw)
    d = html.unescape(d.group(1)) if d else ""
    if not 70 <= len(d) <= 160:
        bad.append("desc %d" % len(d))
    h2 = [text(x) for x in re.findall(r"(?s)<h2\b[^>]*>(.*?)</h2>", main)]
    if len(h2) < 2 or not re.search(r"<(ul|ol|table|dl)\b", main):
        bad.append("structure")
    if kind in ("answers", "blog") and sum(x.endswith("?") for x in h2) < 2:
        bad.append("questions %d" % sum(x.endswith("?") for x in h2))
    out = {x.split("/")[2] for x in re.findall(r'https?://[^\s"<>)]+', main) if not re.search(r"insnaps\.app|apps\.apple|play\.google", x)}
    if not out:
        bad.append("sources %d" % len(out))
    faq = [q for x in nodes if "FAQPage" in typ(x) for q in x.get("mainEntity", [])]
    off = [q["name"] for q in faq if squeeze(q["name"]) not in seen or squeeze(q["acceptedAnswer"]["text"]) not in seen]
    if not faq or off:
        bad.append("faq %s" % (("differs: " + off[0][:40]) if off else "none"))
    art = [x for x in nodes if set(typ(x)) & {"Article", "NewsArticle", "BlogPosting"}]
    orgs = {x.get("@id") or x.get("name") for x in nodes if "Organization" in typ(x) and "InSnaps" in str(x.get("name"))}
    if not art or not art[0].get("dateModified") or len(orgs) > 1:
        bad.append("schema")
    if art and art[0].get("dateModified"):
        y, mo, da = art[0]["dateModified"][:10].split("-")
        t = text(main)
        forms = ("%s-%s-%s" % (y, mo, da), "%d %s %s" % (int(da), MONTHS[int(mo) - 1], y), "%s %d, %s" % (MONTHS[int(mo) - 1], int(da), y),
                 "%d %s %s" % (int(da), MONTHS[int(mo) - 1][:3], y), "%s %d, %s" % (MONTHS[int(mo) - 1][:3], int(da), y))
        if not any(f in t for f in forms):
            bad.append("date %s-%s-%s not visible" % (y, mo, da))
    body = re.sub(r'(?s)<nav\b.*?</nav>', "", main)
    own = {x.split("#")[0] for x in re.findall(r'href="(?:https://insnaps\.app)?(/(?:answers|blog|news|conflicts|live|pro|t)/[^"]*)"', body)} - {url}
    if len(own) < 3:
        bad.append("links %d" % len(own))
    pics = [x for x in re.findall(r"<img\b[^>]*>", main) if re.search(r'alt="[^"]{15,}"', x)]
    if not pics:
        bad.append("image")
    if "apps.apple.com" not in main or "play.google.com" not in main:
        bad.append("store")
    return url, 12 - len(bad), bad


def main():
    rows = [check(p) for k in KINDS for p in sorted(glob.glob(os.path.join(ROOT, k, "*", "index.html")))]
    rows = sorted((r for r in rows if r), key=lambda r: (r[1], r[0]))
    if "--csv" in sys.argv:
        with open(sys.argv[sys.argv.index("--csv") + 1], "w", encoding="utf-8") as f:
            f.write("path,score_of_12,faults\n" + "".join('%s,%d,"%s"\n' % (u, s, "; ".join(b).replace('"', "'")) for u, s, b in rows))
    for u, s, b in rows:
        if b:
            print("%2d/12  %-52s %s" % (s, u, "; ".join(b)))
    print("%d pages, %d with 12 of 12, average %.1f" % (len(rows), sum(not b for _, _, b in rows), sum(s for _, s, _ in rows) / max(1, len(rows))))


if __name__ == "__main__":
    main()
