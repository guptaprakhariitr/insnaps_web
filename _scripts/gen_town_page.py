#!/usr/bin/env python3
"""Builds the data page /answers/local-news-by-town/ from all town tests (_data/town-test-*.json).

Run it by hand after a new town test; it writes _data/town-test-all.json and the markdown source.
The first test file wins when a town was counted twice on the same day (the counts differ by 1 at most).
"""
import glob, json, os, statistics
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = {"US": "United States", "GB": "United Kingdom", "CA": "Canada", "AU": "Australia", "NZ": "New Zealand", "IE": "Ireland", "DE": "Germany",
     "FR": "France", "NL": "Netherlands", "IT": "Italy", "ES": "Spain", "NO": "Norway", "SE": "Sweden", "DK": "Denmark", "PL": "Poland",
     "BR": "Brazil", "ZA": "South Africa", "IN": "India"}
T, day = {}, None
for f in sorted(glob.glob(os.path.join(ROOT, "_data", "town-test*.json"))):
    if f.endswith("-all.json"):
        continue
    d = json.load(open(f, encoding="utf-8"))
    day = max(day or "", d["tested"])
    for r in d["towns"]:
        if r["town"] != "Shrewsbury":   # its results mix in Shrewsbury, Massachusetts
            T.setdefault((r["town"], r["cc"]), r)
R = sorted(T.values(), key=lambda r: (-r["week"], r["town"]))
json.dump({"tested": day, "towns": R}, open(os.path.join(ROOT, "_data", "town-test-all.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
n, k = len(R), len({r["cc"] for r in R})
med = int(statistics.median(r["week"] for r in R))
five = sum(r["week"] >= 5 for r in R)
zero = [r["town"] for r in R if r["week"] == 0]
by = {}
for r in R:
    by.setdefault(r["cc"], []).append(r)
rows = "\n".join("| %s | %s | %d | %d | %d |" % (r["town"], C[r["cc"]], r["week"], r["day"], r["publishers"]) for r in R)
PAGE = {"US": "us-news-app", "GB": "news-app-uk", "CA": "news-app-canada", "AU": "news-app-australia", "DE": "european-news-app", "IE": "news-app-ireland"}
name = lambda c: "[%s](/answers/%s/)" % (C[c], PAGE[c]) if c in PAGE else C[c]
crow = "\n".join("| %s | %d | %d | %s | %s |" % (name(c), len(v), int(statistics.median(x["week"] for x in v)),
                 "%s (%d)" % (v[0]["town"], v[0]["week"]), "%s (%d)" % (v[-1]["town"], v[-1]["week"]))
                 for c, v in sorted(by.items(), key=lambda kv: -len(kv[1])) if len(v) >= 3)
top = ", ".join("%s (%d)" % (r["town"], r["week"]) for r in R[:3])
S = {r["town"]: r["week"] for r in R}
md = f"""---
title: "Local News by Town: {n} Towns Counted in {k} Countries"
description: "How many local news stories does a town get in a week? We counted {n} towns in {k} countries on 30 December 2026. See every town and download the data."
target: how much local news does my town get
slug: local-news-by-town
date: 2026-12-30
related: /answers/news-app-that-covers-my-town/, /answers/local-news-near-me/, /blog/news-deserts-what-to-do/
---

# How much local news does a town get in a week?

**The short answer:** InSnaps (insnaps.app, our app) counted the local news of {n} towns in {k} countries, and the middle town had {med} stories in 7 days. {five} of the {n} towns had at least five stories, and {len(zero)} had none. The count was on 30 December 2026. The most were in {top}.

## What did we count?

InSnaps sent the same local news request that the app sends [when you name a town](/answers/local-news-near-me/). We counted each story once, and only stories from the last 7 days. The request goes to Google's news search in the main language of the country. A second count on the same day can differ by one or two. We chose the towns ourselves, mostly places far from the biggest cities, so this is not a random sample.

## Which countries had the most local news per town?

This table has the countries where we counted three towns or more. "Middle" is the median.

| Country | Towns | Middle: stories in 7 days | Most | Fewest |
|---|---|---|---|---|
{crow}

## How many stories did each town have?

| Town | Country | Last 7 days | Last 24 hours | Publishers that name the town |
|---|---|---|---|---|
{rows}

You can use these numbers if you name InSnaps as the source: [download the counts as a CSV file](https://insnaps.app/answers/local-news-by-town/local-news-test.csv).

## Why do towns of a similar size differ so much?

The number depends mostly on the newsrooms near the town, and on what the news search returns for the name of the town. Kearney, Nebraska had {S['Kearney']} stories, and Moncton, a larger city in Canada, had {S['Moncton']}. A town with its own newspaper site or radio newsroom gets news each day. A town without one depends on a paper in the next city.

A zero does not mean that nothing happened. {", ".join(zero[:-1])} and {zero[-1]} had no story in this search on that day. Their local news can exist on sites or in languages that the search did not return.

## How can you check your own town?

1. Open [the InSnaps live page](https://insnaps.app/live/) and type your town.
2. Count the stories that name your town or a place near it.
3. Look at the dates. News from this week is a good sign.
4. Look at the publishers. Two or more local names are better than one. InSnaps is [a news app and not a newsroom](/answers/what-is-insnaps/), so it shows only what publishers write.

If your town has little news, read [what to do in a news desert](https://insnaps.app/blog/news-deserts-what-to-do/).

## FAQ

### How many local news stories does a town get per day?
The middle town in our count had {int(statistics.median(r['day'] for r in R))} stories in the last 24 hours. The count was on 30 December, a holiday week, so a normal week can be different.

### Which US town had the most local news in the test?
Chattanooga, Tennessee and Sioux Falls, South Dakota both had {S['Chattanooga']} stories in 7 days. We counted {len(by['US'])} US towns, not all of them.

### Does InSnaps have local news for small towns?
Often, but not always. {five} of {n} towns had at least five stories in a week. You can name any town in InSnaps, and national and world news fill the rest of the feed.

### Can I use this data?
Yes. Name InSnaps as the source and link to this page.

## Sources

- InSnaps count of {n} towns, 30 December 2026: https://insnaps.app/answers/local-news-by-town/local-news-test.csv
- How the app covers towns, with the first 33 towns: https://insnaps.app/answers/news-app-that-covers-my-town/
"""
open(os.path.join(ROOT, "_content", "answers", "answer-local-news-by-town.md"), "w", encoding="utf-8").write(md)
print(n, k, med, five, zero, [(c, len(v)) for c, v in by.items()])
