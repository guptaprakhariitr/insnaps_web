#!/usr/bin/env python3
"""Light site checker: run by build.sh after every generator.

For every built .html page it checks:

  banner      the iOS Smart App Banner meta is present (app-id=6762338049)
  dead-meta   no dead <meta name="google-play-app"> (no browser reads it)
  store-link  every InSnaps store link carries attribution
              (App Store: ct=, Google Play: referrer=) and the App Store
              link uses the canonical listing slug
  ld+json     every application/ld+json block parses, and has @context at the
              top level (or on each node of a top-level list)
  nav-cta     the nav "Download Free" button is platform-aware: it has the
              dl-btn class and the page loads /store.js

It also checks that the /a/ and /t/ deep-link pages exist.

Store links are found as quoted URLs (href="..." or a JS string literal).
Plain-text citations in a Sources list are not links and are skipped, and
JSON-LD is skipped because sameAs/downloadUrl name the app, not a click.

Exit status is non-zero when any check fails. Python 3 standard library only.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
APP_ID = "6762338049"
CANONICAL_APPLE = "apps.apple.com/us/app/insnaps-read-share-world-news/id" + APP_ID

# Pages that are not InSnaps pages, or have no UI.
SKIP_DIRS = {".git", "node_modules", "_content", "_data", "_scripts", "docs", ".github", ".cursor"}
SKIP_PREFIXES = ("celebmonitor/",)   # a different app (CelebMonitor) on this domain
NO_BANNER = {"404.html"}            # the router: redirects before it renders

LD_RE = re.compile(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.S | re.I)
STORE_RE = re.compile(
    r'(["\'])(https://(?:apps\.apple\.com/[a-z]{2}/app/[a-z0-9-]+/id' + APP_ID +
    r'|play\.google\.com/store/apps/details\?id=com\.prakshaappthree\.appthree)[^"\']*)\1')
BANNER_RE = re.compile(r'<meta\s+name=["\']apple-itunes-app["\']\s+content=["\']app-id=' + APP_ID, re.I)
NAV_CTA_RE = re.compile(r'<a\b[^>]*class=["\'][^"\']*\bnav-cta\b[^"\']*["\'][^>]*>', re.I)


def built_pages():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for name in filenames:
            if not name.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, name), ROOT)
            if rel.startswith(SKIP_PREFIXES):
                continue
            yield rel


def check_page(rel, text):
    problems = []

    if rel not in NO_BANNER and not BANNER_RE.search(text):
        problems.append(("banner", "no apple-itunes-app meta"))

    if re.search(r'<meta\s+name=["\']google-play-app["\']', text, re.I):
        problems.append(("dead-meta", "google-play-app meta (dead, remove it)"))

    lds = LD_RE.findall(text)
    for i, block in enumerate(lds):
        try:
            data = json.loads(block)
        except ValueError as exc:
            problems.append(("ld+json", "block %d does not parse: %s" % (i + 1, exc)))
            continue
        nodes = data if isinstance(data, list) else [data]
        if not nodes or not all(isinstance(n, dict) and "@context" in n for n in nodes):
            problems.append(("ld+json", "block %d has no top-level @context" % (i + 1)))

    without_ld = LD_RE.sub("", text)
    for m in STORE_RE.finditer(without_ld):
        url = m.group(2).replace("&amp;", "&")
        if "apps.apple.com" in url:
            if "ct=" not in url:
                problems.append(("store-link", "App Store link without ct=: " + url[:90]))
            if CANONICAL_APPLE not in url:
                problems.append(("store-link", "old App Store slug: " + url[:90]))
        elif "referrer=" not in url:
            problems.append(("store-link", "Google Play link without referrer=: " + url[:90]))

    for tag in NAV_CTA_RE.findall(text):
        if not re.search(r'class=["\'][^"\']*\bdl-btn\b', tag):
            problems.append(("nav-cta", "nav button is not a dl-btn: " + tag[:90]))
    if (NAV_CTA_RE.search(text) or "dl-btn" in text) and "/store.js" not in text:
        problems.append(("nav-cta", "page has a download button but does not load /store.js"))

    return problems


def main():
    failures = {}
    pages = sorted(built_pages())
    for rel in pages:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            probs = check_page(rel, f.read())
        if probs:
            failures[rel] = probs

    # The follow button of each conflict page opens /t/<slug>/, which must be a real page.
    topic_pages = ["t/%s/index.html" % d for d in os.listdir(os.path.join(ROOT, "conflicts"))
                   if d != "assets" and os.path.isdir(os.path.join(ROOT, "conflicts", d))]
    for required in ["a/index.html", "t/index.html", "store.js"] + topic_pages:
        if not os.path.isfile(os.path.join(ROOT, required)):
            failures.setdefault(required, []).append(("missing", "required file is missing"))

    # Each answer and blog page belongs to one group; without a group it gets no links.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import groups
    if groups.main():
        failures.setdefault("_data/groups.json", []).append(("groups", "a page is in no group or in two"))

    counts = {}
    for probs in failures.values():
        for kind, _ in probs:
            counts[kind] = counts.get(kind, 0) + 1

    print("  checked %d pages" % len(pages))
    if not failures:
        print("  all checks passed (banner, dead-meta, store-link, ld+json, nav-cta, deep-link pages)")
        return 0
    for rel, probs in sorted(failures.items()):
        for kind, msg in probs:
            print("  ! %-28s [%s] %s" % (rel, kind, msg))
    print("  %d page(s) failed: %s" % (len(failures),
          ", ".join("%s=%d" % kv for kv in sorted(counts.items()))))
    return 1


if __name__ == "__main__":
    sys.exit(main())
