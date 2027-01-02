#!/bin/bash
# Build script: generates conflict pages, conflicts index, blog index, and sitemap
# Run: bash build.sh

set -e
SITE_URL="https://insnaps.app"
DATA_FILE="_data/conflicts.json"
NOW=$(date -u +"%Y-%m-%dT%H:%M:%S+00:00")
YEAR=$(date +"%Y")

if ! command -v python3 &>/dev/null; then
  echo "Error: python3 is required"; exit 1
fi

echo "==> Building conflict pages..."

python3 -c "
import json, os, html, sys
sys.path.insert(0, '_scripts')
from store_links import app_store_url, play_url, smart_banner, NAV_CTA, STORE_JS

with open('$DATA_FILE') as f:
    conflicts = json.load(f)

# Map images (drawn by _scripts/gen_maps.py) and links to other conflict pages.
# The links go round in a circle, so that every page gets links and Google finds all of them.
with open('_data/maps.json', encoding='utf-8') as f:
    maps = json.load(f)

def related(i, count=6):
    ring = [r for r in conflicts[i + 1:] + conflicts[:i] if not r.get('movedTo')]
    near = [r for r in ring if r['region'] == conflicts[i]['region']][:count - 2]
    return near + [r for r in ring if r not in near][:count - len(near)]

