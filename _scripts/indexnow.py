#!/usr/bin/env python3
"""Tell Bing (and every IndexNow engine: Yandex, Seznam, Naver) which pages changed.

IndexNow: https://www.indexnow.org/documentation
The key is public on purpose: the engines check that https://insnaps.app/<key>.txt
holds the same string, which proves we own the site. It is not a secret.

Usage (repo root):
  python3 _scripts/indexnow.py --all                 # every URL in sitemap.xml
  python3 _scripts/indexnow.py --git-range A..B      # only pages changed between two commits
  python3 _scripts/indexnow.py URL [URL ...]         # these URLs

Only URLs that are in sitemap.xml are sent, so drafts and private pages never leak.
A failed ping never fails the build: it prints the status and exits 0.
"""
import glob
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HOST = "insnaps.app"
SITE = "https://" + HOST
ENDPOINT = "https://api.indexnow.org/indexnow"


def key():
    keys = [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, "*.txt"))
            if re.fullmatch(r"[0-9a-f]{32}\.txt", os.path.basename(p))]
    if len(keys) != 1:
        sys.exit(f"indexnow: expected one <32-hex>.txt key file in the repo root, found {len(keys)}")
    return keys[0]


def sitemap_urls():
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
        return re.findall(r"<loc>([^<]+)</loc>", f.read())


def path_to_url(path):
    """blog/x/index.html -> https://insnaps.app/blog/x/ ; index.html -> /"""
    if not path.endswith(".html") or path.startswith(("t/", "a/")):   # /t/ and /a/ are noindex
        return None
    p = path[: -len("index.html")] if path.endswith("index.html") else path
    return SITE + "/" + p


def changed_urls(git_range):
    out = subprocess.run(["git", "diff", "--name-only", git_range], cwd=ROOT,
                         capture_output=True, text=True).stdout.split()
    return [u for u in (path_to_url(p) for p in out) if u]


def main(argv):
    allowed = set(sitemap_urls())
    if argv[:1] == ["--all"]:
        urls = sorted(allowed)
    elif argv[:1] == ["--git-range"] and len(argv) == 2:
        urls = sorted(set(changed_urls(argv[1])) & allowed)
    elif argv:
        urls = [u for u in argv if u in allowed]
    else:
        sys.exit(__doc__)
    if not urls:
        print("indexnow: nothing to submit")
        return
    k = key()
    body = json.dumps({"host": HOST, "key": k, "keyLocation": f"{SITE}/{k}.txt",
                       "urlList": urls[:10000]}).encode()
    req = urllib.request.Request(ENDPOINT, data=body,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"indexnow: HTTP {r.status} for {len(urls)} URL(s)")
    except urllib.error.HTTPError as e:
        print(f"indexnow: HTTP {e.code} {e.read()[:200]!r} for {len(urls)} URL(s)")
    except Exception as e:  # network trouble must not break a deploy
        print(f"indexnow: failed: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
