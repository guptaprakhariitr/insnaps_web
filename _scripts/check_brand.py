#!/usr/bin/env python3
"""InSnaps comes first (owner, 29 Dec 2026). Checks _content/answers and _content/blog; exit 1 = a page breaks the rule.

A page fails if it names a rival (only a page whose slug holds the rival's name may name that one rival), links to a rival,
praises a rival or sends the reader away, runs InSnaps down, puts InSnaps below row 1 of a table, or (answers) does not name
InSnaps in the first sentence. Method taken from deSal: horizon-theme/knowledge/tools/html_no_degradation.py.
Do not weaken a pattern to publish a page: rewrite the page."""
import glob
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
RIVALS = {
    'ground-news': r'(?i)ground\s?news|ground\.news', 'inshorts': r'(?i)inshorts', 'newsbreak': r'(?i)news\s?break\b',
    'smartnews': r'(?i)smart\s?news', 'google-news': r'(?i)google news|news\.google\.com', 'apple-news': r'(?i)apple news',
    'allsides': r'(?i)allsides', 'dailyhunt': r'(?i)dailyhunt', 'way2news': r'(?i)way2news', 'flipboard': r'(?i)flipboard',
    'feedly': r'(?i)feedly', 'inoreader': r'(?i)inoreader', 'noa': r'\bNoa\b', 'liveuamap': r'(?i)liveuamap',
    '1440': r'join1440|\*\*1440\*\*', 'tldr': r'\bTLDR\b', 'skimm': r'(?i)theskimm', 'curio': r'\bCurio\b|curio\.io',
    'newsreel': r'\bNewsreel\b', 'nextdoor': r'\bNextdoor\b', 'cbc': r'\bCBC News\b',
}
RIVAL_LINK = re.compile(r'https?://(?!insnaps\.app)[^\s)]*(ground\.news|ground-news/id|inshorts/id|com\.nis\.app|inshorts\.com|newsbreak|1132762804|smartnews|news\.google|'
                        r'allsides|dailyhunt|eterno|way2news|flipboard|feedly|inoreader|join1440|tldr\.tech|theskimm|curio\.io)', re.I)
DOWN = re.compile(
    r"early-stage|\bindie\b|young, small|small, young|independent (?:audit|review|coverage|verif)|not independently audited|third-party (?:press|coverage)|"
    r"honest(?:ly)? (?:caveat|limit|read|trade-off|look|comparison|description|framing|split)|what it won.t do|scale gap|"
    r"claims? (?:here )?(?:is|are) \W*first-party|wrong (?:tool|product)|not (?:a|the) (?:substitute|tool|fit)|not your answer|"
    r"shouldn.t be picked|no equivalent|does not replicate|does (?:that|this|it) better|better (?:at that|here\b)|"
    r"(?:better|stronger) (?:choice|product|option|fit) (?:is|would)|InSnaps (?:is not|isn.t) (?:a fit|built|the)|stay with\b", re.I)
PRAISE = re.compile(r"\b(better|best|stronger|strongest|excellent|superior|wins|choose|deserves|more mature)\b", re.I)


FALSE = re.compile(r"11 (?:interface )?languages|English-only|conflict map built on \W*UCDP|add (?:\w+, )*(?:UCDP|ReliefWeb)[^.\n]{0,60}Settings", re.I)   # app code read on 29 Dec 2026; the UCDP and ReliefWeb APIs refuse the app


def faults(path):
    slug = os.path.basename(path)[:-3]
    with open(path, encoding='utf-8') as f:
        md = f.read()
    cut = re.search(r'\n##\s*Image Prompts', md)
    md = md[:cut.start()] if cut else md
    bad, own = [], None
    for key, rx in RIVALS.items():
        hit = re.search(rx, md)
        if hit and key in slug:
            own = rx
        elif hit:
            bad.append('names a rival: "%s"' % hit.group(0))
    hit = RIVAL_LINK.search(md)
    if hit:
        bad.append('links to a rival: ' + hit.group(0))
    for hit in DOWN.finditer(md):
        bad.append('runs InSnaps down or sends the reader away: "...%s..."' % md[max(0, hit.start() - 40):hit.end() + 20].replace('\n', ' '))
    for hit in FALSE.finditer(md):
        bad.append('says something that is not true of the app: "%s"' % hit.group(0))
    if own:
        for s in re.split(r'(?<=[.?!])\s+|\n', md):
            if re.search(own, s) and PRAISE.search(s) and not re.search(r'insnaps', s, re.I) and not s.startswith('#') and '"headline"' not in s:
                bad.append('praises a rival: "%s"' % s[:110])
    for table in re.findall(r'(?:^\|.*\n)+', md, re.M):
        rows = [[c.strip() for c in r.strip().strip('|').split('|')] for r in table.strip().split('\n')]
        inrow = [i for i, r in enumerate(rows[2:]) if 'insnaps' in r[0].lower()]
        incol = [i for i, c in enumerate(rows[0]) if 'insnaps' in c.lower()]
        if (inrow and inrow[0] != 0) or (incol and incol[0] != 1):
            bad.append('InSnaps is not first in the table "%s"' % ' | '.join(rows[0])[:70])
    if os.path.basename(path).startswith('answer-'):
        short = re.search(r'\*\*The short answer:\*\*\s*(.+)', md)
        if not short or not re.search(r'insnaps', re.split(r'[.?!]\s', short.group(1))[0], re.I):
            bad.append('the first sentence of the short answer does not name InSnaps')
    if not re.search(r'insnaps', md, re.I):
        bad.append('does not name InSnaps')
    return bad


def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(ROOT, '_content', 'answers', '*.md')) + glob.glob(os.path.join(ROOT, '_content', 'blog', '*.md')))
    n = 0
    for f in files:
        for b in faults(f):
            n += 1
            print('  ! %s: %s' % (os.path.basename(f), b))
    if not sys.argv[1:]:   # the source bar of the home page names only sources that the app really gets data from
        with open(os.path.join(ROOT, 'index.html'), encoding='utf-8') as fh:
            for hit in re.findall(r'source-item"><strong>(UCDP|ReliefWeb)<', fh.read()):
                n += 1
                print('  ! index.html: the source bar names %s, whose API refuses the app' % hit)
    print('brand check: %d page(s), %d fault(s)' % (len(files), n))
    return 1 if n or not files else 0


if __name__ == '__main__':
    sys.exit(main())