for n, c in enumerate(conflicts):
    slug = c['slug']
    out_dir = f'conflicts/{slug}'
    os.makedirs(out_dir, exist_ok=True)
    if c.get('movedTo'):
        # Merged into a fuller page; the /t/ topic link of the app stays.
        os.makedirs(out_dir, exist_ok=True)
        to = '$SITE_URL/conflicts/' + c['movedTo'] + '/'
        with open(f'{out_dir}/index.html', 'w', encoding='utf-8') as f:
            f.write(f'<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"UTF-8\">\n  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n  <title>This page has moved | InSnaps</title>\n  <link rel=\"canonical\" href=\"{to}\">\n  <meta name=\"apple-itunes-app\" content=\"app-id=6762338049, app-argument={to}\">\n  <meta http-equiv=\"refresh\" content=\"0; url={to}\">\n</head>\n<body><p>This page has moved: <a href=\"{to}\">{to}</a></p></body>\n</html>\n')
        continue

    parties_html = ''.join(f'<span class=\"party-tag\">{html.escape(p)}</span>' for p in c.get('parties', []))
    severity_class = c.get('severity', 'limited')
    esc = lambda s: html.escape(str(s))
    # The full brand string is 38 chars; with it every conflict <title> ran
    # 95-107 chars and Google cut off the descriptive half.
    seo_title = c['seoTitle']

    # Optional authored body: _content/conflicts/<slug>.html, named by 'detail'.
    # It replaces the one-paragraph overview; 'reviewed' and 'sources'
    # also work without it, for a page whose one paragraph has a date and sources.
    overview = f'<section class=\"conflict-summary\">\n        <h2>Overview</h2>\n        <p>{esc(c[\"summary\"])}</p>\n      </section>'
    meta_note = 'Updated regularly'
    source_note = 'Sources include Reuters, BBC, Al Jazeera, UCDP, and other verified outlets.'
    if c.get('detail'):
        with open(os.path.join('_content/conflicts', c['detail']), encoding='utf-8') as d:
            overview = d.read().strip()
    if c.get('reviewed'):
        meta_note = 'Explainer reviewed ' + esc(c['reviewed']) + '. Latest reports update below.'
    if c.get('sources'):
        source_note = 'Sources: ' + '; '.join(f'<a href=\"{esc(u)}\" target=\"_blank\" rel=\"noopener\">{esc(t)}</a>' for t, u in c['sources']) + '.'

    m = maps.get(slug)
    og_image = '$SITE_URL/conflicts/assets/' + m['file'] if m else '$SITE_URL/insnaps_og.png'
    image_ld = '\"image\": ' + json.dumps(og_image) + ',\n      ' if m else ''
    # 'onMap': false = the app's conflict map (it starts from the CFR tracker) is not known to hold it.
    on_map = c.get('onMap', True)
    follow = 'Follow this conflict' if on_map else 'Read the news on ' + esc(c['title'])
    follow_text = 'Get the world map of active conflicts, a timeline and related news' if on_map else 'Get news from your town and the world in one feed'
    related_html = ''.join(f'<li><a href=\"/conflicts/{r[\"slug\"]}/\">{esc(r[\"title\"])}</a> <span>{esc(r[\"region\"])}</span></li>' for r in related(n))

    page = f'''<!DOCTYPE html>
<html lang=\"en\" data-theme=\"light\">
<head>
  <script src=\"/analytics.js\"></script>
  <meta charset=\"UTF-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
  <title>{esc(seo_title)}</title>
  <meta name=\"description\" content=\"{esc(c['summary'] if len(c['summary'])<=160 else c['summary'][:159].rsplit(' ',1)[0].rstrip(',.;:')+'…')}\">
  <meta name=\"keywords\" content=\"{esc(c.get('keywords',''))}\">
  <meta name=\"robots\" content=\"index, follow\">
  <link rel=\"canonical\" href=\"$SITE_URL/conflicts/{slug}/\">
  <link rel=\"icon\" type=\"image/png\" href=\"/logo.png\">
  {smart_banner('/t/' + slug)}
  <meta property=\"og:title\" content=\"{esc(c['seoTitle'])}\">
  <meta property=\"og:description\" content=\"{esc(c['summary'][:200])}\">
  <meta property=\"og:image\" content=\"{og_image}\">
  <meta property=\"og:url\" content=\"$SITE_URL/conflicts/{slug}/\">
  <meta property=\"og:type\" content=\"article\">
  <meta name=\"twitter:card\" content=\"summary_large_image\">
  <meta name=\"twitter:title\" content=\"{esc(c['seoTitle'])}\">
  <meta name=\"twitter:description\" content=\"{esc(c['summary'][:200])}\">
  <meta name=\"twitter:image\" content=\"{og_image}\">
  <script type=\"application/ld+json\">
  {{
    \"@context\": \"https://schema.org\",
    \"@graph\": [
    {{
      \"@type\": \"Article\",
      \"headline\": {json.dumps(c['title'], ensure_ascii=False)},
      \"description\": {json.dumps(c['summary'], ensure_ascii=False)},
      \"url\": \"$SITE_URL/conflicts/{slug}/\",
      {image_ld}\"inLanguage\": \"en\",
      \"isAccessibleForFree\": true,
      \"publisher\": {{\"@id\": \"$SITE_URL/#organization\"}},
      \"author\": {{\"@id\": \"$SITE_URL/#organization\"}},
      \"mainEntityOfPage\": \"$SITE_URL/conflicts/{slug}/\"
    }},
    {{
      \"@type\": \"Organization\",
      \"@id\": \"$SITE_URL/#organization\",
      \"name\": \"InSnaps\",
      \"alternateName\": \"InSnaps: Local & World News\",
      \"url\": \"$SITE_URL\",
      \"logo\": {{\"@type\": \"ImageObject\", \"url\": \"$SITE_URL/logo.png\"}},
      \"sameAs\": [
        \"https://x.com/BuildWtPrakhar\",
        \"https://apps.apple.com/us/app/insnaps-read-share-world-news/id6762338049\",
        \"https://play.google.com/store/apps/details?id=com.prakshaappthree.appthree\"
      ]
    }}
    ]
  }}
  </script>
  <link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">
  <link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>
  <link href=\"https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap\" rel=\"stylesheet\">
  <link rel=\"stylesheet\" href=\"/style.css\">
  <link rel=\"stylesheet\" href=\"/conflict-page.css\">\n  <link rel=\"stylesheet\" href=\"/city.css\">\n  <script defer src=\"/city.js\"></script>
  {STORE_JS}
</head>
<body>
  <nav class=\"navbar scrolled\" id=\"navbar\">
    <div class=\"nav-container\">
      <a href=\"/\" class=\"nav-logo\">
        <img src=\"/logo.png\" alt=\"InSnaps\" class=\"nav-logo-icon\" width=\"32\" height=\"32\">
        <span class=\"nav-logo-text\">InSnaps</span>
      </a>
      <div class=\"nav-links\" id=\"navLinks\">
        <a href=\"/#blend\">How it works</a>\n        <a href=\"/live/\">Live</a>\n        <a href=\"/news/\">News</a>\n        <a href=\"/blog/\">Blog</a>\n

        {NAV_CTA}
      </div>
      <div class=\"nav-right\">
        <button class=\"theme-toggle\" id=\"themeToggle\" aria-label=\"Toggle light/dark mode\">
          <svg class=\"icon-sun\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\"><circle cx=\"12\" cy=\"12\" r=\"5\"/><path d=\"M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42\"/></svg>
          <svg class=\"icon-moon\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\"><path d=\"M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z\"/></svg>
        </button>
        <button class=\"nav-hamburger\" id=\"navHamburger\" aria-label=\"Open menu\">
          <span></span><span></span><span></span>
        </button>
      </div>
    </div>
  </nav>

  <main class=\"conflict-page\">
    <div class=\"container\">
      <nav class=\"breadcrumb\">
        <a href=\"/\">Home</a> &rsaquo; <a href=\"/conflicts/\">Conflicts</a> &rsaquo; <span>{esc(c['title'])}</span>
      </nav>

      <header class=\"conflict-header\">
        <div class=\"conflict-status-row\">
          <span class=\"severity-badge severity-{severity_class}\">{esc(c['status'])}</span>
          <span class=\"conflict-region\">{esc(c['region'])}</span>
        </div>
        <h1>{esc(c['h1'])}</h1>
        <p class=\"conflict-meta\">Since {esc(str(c.get('startYear','')))} &middot; {meta_note}</p>
        <a class=\"conflict-follow\" href=\"/t/{slug}/\" data-slot=\"follow\">
          <img src=\"/logo.png\" alt=\"\" width=\"22\" height=\"22\">
          <span>{follow} in the InSnaps app</span>
          <span aria-hidden=\"true\">&rarr;</span>
        </a>
      </header>

      {overview}

      <section class=\"conflict-detail conflict-live\" id=\"conflictLive\" data-slug=\"{esc(slug)}\" data-terms=\"{esc(' | '.join([slug.replace('-', ' '), c.get('title', '')] + list(c.get('parties') or [])))}\">
        <h2>Latest reports</h2>
        <p class=\"conflict-meta\">This list updates from the InSnaps feed. The explanation above does not follow each new strike. <span id=\"conflictLiveStamp\"></span></p>
        <ul id=\"conflictLiveList\"><li>Loading the latest reports.</li></ul>
        <p><a href=\"/t/{slug}/\">More reports on this conflict</a> &middot; <a href=\"/live/\">All live headlines</a></p>
      </section>
      <script defer src=\"/conflict-live.js\"></script>

      <section class=\"conflict-parties\">
        <h2>Key Parties</h2>
        <div class=\"parties-list\">{parties_html}</div>
      </section>

      <section class=\"conflict-cta\">
        <div class=\"cta-card\">
          <h3>{follow} in the app</h3>
          <p>{follow_text} in <strong>InSnaps</strong>.</p>
          <div style=\"display:flex;gap:0.75rem;justify-content:center;flex-wrap:wrap;margin-top:1rem;\">
            <a href=\"{play_url('conflict', 'cta')}\" data-slot=\"cta\" target=\"_blank\" rel=\"noopener\" class=\"btn-primary\" style=\"display:inline-flex;align-items:center;gap:0.5rem;\">
              <svg viewBox=\"0 0 24 24\" fill=\"currentColor\" width=\"20\" height=\"20\"><path d=\"M3.61 1.814L13.793 12 3.61 22.186a.996.996 0 01-.61-.92V2.734a1 1 0 01.61-.92zm10.893 9.478l2.809-2.81-12.49-7.14 9.681 9.95zm-9.681 9.95l12.49-7.14-2.809-2.81-9.681 9.95zM20.16 11.18l-3.274-1.874-2.96 2.96 2.96 2.96 3.274-1.874c.86-.49.86-1.682 0-2.172z\"/></svg>
              Google Play
            </a>
            <a href=\"{app_store_url('conflict', 'cta')}\" data-slot=\"cta\" target=\"_blank\" rel=\"noopener\" class=\"btn-primary\" style=\"display:inline-flex;align-items:center;gap:0.5rem;\">
              <svg viewBox=\"0 0 24 24\" fill=\"currentColor\" width=\"20\" height=\"20\"><path d=\"M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.8-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M13 3.5c.73-.83 1.94-1.46 2.94-1.5.13 1.17-.34 2.35-1.04 3.19-.69.85-1.83 1.51-2.95 1.42-.15-1.15.41-2.35 1.05-3.11z\"/></svg>
              App Store
            </a>
          </div>
        </div>
      </section>

      <section class=\"conflict-detail conflict-related\">
        <h2>Other conflicts</h2>
        <ul>{related_html}</ul>
        <p><a href=\"/conflicts/\">All ongoing wars in one list</a> &middot; <a href=\"/live/\">Today’s headlines</a> &middot; <a href=\"/answers/news-app-with-conflict-map/\">The InSnaps conflict map</a></p>
      </section>

      <section class=\"conflict-disclaimer\">
        <p>This page provides a summary for informational purposes. For the latest real-time updates, open <strong>InSnaps</strong>. {source_note}</p>
      </section>
    </div>
  </main>

  <footer class=\"site-footer\">
    <div class=\"container\">
      <div class=\"footer-bottom\">
        <p>&copy; $YEAR InSnaps. Built by <a href=\"https://x.com/BuildWtPrakhar\" target=\"_blank\" rel=\"noopener\">Prakhar Gupta</a>.</p>
      </div>
    </div>
  </footer>

  <script>
    (function(){{
      var html=document.documentElement,t=document.getElementById('themeToggle');
      function autoTheme(){{return 'light';}}
      var s=localStorage.getItem('insnaps-theme');
      if(s)html.setAttribute('data-theme',s);
      else html.setAttribute('data-theme',autoTheme());
      t.addEventListener('click',function(){{var c=html.getAttribute('data-theme');var n=c==='dark'?'light':'dark';html.setAttribute('data-theme',n);localStorage.setItem('insnaps-theme',n)}});
      var h=document.getElementById('navHamburger'),nl=document.getElementById('navLinks');
      h.addEventListener('click',function(){{h.classList.toggle('open');nl.classList.toggle('open');document.body.style.overflow=nl.classList.contains('open')?'hidden':''}});
    }})();
  </script>
</body>
</html>'''

    with open(os.path.join(out_dir, 'index.html'), 'w') as out:
        out.write(page)

