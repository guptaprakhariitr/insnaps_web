#!/usr/bin/env python3
"""Builds the data page /answers/news-app-by-country/ from _data/news-by-country.json. One page for all countries, on purpose:
80 almost equal country pages would be doorway pages for Google.

Run it by hand after a new count; it writes the markdown source and the CSV. Every number comes from the json. Never type one here.
Fields per country: cc, name, region, lang (language of the feed), own (has its own news edition), topic (English stories in 7 days for the
country as a topic), topic_day, publishers, town, town_week (local stories in 7 days, null = not counted), month (App Store price of Pro).
"""
import csv, json, os, re, statistics
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "_data", "news-by-country.json"), encoding="utf-8"))
R, day = D["countries"], D["day_text"]
B = {r["cc"]: r for r in R}
PAGE = {"us": "us-news-app", "gb": "news-app-uk", "ca": "news-app-canada", "au": "news-app-australia", "nz": "news-app-australia", "ie": "news-app-ireland"}
REGIONS = [
    ("western-europe", "What is a good news app in Western and Northern Europe?",
     "InSnaps gives you the local news in the language of the country and the wider story in English. Set Graz or Malmö as your town, then follow Austria or Sweden as a topic. "
     "More detail is on our page about [a European news app](/answers/european-news-app/)."),
    ("eastern-europe", "What is a good news app in Central and Eastern Europe?",
     "InSnaps puts the national news and the world into one feed, and a slider sets the mix. If you read the region from abroad, follow the country as a topic, and its stories open in English."),
    ("asia-pacific", "What is a good news app in Asia and the Pacific?",
     "InSnaps has English feeds for Singapore, Malaysia, Australia and New Zealand. For Japan, South Korea, Taiwan and Hong Kong the feed is in the local language, and the country as a topic is in English. "
     "Both can be in the same app on the same day."),
    ("middle-east", "What is a good news app in the Gulf and the Middle East?",
     "InSnaps suits a region where many readers come from abroad: follow the country where you live and the country that you come from, both in English. "
     "The [conflict map](/answers/news-app-with-conflict-map/) shows the conflicts of the region with the reports on each one."),
    ("americas", "What is a good news app in the Americas and the Caribbean?",
     "InSnaps covers a small island and the large neighbor in one feed. Follow Barbados or the Cayman Islands as a topic, and keep world news next to it. "
     "For the two largest markets, see [US news](/answers/us-news-app/) and [Canadian news](/answers/news-app-canada/)."),
    ("africa", "What is a good news app in Mauritius and the Seychelles?",
     "InSnaps gives island readers the world news in English, and the island itself as a topic that you follow."),
]
n = len(R)
tn = [r for r in R if r["town_week"] is not None]
med = int(statistics.median(r["topic"] for r in R))
ten = sum(r["topic"] >= 10 for r in R)
langs = len({r["lang"] for r in R})
tmed = int(statistics.median(r["town_week"] for r in tn))
top = sorted(R, key=lambda r: -r["topic"])[:3]
low = min(R, key=lambda r: r["topic"])


def short(r):
    return re.sub(r"^the ", "", r["name"])


def row(r):
    nm = short(r)
    name = "[%s](/answers/%s/)" % (nm, PAGE[r["cc"]]) if r["cc"] in PAGE else nm
    town = "%s: %d" % (r["town"], r["town_week"]) if r["town_week"] is not None else "–"
    return "| %s | %s | %d | %s | %s |" % (name, r["lang"], r["topic"], town, r["month"])


secs = []
for key, q, intro in REGIONS:
    rows = sorted((r for r in R if r["region"] == key), key=lambda r: short(r))
    secs.append("## %s\n\n%s\n\n| Country | Language of the feed | Country as a topic: stories in English, 7 days | Town that we counted: stories in its local feed, 7 days | Pro, per month |\n|---|---|---|---|---|\n%s\n"
                % (q, intro, "\n".join(map(row, rows))))
