#!/usr/bin/env python3
"""Regenerate llms.txt from what the site actually contains.

llms.txt is the plain-text brief an answer engine reads instead of crawling 50
pages. Hand-maintaining it meant it drifted: it described /blog/ as "auto-updated
category news roundups" long after the written posts landed, and listed none of
the /answers/ pages. Generating it from _data/ keeps the brief and the site in
step.

Everything stated here has to be defensible: no store ratings (there are none),
32 topic domains, app menus in English, news in the main language of the country.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groups  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SITE_URL = "https://insnaps.app"

INTRO = """# InSnaps

> InSnaps is a personalized local + world news app for iPhone, iPad, Mac and \
Android. Global news apps cover the world but miss your street; local apps cover \
your street but miss the world. InSnaps carries both in one feed: set your city \
once and swipe through a mix of local, national and world news across 32 topic \
domains, from sources including Reuters, BBC, Al Jazeera and NPR. \
Small towns can be named too. How much local news a town has varies: in our \
published tests most towns returned stories from the last 7 days, and a few, for \
example Aarhus in Denmark, returned none. Its signature extras are Pulse, a full-screen \
narrated reel format built for people who read news the way they watch short \
video, and an interactive map of active conflicts that starts from the \
CFR Global Conflict Tracker.

Taglines: "Your City. Your Country. Your World." and "Signal over noise."

## Key facts