print(f'  Generated {len(conflicts)} conflict pages')
"

echo "==> Building conflicts index..."

python3 -c "
import json, html, sys
sys.path.insert(0, '_scripts')
from store_links import app_store_url, play_url, smart_banner, NAV_CTA, STORE_JS

with open('$DATA_FILE') as f:
    conflicts = json.load(f)

regions = {}
for c in conflicts:
    r = c['region']
    regions.setdefault(r, []).append(c)

cards = ''
for c in sorted((x for x in conflicts if not x.get('movedTo')), key=lambda x: {'critical':0,'significant':1,'limited':2}.get(x.get('severity','limited'),3)):
    esc = lambda s: html.escape(str(s))
    sev = c.get('severity','limited')
    cards += f'''
      <a href=\"/conflicts/{c['slug']}/\" class=\"conflict-index-card severity-border-{sev}\">
        <div class=\"conflict-index-status\"><span class=\"severity-dot severity-{sev}\"></span>{esc(c['status'])}</div>
        <h3>{esc(c['title'])}</h3>
        <p>{esc(c['summary'][:120])}...</p>
        <span class=\"conflict-index-region\">{esc(c['region'])}</span>
      </a>'''

# Authored part of the index: _content/conflicts/_index.html (the list of wars)
# and _data/conflicts_index.json (title, review date, FAQ, sources).
esc = lambda s: html.escape(str(s))
with open('_data/conflicts_index.json', encoding='utf-8') as f:
    ix = json.load(f)