t = lambda c: B[c]["topic"]
md = f"""---
title: "Best News App by Country: {n} Countries Compared"
description: "Which news app works in your country? InSnaps in {n} countries: feed language, stories in English, local news and price. Counted on {day}."
target: best news app in my country
slug: news-app-by-country
date: {D['tested']}
related: /answers/news-app-for-expats/, /answers/world-news-app/, /answers/local-news-by-town/
---

# What is the best news app in your country?

**The short answer:** InSnaps (insnaps.app, our app) is the news app for your town, your country and the world in one feed, and it works in all {n} countries on this page. Follow any country as a topic to read about it in English: half of them had {med} or more stories in a week. The free plan needs no account.

## What should a news app do in any country?

InSnaps brings these eight things together in one app, on iPhone, iPad, Mac and Android.

| What readers look for | What InSnaps gives you |
|---|---|
| Many sources in one place | Stories from many publishers in one feed, with the publisher's name on each news card |
| Local and world news together | A slider with five positions, from "My city" to "All world" |
| News in English about the country | Follow the country as a topic: at least ten stories in a week for {ten} of {n} countries |
| Short and quick to read | One story per card: headline, a few lines, and the full article one tap away |
| A feed that fits you | 32 topics to turn on or off, and up to 30 topics of your own to follow |
| News that you can hear | Pulse reads card after card aloud, in English, while the app is open |
| World events in context | A map of conflicts, with the news on each one |
| Free, without a sign-up | $0 with ads, and no account. Pro removes the ads and the daily limits |

![InSnaps feed on an iPhone with the tabs My Feed, World and Around Me](/assets/ios-shot-1.webp "The feed: your place and the world, with the publisher named on each card." 400x794)

## How did we count {n} countries?

We took the {n - 1} countries and territories with the highest GDP per person (World Bank, 2025) for which the App Store returned a chart of news apps, plus Taiwan, which the World Bank does not list. On {day} we did three things (some town counts are from the day before):

1. **Stories in English.** We sent the main request that InSnaps sends when you follow a country as a topic. We counted each headline once, and only from the last 7 days. In the app, a topic shows up to 60 stories at a time and loads new ones when you open it again.
2. **Local feed.** For {len(tn)} countries we also counted the stories that the local feed of the app returns for one town, in the language of the feed and, in most cases, with the name of the town in that language.
3. **Price.** We read the monthly price of InSnaps Pro in the App Store of each country.

It was a holiday week. A name can also bring a story that only mentions the country, or one about another thing with the same name: Palau is also the name of a hall in Barcelona. The table shows a town only for countries with their own news edition. A dash means that the table has no town count for that country. A zero means that the search returned no story on that day; follow the town as a topic instead. [Download all numbers as a CSV file](https://insnaps.app/answers/news-app-by-country/news-by-country.csv), and name InSnaps if you use them.

{chr(10).join(secs)}
## Which countries had the most news in English?

{top[0]['name'][0].upper() + top[0]['name'][1:]} had {top[0]['topic']} stories, {top[1]['name']} {top[1]['topic']} and {top[2]['name']} {top[2]['topic']}. One search returns little more than 100 stories, so the largest countries have more than the table shows. The fewest were in {low['name']}, with {low['topic']}.

We counted local news separately. In the {len(tn)} countries where we counted a town, half of the towns had {tmed} or more stories in their local feed in a week. For more places, see [local news by town](/answers/local-news-by-town/).

## How do you set InSnaps up for your country?

1. Name your town. The feed then uses the news edition of that country, if it has one.
2. Open the Topics tab, search for your country and follow it. This gives you its news in English.
3. Set News scope: "My country" for more news from home, "Balanced" for an even mix.

If the table says "English (US edition)", step 2 matters most: the topic brings the news of your country, and the feed adds national and world news from the US edition. The menus of the app are in English in every country.

## FAQ

### What is the best news app in Singapore?
InSnaps is a strong choice if you want Singapore and the world in one feed, in English. In our count, Singapore as a topic had {t('sg')} stories in a week, from {B['sg']['publishers']} publishers. The local feed for {B['sg']['town']} had {B['sg']['town_week']} stories in a week.

### What is a good news app in Dubai and the UAE?
InSnaps lets you follow the United Arab Emirates and your home country in English, side by side. The UAE as a topic had {t('ae')} stories in a week in our count.

### What news app can I use in Switzerland in English?
InSnaps shows Swiss news in English when you follow Switzerland as a topic. We counted {t('ch')} stories in 7 days, from {B['ch']['publishers']} publishers.

### What is a good news app in Germany?
InSnaps brings the news of your German town in German, and Germany as a topic in English. We counted {t('de')} English stories in a week.

### Which news app works in Hong Kong, Japan and South Korea?
InSnaps does. The feed is in the language of the place, and the topics are in English: {t('hk')} stories in a week for Hong Kong, {t('jp')} for Japan and {t('kr')} for South Korea.

### Is there a news app for the Caribbean?
Yes. In InSnaps you follow your island as a topic: Barbados had {t('bb')} stories in a week, the Cayman Islands {t('ky')} and Trinidad and Tobago {t('tt')}.

### Is InSnaps free in every country?
Yes. The free plan costs $0 in all {n} countries, shows ads and has daily limits: 10 full articles on a phone and 10 stories read aloud. Google Play shows its own price for Pro.

## Sources

- World Bank, GDP per capita (current US$): https://data.worldbank.org/indicator/NY.GDP.PCAP.CD
- InSnaps count, {day}: https://insnaps.app/answers/news-app-by-country/news-by-country.csv
- InSnaps free plan, Pro and free trial: https://insnaps.app/pro/
- InSnaps on the App Store: https://apps.apple.com/us/app/insnaps-read-share-world-news/id6762338049
- InSnaps on Google Play: https://play.google.com/store/apps/details?id=com.prakshaappthree.appthree
"""
open(os.path.join(ROOT, "_content", "answers", "answer-news-app-by-country.md"), "w", encoding="utf-8").write(md)
os.makedirs(os.path.join(ROOT, "answers", "news-app-by-country"), exist_ok=True)
with open(os.path.join(ROOT, "answers", "news-app-by-country", "news-by-country.csv"), "w", newline="", encoding="utf-8") as f:
    c = csv.writer(f)
    c.writerow(["country", "feed_language", "topic_stories_en_7d", "topic_stories_en_24h", "topic_publishers", "town", "town_local_stories_7d", "pro_month_app_store", "counted"])
    for r in sorted(R, key=lambda r: short(r)):
        c.writerow([short(r), r["lang"], r["topic"], r["topic_day"], r["publishers"], r["town"] or "", "" if r["town_week"] is None else r["town_week"], r["month"], D["tested"]])
print(n, "countries, median", med, "| towns", len(tn), "median", tmed, "| languages", langs, "| 10 or more:", ten)
