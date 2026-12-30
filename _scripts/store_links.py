"""Store links, attribution and the Smart App Banner — one source for every generator.

store.js carries the same rules for the browser. Keep the two in step:

  App Store   <base>?ct=<page_type>_<slot>&mt=8[&pt=<provider token>]
  Google Play <base>&referrer=utm_source%3Dinsnaps.app%26utm_medium%3D<page_type>%26utm_campaign%3D<slot>

`page_type` is derived from the URL path (page_type_for) so a static href and
the runtime helper report the same value. `slot` names the place on the page
(nav, hero, cta, footer, body, ...).

_scripts/check_site.py fails the build when a built page carries an untagged
store link, so a new template that forgets this helper is caught.
"""
import re

SITE_URL = "https://insnaps.app"
APP_ID = "6762338049"
PLAY_ID = "com.prakshaappthree.appthree"

APP_STORE_BASE = "https://apps.apple.com/us/app/insnaps-read-share-world-news/id" + APP_ID
PLAY_BASE = "https://play.google.com/store/apps/details?id=" + PLAY_ID

# App Store Connect › App Analytics › Campaigns shows the provider token.
# TODO: paste it here (and in store.js) to get campaign data in App Analytics.
APP_STORE_PT = ""

# Plain base URLs — for JSON-LD sameAs/downloadUrl, which name the app, not a click.
APP_STORE = APP_STORE_BASE
PLAY_STORE = PLAY_BASE

_SAFE = re.compile(r"[^a-z0-9_]+")


def _token(s):
    return _SAFE.sub("_", str(s or "").lower()).strip("_") or "other"


def page_type_for(path):
    """Map a site path ('/conflicts/yemen-war/') to an attribution page type."""
    segs = [s for s in (path or "/").split("/") if s and not s.endswith(".html")]
    if not segs:
        return "home"
    first = segs[0]
    leaf = len(segs) > 1
    table = {
        "conflicts": ("conflict", "conflicts_index"),
        "blog": ("blog", "blog_index"),
        "answers": ("answer", "answers_index"),
        "news": ("news", "news_index"),
    }
    if first in table:
        return table[first][0] if leaf else table[first][1]
    named = {"live": "live", "pro": "pro", "support": "support", "partner": "partner", "get": "get",
             "products": "products", "t": "topic", "a": "article", "privacy": "privacy"}
    return named.get(first, "other")


def app_store_url(page_type, slot):
    ct = "%s_%s" % (_token(page_type), _token(slot))
    url = "%s?ct=%s&mt=8" % (APP_STORE_BASE, ct[:40])
    if APP_STORE_PT:
        url += "&pt=" + APP_STORE_PT
    return url


def play_url(page_type, slot):
    return ("%s&referrer=utm_source%%3Dinsnaps.app%%26utm_medium%%3D%s%%26utm_campaign%%3D%s"
            % (PLAY_BASE, _token(page_type), _token(slot)))


def smart_banner(path_or_url):
    """<meta> for the iOS Smart App Banner. app-argument reaches the app on 'Open'."""
    arg = path_or_url if path_or_url.startswith("http") else SITE_URL + path_or_url
    return ('<meta name="apple-itunes-app" content="app-id=%s, app-argument=%s">'
            % (APP_ID, arg.replace('"', "%22")))


def get_line(page_type):
    """Both store links, high in every article: plain links, so people, search engines and AI readers all get them."""
    return ('<p class="get-line"><strong>Get InSnaps, free to start:</strong> '
            '<a href="%s" class="get-btn" data-slot="top">App Store for iPhone, iPad and Mac</a> '
            '<a href="%s" class="get-btn" data-slot="top">Google Play for Android</a></p>'
            % (app_store_url(page_type, "top"), play_url(page_type, "top")))


def after_first_paragraph(body, block):
    i = body.find("</p>")
    return body if i < 0 else body[:i + 4] + "\n" + block + body[i + 4:]


# The nav button. No store in the href: store.js sends iOS/Mac to the App Store,
# Android to Play, and desktop to the download modal or /#download.
NAV_CTA = '<a href="/#download" class="nav-cta dl-btn" data-slot="nav">Download Free</a>'

STORE_JS = '<script defer src="/store.js"></script>'


# Any InSnaps store URL inside an attribute value. Stops at the closing quote.
_HREF_RE = re.compile(
    r'(href=)(["\'])(https://(?:apps\.apple\.com/[a-z]{2}/app/[a-z0-9-]+/id' + APP_ID +
    r'|play\.google\.com/store/apps/details\?id=' + re.escape(PLAY_ID) + r')[^"\']*)\2')


def _tagged(url):
    return "ct=" in url or "referrer=" in url


def tag_store_links(html_text, page_type, slot="body"):
    """Add attribution to untagged store hrefs in rendered markdown.

    Content vendored from buzz links to the stores directly; this makes those
    links report like the template's own buttons. Also folds the old App Store
    slug onto the canonical one and drops the hl=en_IN Play locale.
    """
    def fix(m):
        url = m.group(3).replace("&amp;", "&")
        if _tagged(url):
            return m.group(0)
        new = app_store_url(page_type, slot) if "apps.apple.com" in url else play_url(page_type, slot)
        return "%s%s%s%s" % (m.group(1), m.group(2), new, m.group(2))
    return _HREF_RE.sub(fix, html_text)


def normalize_app_store_slug(text):
    """Old listing slug -> canonical slug (plain-text citations included)."""
    return text.replace("apps.apple.com/us/app/insnaps-local-global-news/id" + APP_ID, APP_STORE_BASE[8:])