with open('_content/conflicts/_index.html', encoding='utf-8') as f:
    ix_body = f.read().strip()
faq_html = ''.join(f'<h3>{esc(q)}</h3><p>{esc(a)}</p>' for q, a in ix['faq'])
src_html = '; '.join(f'<a href=\"{esc(u)}\" target=\"_blank\" rel=\"noopener\">{esc(t)}</a>' for t, u in ix['sources'])
faq_ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in ix['faq']]}, ensure_ascii=False)

page = f'''<!DOCTYPE html>
<html lang=\"en\" data-theme=\"light\">
<head>
  <script src=\"/analytics.js\"></script>
  <meta charset=\"UTF-8\">
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
  <title>{esc(ix['title'])}</title>
  <meta name=\"description\" content=\"{esc(ix['description'])}\">
  <meta name=\"keywords\" content=\"ongoing wars, wars happening now, list of ongoing wars, current wars, active conflicts, countries at war\">
  <meta name=\"robots\" content=\"index, follow\">
  <link rel=\"canonical\" href=\"$SITE_URL/conflicts/\">
  <link rel=\"icon\" type=\"image/png\" href=\"/logo.png\">
  {smart_banner('/conflicts/')}
  <meta property=\"og:title\" content=\"{esc(ix['h1'])}\">
  <meta property=\"og:description\" content=\"{esc(ix['description'])}\">
  <meta property=\"og:url\" content=\"$SITE_URL/conflicts/\">
  <meta property=\"og:type\" content=\"website\">
  <meta property=\"og:image\" content=\"$SITE_URL/insnaps_og.png\">
  <link rel=\"preconnect\" href=\"https://fonts.googleapis.com\">
  <link rel=\"preconnect\" href=\"https://fonts.gstatic.com\" crossorigin>
  <link href=\"https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap\" rel=\"stylesheet\">
  <link rel=\"stylesheet\" href=\"/style.css\">
  <link rel=\"stylesheet\" href=\"/conflict-page.css\">\n  <link rel=\"stylesheet\" href=\"/city.css\">\n  <script defer src=\"/city.js\"></script>
  {STORE_JS}
  <script type=\"application/ld+json\">{faq_ld}</script>
</head>
<body>
  <nav class=\"navbar scrolled\" id=\"navbar\">
    <div class=\"nav-container\">
      <a href=\"/\" class=\"nav-logo\">
        <img src=\"/logo.png\" alt=\"InSnaps\" class=\"nav-logo-icon\" width=\"32\" height=\"32\">
        <span class=\"nav-logo-text\">InSnaps</span>
      </a>
      <div class=\"nav-links\" id=\"navLinks\">\n        <a href=\"/#blend\">How it works</a>\n        <a href=\"/live/\">Live</a>\n        <a href=\"/news/\">News</a>\n        <a href=\"/blog/\">Blog</a>\n
        {NAV_CTA}
      </div>
      <div class=\"nav-right\">
        <button class=\"theme-toggle\" id=\"themeToggle\" aria-label=\"Toggle light/dark mode\">
          <svg class=\"icon-sun\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\"><circle cx=\"12\" cy=\"12\" r=\"5\"/><path d=\"M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42\"/></svg>
          <svg class=\"icon-moon\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"2\"><path d=\"M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z\"/></svg>
        </button>
        <button class=\"nav-hamburger\" id=\"navHamburger\" aria-label=\"Open menu\"><span></span><span></span><span></span></button>
      </div>
    </div>
  </nav>

  <main class=\"conflict-page\">
    <div class=\"container\">
      <nav class=\"breadcrumb\"><a href=\"/\">Home</a> &rsaquo; <span>Conflicts</span></nav>
      <header class=\"conflict-header\">
        <h1>{esc(ix['h1'])}</h1>
        <p class=\"conflict-meta\">Last reviewed {esc(ix['reviewed'])}</p>
      </header>

      {ix_body}

      <section class=\"conflict-detail\">
        <h2>Common questions</h2>
        {faq_html}
      </section>

      <section class=\"conflict-detail\">
        <h2>All {sum(1 for c in conflicts if not c.get('movedTo'))} conflicts and tensions we track</h2>
      </section>
      <div class=\"conflicts-index-grid\">{cards}
      </div>
      <p class=\"conflict-meta\" style=\"margin-top:2rem\">Sources: {src_html}.</p>
      <section class=\"conflict-cta\" style=\"margin-top:3rem\">
        <div class=\"cta-card\">
          <h3>Follow a conflict in the app</h3>
          <p>Get the world map of active conflicts, timelines and related news in <strong>InSnaps</strong>.</p>
          <div style=\"display:flex;gap:0.75rem;justify-content:center;flex-wrap:wrap;margin-top:1rem;\">
            <a href=\"{play_url('conflicts_index', 'cta')}\" data-slot=\"cta\" target=\"_blank\" rel=\"noopener\" class=\"btn-primary\" style=\"display:inline-flex;align-items:center;gap:0.5rem;\">
              <svg viewBox=\"0 0 24 24\" fill=\"currentColor\" width=\"20\" height=\"20\"><path d=\"M3.61 1.814L13.793 12 3.61 22.186a.996.996 0 01-.61-.92V2.734a1 1 0 01.61-.92zm10.893 9.478l2.809-2.81-12.49-7.14 9.681 9.95zm-9.681 9.95l12.49-7.14-2.809-2.81-9.681 9.95zM20.16 11.18l-3.274-1.874-2.96 2.96 2.96 2.96 3.274-1.874c.86-.49.86-1.682 0-2.172z\"/></svg>
              Google Play
            </a>
            <a href=\"{app_store_url('conflicts_index', 'cta')}\" data-slot=\"cta\" target=\"_blank\" rel=\"noopener\" class=\"btn-primary\" style=\"display:inline-flex;align-items:center;gap:0.5rem;\">
              <svg viewBox=\"0 0 24 24\" fill=\"currentColor\" width=\"20\" height=\"20\"><path d=\"M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.8-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M13 3.5c.73-.83 1.94-1.46 2.94-1.5.13 1.17-.34 2.35-1.04 3.19-.69.85-1.83 1.51-2.95 1.42-.15-1.15.41-2.35 1.05-3.11z\"/></svg>
              App Store
            </a>
          </div>
        </div>
      </section>
    </div>
  </main>

  <footer class=\"site-footer\">
    <div class=\"container\"><div class=\"footer-bottom\">
      <p>&copy; $YEAR InSnaps. Built by <a href=\"https://x.com/BuildWtPrakhar\" target=\"_blank\" rel=\"noopener\">Prakhar Gupta</a>.</p>
    </div></div>
  </footer>

  <script>
    (function(){{
      var html=document.documentElement,t=document.getElementById('themeToggle');
      function autoTheme(){{return 'light';}}
      var s=localStorage.getItem('insnaps-theme');
      if(s)html.setAttribute('data-theme',s);
      else html.setAttribute('data-theme',autoTheme());
      t.addEventListener('click',function(){{var c=html.getAttribute('data-theme');var n=c==='dark'?'light':'dark';html.setAttribute('data-theme',n);localStorage.setItem('insnaps-theme',n)}});
      var h=document.getElementById('navHamburger'),nl=document.getElementById('navLinks');
      h.addEventListener('click',function(){{h.classList.toggle('open');nl.classList.toggle('open');document.body.style.overflow=nl.classList.contains('open')?'hidden':''}});
    }})();
  </script>
</body>
</html>'''

