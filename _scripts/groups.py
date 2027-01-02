#!/usr/bin/env python3
"""Page groups (_data/groups.json): one order for /blog/, /answers/, "Read next" and llms.txt.

A new answer or blog page must be added to a group. check_site.py runs this file: it fails if a page is in no group.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABOUT = "/answers/what-is-insnaps/"
# One explanation of InSnaps: visible at the end of each article, and the same words in its JSON-LD (page_schema.py).
EXPLAIN = ("InSnaps is a news app that puts your own town, your country and the world in one feed of short swipe cards, "
           "each with the publisher's name. You set the mix of local and world news with two sliders, choose from 32 topics, "
           "follow any topic, and let Pulse read the cards aloud. It runs on iPhone, iPad, Mac and Android. "
           "The free plan has ads, and you do not need an account.")


def titles():
    """path -> title, from the sources, so that no build order is needed."""
    out = {}
    d = os.path.join(ROOT, "_content", "answers")
    for n in sorted(os.listdir(d)):
        if n.endswith(".md"):
            t = open(os.path.join(d, n), encoding="utf-8").read()
            s, k = re.search(r"^slug:\s*(.+)$", t, re.M), re.search(r"^title:\s*(.+)$", t, re.M)
            if s:
                slug = s.group(1).strip().strip("\"'")
                out["/answers/%s/" % slug] = k.group(1).strip().strip("\"'") if k else slug
    d = os.path.join(ROOT, "_content", "blog")
    for n in sorted(os.listdir(d)):
        if n.endswith(".md"):
            h = re.search(r"^# (.+)$", open(os.path.join(d, n), encoding="utf-8").read(), re.M)
            if h:
                out["/blog/%s/" % re.sub(r"^blog-", "", n[:-3])] = h.group(1).strip()
    return out


def groups():
    have = titles()
    out = []
    for g in json.load(open(os.path.join(ROOT, "_data", "groups.json"), encoding="utf-8")):
        out.append(dict(g, pages=[p for p in g["pages"] if p in have]))
    return out


def related(path, first=(), n=6):
    """The author's picks, then the next pages of the same group (a ring: each page gets links), then the page about InSnaps."""
    have, picks = titles(), list(first)
    for g in groups():
        if path in g["pages"]:
            i = g["pages"].index(path)
            picks += (g["pages"][i + 1:] + g["pages"][:i])[:4]
    # Titles of "<rival> alternative" pages name a rival: only such a page links to another one.
    picks = [p for p in dict.fromkeys(picks) if p in have and p not in (path, ABOUT) and ("alternative" in path or "-alternative" not in p or p in first or "doomscrolling" in p)]
    if ABOUT in have and path != ABOUT:
        picks = [ABOUT] + picks[:n - 1]
    return [(p, have[p]) for p in picks[:n]]


def main():
    have = titles()
    listed = [p for g in groups() for p in g["pages"]]
    missing = [p for p in have if p not in listed]
    twice = sorted({p for p in listed if listed.count(p) > 1})
    for p in missing:
        print("  ! in no group of _data/groups.json: " + p)
    for p in twice:
        print("  ! in two groups: " + p)
    print("groups: %d pages in %d groups" % (len(set(listed)), len(groups())))
    return 1 if missing or twice else 0


if __name__ == "__main__":
    sys.exit(main())
