"""The paper illustration of each article: assets/art/<a|b>-<slug>.webp (page) and .jpg (share picture).

_data/art.json holds the text alternative of each picture. Pictures are made with an image model in one house style
(cut paper; cream, ink, teal, orange, navy; no text, logos, flags, borders or real people). a = answers, b = blog.
"""
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://insnaps.app"
W, H = 1200, 675
_P = os.path.join(ROOT, "_data", "art.json")
ALT = json.load(open(_P, encoding="utf-8")) if os.path.isfile(_P) else {}


def art(kind, slug):
    """{'webp','jpg','alt'} of a page, or None if the page has no picture on disk."""
    k = f"{kind}-{slug}"
    if k not in ALT or not all(os.path.isfile(os.path.join(ROOT, "assets", "art", k + x)) for x in (".webp", ".jpg")):
        return None
    return {"webp": f"/assets/art/{k}.webp", "jpg": f"{SITE}/assets/art/{k}.jpg", "alt": ALT[k]}


def thumb(kind, slug):
    """The small picture for a list row, or None."""
    p = f"/assets/art/s/{kind}-{slug}.webp"
    return p if os.path.isfile(os.path.join(ROOT, p[1:])) else None


def ld_image(a):
    return {"@type": "ImageObject", "url": a["jpg"], "width": W, "height": H, "caption": a["alt"],
            "creditText": "InSnaps, illustration made with AI"}


def figure(a):
    return (f'<figure class="ans-art"><img src="{a["webp"]}" alt="{html.escape(a["alt"], quote=True)}" width="{W}" height="{H}" '
            'loading="lazy" decoding="async"></figure>')


def after_short_answer(body, a):
    """Puts the picture below the first paragraph (the short answer), so that the answer stays first."""
    i = body.find("</p>")
    return body if i < 0 else body[:i + 4] + "\n" + figure(a) + body[i + 4:]