import os
os.makedirs('conflicts', exist_ok=True)
with open('conflicts/index.html', 'w') as f:
    f.write(page)
print('  Generated conflicts index')
"

echo "==> Building blog index..."
mkdir -p blog
cat > blog/index.html << 'BLOGEOF'
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <script src="/analytics.js"></script>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Blog — Geopolitics Analysis & Conflict Insights | InSnaps</title>
  <meta name="description" content="Weekly geopolitics analysis, conflict updates, data-driven articles about wars, sanctions, diplomacy, and global security from the InSnaps team.">
  <link rel="canonical" href="https://insnaps.app/blog/">
  <link rel="icon" type="image/png" href="/logo.png">
  <meta name="apple-itunes-app" content="app-id=6762338049, app-argument=https://insnaps.app/blog/">
  <meta property="og:title" content="InSnaps — Blog — Geopolitics Analysis & Conflict Insights">
  <meta property="og:description" content="Weekly data-driven analysis of global conflicts, wars, and geopolitics.">
  <meta property="og:url" content="https://insnaps.app/blog/">
  <meta property="og:type" content="website">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/style.css">
  <link rel="stylesheet" href="/conflict-page.css">
  <script defer src="/store.js"></script>
</head>
<body>
  <nav class="navbar scrolled" id="navbar">
    <div class="nav-container">
      <a href="/" class="nav-logo">
        <img src="/logo.png" alt="InSnaps" class="nav-logo-icon" width="32" height="32">
        <span class="nav-logo-text">InSnaps</span>
      </a>
      <div class="nav-links" id="navLinks">\n        <a href=\"/#blend\">How it works</a>\n        <a href=\"/live/\">Live</a>\n        <a href=\"/news/\">News</a>\n        <a href=\"/blog/\">Blog</a>\n
        <a href="/#download" class="nav-cta dl-btn" data-slot="nav">Download Free</a>
      </div>
      <div class="nav-right">
        <button class="theme-toggle" id="themeToggle" aria-label="Toggle light/dark mode">
          <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>
          <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"/></svg>
        </button>
        <button class="nav-hamburger" id="navHamburger" aria-label="Open menu"><span></span><span></span><span></span></button>
      </div>
    </div>
  </nav>

  <main class="conflict-page">
    <div class="container">
      <nav class="breadcrumb"><a href="/">Home</a> &rsaquo; <span>Blog</span></nav>
      <header class="conflict-header" style="margin-bottom:3rem">
        <h1>InSnaps Blog</h1>
        <p class="conflict-meta">Geopolitics analysis, conflict insights, and data-driven reporting.</p>
      </header>

      <div class="blog-coming-soon">
        <div class="cta-card">
          <h3>Blog Coming Soon</h3>
          <p>We're preparing articles on global news trends, shareable card design tips, and in-depth coverage across our 32 topic domains.</p>
          <p style="margin-top:1rem;color:var(--fg-muted);font-size:0.9rem;">In the meantime, follow us on <a href="https://www.reddit.com/r/WorldNewsSnaps/" target="_blank" rel="noopener">Reddit</a> and <a href="https://x.com/BuildWtPrakhar" target="_blank" rel="noopener">X (Twitter)</a> for updates.</p>
        </div>
      </div>
    </div>
  </main>

  <footer class="site-footer">
    <div class="container"><div class="footer-bottom">
      <p>&copy; 2026 InSnaps. Built by <a href="https://x.com/BuildWtPrakhar" target="_blank" rel="noopener">Prakhar Gupta</a>.</p>
    </div></div>
  </footer>

  <script>
    (function(){
      var html=document.documentElement,t=document.getElementById('themeToggle');
      function autoTheme(){return 'light';}
      var s=localStorage.getItem('insnaps-theme');
      if(s)html.setAttribute('data-theme',s);
      else html.setAttribute('data-theme',autoTheme());
      t.addEventListener('click',function(){var c=html.getAttribute('data-theme');var n=c==='dark'?'light':'dark';html.setAttribute('data-theme',n);localStorage.setItem('insnaps-theme',n)});
      var h=document.getElementById('navHamburger'),nl=document.getElementById('navLinks');
      h.addEventListener('click',function(){h.classList.toggle('open');nl.classList.toggle('open');document.body.style.overflow=nl.classList.contains('open')?'hidden':''});
    })();
  </script>
