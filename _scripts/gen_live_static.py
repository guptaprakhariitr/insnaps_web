#!/usr/bin/env python3
"""Write today's headlines as plain HTML into /live/ (between the LIVE_STATIC markers).

The wall on /live/ is drawn by JavaScript from _data/live/*.json. Search engines and AI
crawlers that do not run it saw 119 words and no headline. This block holds the newest
headlines of the same files. Runs after gen_live_feed.py. Python standard library only.
"""
import html
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PAGE = os.path.join(ROOT, "live", "index.html")
PER_LIST = 8
NOT_NEWS = {"Reform UK", "Labour Party", "Conservative Party", "BJP", "GOP"}   # a party's own site is not a news source
NOT_A_HEADLINE = re.compile(r"(?i)\b(vote in our|morning poll|newsletter|sign up|subscribe|crossword|horoscope|wordle)\b")


def clean_title(title):
    """The headline without the site name some feeds add ("... | India News"), or "" if it is not a headline."""
    parts = [p.strip() for p in re.split(r"\s\|\s", str(title))]
    title = max(parts, key=len)
    return "" if NOT_A_HEADLINE.search(title) or len(title.split()) < 4 or len(title) > 200 else title


def load(name):
    try:
        with open(os.path.join(ROOT, "_data", "live", name + ".json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    world, nations = load("world"), load("countries")
    by_cc = nations.get("countries") or {}
    groups = [("World", world.get("cards")), ("India", by_cc.get("IN")),
              ("United States", by_cc.get("US")), ("United Kingdom", by_cc.get("GB"))]
    e = lambda s: html.escape(str(s), quote=True)
    seen, cols = set(), []
    for name, cards in groups:
        rows = []
        for c in sorted(cards or [], key=lambda c: c.get("publishedAt") or "", reverse=True):
            title = clean_title(c.get("title", ""))
            key = re.sub(r"\W+", "", title.lower())[:60]
            if c.get("source") in NOT_NEWS or not key or key in seen or not str(c.get("url", "")).startswith("https://"):
                continue
            seen.add(key)
            rows.append(f'<li><a href="{e(c["url"])}" target="_blank" rel="noopener nofollow">{e(title)}</a>'
                        f'<span>{e(c.get("source") or "")}</span></li>')
            if len(rows) == PER_LIST:
                break
        if rows:
            cols.append(f"        <div><h3>{name}</h3><ul>\n          " + "\n          ".join(rows) + "\n        </ul></div>")
    if not cols:
        print("  ! no headlines: the text block on /live/ stays as it is", file=sys.stderr)
        return 0
    stamp = max(filter(None, [world.get("generatedAt"), nations.get("generatedAt")]), default=None)
    if not stamp:
        return 0
    at = datetime.fromisoformat(stamp).astimezone(timezone.utc)
    when = f"{at.day} {at:%B %Y, %H:%M} UTC"
    block = ("      <section class=\"live-text\">\n        <h2>News in short today</h2>\n"
             f"        <p>The newest headlines as text, collected on <time datetime=\"{at:%Y-%m-%dT%H:%MZ}\">{when}</time>. "
             "In the InSnaps app you get this list for your own town too.</p>\n"
             "        <div class=\"live-text-grid\">\n" + "\n".join(cols) + "\n        </div>\n      </section>\n      ")
    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    new, n = re.subn(r"(<!-- LIVE_STATIC:start -->\n).*?(<!-- LIVE_STATIC:end -->)",
                     lambda m: m.group(1) + block + m.group(2), page, flags=re.S)
    if n != 1:
        print("  ! LIVE_STATIC markers missing in live/index.html", file=sys.stderr)
        return 1
    with open(PAGE, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"  live/index.html: {len(seen)} headlines as text ({when})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