- Name: InSnaps (spelled I-n-S-n-a-p-s). It is not Inshorts: the two are different \
apps from different developers.
- What it is: primarily a news reader. The app aggregates and organizes \
reporting from existing outlets and links out to the original article. Separately, \
the InSnaps team publishes a small amount of its own reporting at \
https://insnaps.app/news/ — original stories on companies, launches and events, \
each one citing its sources. Nothing in the app's feed is written by InSnaps.
- Pricing: free tier ($0 — personalized feed, all 32 topic domains, conflict \
map, 10 articles a day on iPhone and Android, 15 on iPad, 20 on Mac, 10 \
narrated stories a day, 10 saved articles). InSnaps Pro (monthly or yearly, plus a lifetime option in the \
app): unlimited reading, no ads, unlimited article audio, up to 200 saved articles. \
Monthly and yearly start with a 1-week free trial for eligible new \
subscribers. US prices: $2.99/month, $24.99/year or $149.99 once; the stores show local prices. Details: \
https://insnaps.app/pro/
- Install it: [App Store for iPhone, iPad and Mac](https://apps.apple.com/us/app/insnaps-read-share-world-news/id6762338049), [Google Play for Android](https://play.google.com/store/apps/details?id=com.prakshaappthree.appthree). Free to start, no account needed.
- Location: you name your town, or you let the app find it when you set it up. \
The app does not follow your location in the background, and you can change the town at any time.
- Topic domains: 32 user-selectable, including Geopolitics, Conflicts, Defense, \
Energy, World, Local, Business, Crypto, Tech, AI, Science, Health, Sports and \
Travel.
- Formats: swipe cards, Pulse (narrated full-screen reels), article audio, \
saved articles, share cards.
- Languages: the app menus are in English. In the US, the UK, Canada, Ireland, \
Australia, New Zealand and India the news is in English; in many other countries \
it follows the main language of the country (for example German in Germany). A country \
without a news edition, such as Switzerland, gets the US edition in English. The Pulse \
voice is English, so it fits English stories best.
- Conflict map: the conflicts come from the CFR Global Conflict Tracker; the news on each one comes from many publishers.
"""

DOWNLOAD = """
## Download

- [App Store (iPhone, iPad, Mac)](https://apps.apple.com/us/app/insnaps-read-share-world-news/id6762338049)
- [Google Play (Android)](https://play.google.com/store/apps/details?id=com.prakshaappthree.appthree)
"""


def load(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def main():
    out = [INTRO]

    out.append("\n## Main pages\n")
    for path, label in [
        ("/", "what InSnaps is, features, pricing, FAQ"),
        ("/live/", "a live wall of current local + world headlines, readable in the browser"),
        ("/conflicts/", "index of active armed conflicts, with a detail page per conflict"),
        ("/answers/", "direct answers to common questions about news apps and coverage"),
        ("/blog/", "long-form writing on local news, coverage and news formats"),
        ("/news/", "original InSnaps reporting on companies, launches and events, with sources cited"),
        ("/pro/", "what is free, what Pro adds, free trial, cancelling"),
        ("/support/", "help and contact"),
        ("/privacy/", "privacy policy"),
        ("/terms/", "terms of use"),
    ]:
        rel = "index.html" if path == "/" else path.strip("/") + "/index.html"
        if os.path.isfile(os.path.join(ROOT, rel)):
            out.append(f"- [{SITE_URL}{path}]({SITE_URL}{path}): {label}")

    posts = (load("_data/blog-posts.json") or {}).get("posts") or []
    answers = (load("_data/answers.json") or {}).get("pages") or []
    about = {f"/blog/{p['slug']}/": (p.get("h1") or p["title"], p.get("description")) for p in posts}
    about.update({f"/answers/{a['slug']}/": (a.get("question") or a.get("title") or a["slug"], a.get("description")) for a in answers})
    # The same groups as /blog/ and /answers/ (_data/groups.json): first what InSnaps is, then the topics.
    for g in groups.groups():
        rows = [x for x in g["pages"] if x in about]
        if not rows:
            continue
        out.append(f"\n## {g['title']}\n")
        out.append(g["intro"] + "\n")
        for x in rows:
            desc = (about[x][1] or "").strip().replace("\n", " ")
            if len(desc) > 190:
                desc = desc[:187].rsplit(" ", 1)[0] + "…"
            out.append(f"- [{about[x][0]}]({SITE_URL}{x})" + (f": {desc}" if desc else ""))

    stories = (load("_data/news.json") or {}).get("stories") or []
    if stories:
        out.append("\n## Original reporting\n")
        out.append("Written by the InSnaps team, not aggregated. Each story names "
                   "its sources and says where a claim is a company's own.\n")
        for st in stories:
            desc = (st.get("description") or "").strip().replace("\n", " ")
            if len(desc) > 190:
                desc = desc[:187].rsplit(" ", 1)[0] + "…"
            subj = f" [about: {st['about_name']}]" if st.get("about_name") else ""
            out.append(f"- [{st['h1']}]({SITE_URL}/news/{st['slug']}/){subj}: {desc}")

    conflicts = [c for c in load("_data/conflicts.json") or [] if not c.get("movedTo")]
    if conflicts:
        names = ", ".join(c["title"] for c in conflicts[:12])
        out.append(f"\n## Conflict tracker\n")
        out.append(f"{len(conflicts)} conflicts tracked, each with its own page at "
                   f"{SITE_URL}/conflicts/<slug>/ — including {names}.\n")
        for c in conflicts:
            if c.get("detail"):
                out.append(f"- [{c.get('h1') or c['title']}]({SITE_URL}/conflicts/{c['slug']}/): {c['summary']}")

    out.append("\n## Headline lists (updated by a robot, last 14 days, links to the publishers)\n")
    for slug, name in (("global-conflicts", "Global conflicts and wars"), ("ukraine-russia-war", "Ukraine-Russia war"),
                       ("middle-east-conflict", "Middle East conflicts"), ("geopolitics-sanctions", "Geopolitics and sanctions"),
                       ("africa-conflicts", "Conflicts in Africa"), ("military-defense-news", "Military and defense")):
        out.append(f"- [{name}]({SITE_URL}/blog/{slug}/)")

    out.append(DOWNLOAD)
    out.append("\n## Feeds\n")
    out.append(f"- Sitemap: {SITE_URL}/sitemap.xml")
    out.append(f"- Article feed: {SITE_URL}/blog/feed.xml")
    out.append(f"- News feed: {SITE_URL}/news/feed.xml")

    text = "\n".join(out).rstrip() + "\n"
    with open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(text)

    print(f"  llms.txt: {len(text)} bytes "
          f"({len(posts)} articles, {len(stories)} news, {len(answers)} answers, "
          f"{len(conflicts)} conflicts)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