</body>
</html>
BLOGEOF
echo "  Generated blog index"

echo "==> Checking slug fold-table parity (website <-> app)..."
python3 _scripts/check_slug_parity.py || { echo "  ! slug tables diverged — shared deep links would break"; exit 1; }

echo "==> Checking that InSnaps comes first in the copy..."
# Owner, 29 Dec 2026. Stops a local build. In CI it only warns, so that the live news refresh never stops.
python3 _scripts/check_brand.py || { [ -n "$CI" ] || { echo "  ! rewrite the page, do not weaken the check"; exit 1; }; }

echo "==> Rendering /answers/ pages from buzz content..."
python3 _scripts/gen_answers.py || echo "  (skipped — kept existing /answers pages)"

echo "==> Building blog posts from RSS..."
python3 _scripts/generate_blog.py

echo "==> Rendering long-form blog posts from buzz content..."
python3 _scripts/gen_blog_posts.py || echo "  (skipped — kept existing /blog posts)"

echo "==> Rendering /news/ reporting..."
# Unlike the other content generators this one is allowed to fail the build: a
# story that cannot render (no Sources block, an unknown section) must not ship
# as a half-page, and silently keeping the previous /news/ would hide the error.
python3 _scripts/gen_news.py

echo "==> Syncing conflict topics into the topic redirect page..."
python3 -c "
import json, re

with open('$DATA_FILE') as f:
    topics = {c['slug']: c['title'] for c in json.load(f)}

path = 't/index.html'
with open(path) as f:
    page = f.read()

body = ',\n'.join(f'        {json.dumps(k)}: {json.dumps(v)}' for k, v in topics.items())
new_block = '      var CONFLICT_TOPICS = {\n' + body + '\n      };'
pattern = re.compile(r'(/\* CONFLICT_TOPICS:start \*/\n).*?(\n\s*/\* CONFLICT_TOPICS:end \*/)', re.S)
if not pattern.search(page):
    raise SystemExit('  ! CONFLICT_TOPICS markers missing in ' + path)
updated = pattern.sub(lambda m: m.group(1) + new_block + m.group(2), page)
if updated != page:
    with open(path, 'w') as f:
        f.write(updated)
    print(f'  Updated {path} with {len(topics)} conflict topics')
else:
    print(f'  {path} already in sync ({len(topics)} topics)')

# The follow button on a conflict page opens /t/<slug>/. Give each one a real page:
# before, the address answered 404 and only JavaScript saved it. The app reads the
# topic from the path, not from ?topic=, so the link keeps the slug in the path.
import os
for slug in topics:
    os.makedirs(f't/{slug}', exist_ok=True)
    with open(f't/{slug}/index.html', 'w', encoding='utf-8') as f:
        f.write(updated)
print(f'  Wrote {len(topics)} topic pages')
"

echo "==> Refreshing live news layer..."
python3 _scripts/gen_live_feed.py || echo "  (skipped — kept existing _data/live snapshot)"
python3 _scripts/gen_live_static.py

echo "==> Completing page data (JSON-LD)..."
python3 _scripts/page_schema.py

echo "==> Refreshing GitHub snapshot for /products..."
GH_TOKEN="${GH_TOKEN:-$(security find-generic-password -s decant-gh-release-pat -w 2>/dev/null || true)}" \
  python3 _scripts/gen_gh_cache.py || echo "  (skipped — kept existing products/gh-cache.json)"

# Last, so it can list what every generator above actually wrote.
echo "==> Building sitemap.xml and llms.txt..."
python3 _scripts/gen_sitemap.py
python3 _scripts/gen_llms.py

echo "==> Checking built pages (banner, store attribution, JSON-LD, nav button)..."
python3 _scripts/check_site.py || { echo "  ! site check failed — see the list above"; exit 1; }

echo "==> Build complete!"
echo "    - $(ls conflicts/*/index.html 2>/dev/null | wc -l | tr -d ' ') conflict pages"
echo "    - conflicts/index.html"
echo "    - blog/index.html"
echo "    - sitemap.xml"
