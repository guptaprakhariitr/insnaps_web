#!/usr/bin/env python3
"""Draw the map images of the conflict pages from _data/maps.json.

People search for "war in yemen map"; a page with words only cannot answer that.
Each map shows the country outline and the towns that the page's own table names,
coloured by who holds them (or by what happened there). It never draws a front line:
we have no source that lets us draw one. Every map carries its date.

Outlines: Natural Earth 1:10m (public domain), clipped once into _data/geo/<slug>.json with
  /usr/bin/python3 _scripts/gen_maps.py clip <ne_10m_admin_0_countries.geojson>
Draw all maps (needs Pillow and Arial, so run it on the Mac and commit the images):
  /usr/bin/python3 _scripts/gen_maps.py
Do not add a map that shows a border of India: its official outline differs from Natural Earth.
"""
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "_data", "maps.json")
GEO = os.path.join(ROOT, "_data", "geo")
OUT = os.path.join(ROOT, "conflicts", "assets")
FONT = "/System/Library/Fonts/Supplemental/Arial%s.ttf"
S = 2                       # draw at twice the size, then scale down for smooth edges
W = 1200
SEA, LAND, FOCUS, LINE, INK, MUTED = "#dfe8ec", "#f3efe6", "#fffdf8", "#a79f8f", "#2a2723", "#6d675c"


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def clip(src):
    """Keep the polygons near each map, with points rounded to 0.01 degree."""
    world = load(src)["features"]
    os.makedirs(GEO, exist_ok=True)
    for slug, m in load(DATA).items():
        w, s, e, n = m["box"]
        out = []
        for f in world:
            g = f["geometry"]
            polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            for poly in polys:
                xs, ys = [p[0] for p in poly[0]], [p[1] for p in poly[0]]
                if max(xs) < w - 1 or min(xs) > e + 1 or max(ys) < s - 1 or min(ys) > n + 1:
                    continue
                ring = []
                for x, y in poly[0]:
                    q = [round(min(max(x, w - 3), e + 3), 2), round(min(max(y, s - 3), n + 3), 2)]
                    if not ring or ring[-1] != q:
                        ring.append(q)
                if len(ring) > 3:
                    out.append({"c": f["properties"]["ADMIN"], "r": ring})
        with open(os.path.join(GEO, slug + ".json"), "w", encoding="utf-8") as f:
            json.dump(out, f, separators=(",", ":"))
        print(f"  {slug}: {len(out)} outlines, {os.path.getsize(f.name) // 1024} KB")


def draw(slug, m):
    from PIL import Image, ImageDraw, ImageFont
    font = lambda size, bold=False: ImageFont.truetype(FONT % (" Bold" if bold else ""), size * S)
    w, s, e, n = m["box"]
    k = math.cos(math.radians((s + n) / 2))       # keep shapes true at this latitude
    head, foot = 104, 74 + 38 * len(m["legend"])
    mh = round(W * (n - s) / ((e - w) * k))
    H = head + mh + foot
    im = Image.new("RGB", (W * S, H * S), "#fbf9f4")
    mapim = Image.new("RGB", (W * S, mh * S), SEA)
    d = ImageDraw.Draw(mapim)
    xy = lambda x, y: ((x - w) / (e - w) * W * S, (n - y) / (n - s) * mh * S)
    shapes = load(os.path.join(GEO, slug + ".json"))
    focus_on = m["country"] if isinstance(m["country"], list) else [m["country"]]   # one country or a list
    for sh in sorted(shapes, key=lambda q: q["c"] in focus_on):
        pts = [xy(*p) for p in sh["r"]]
        focus = sh["c"] in focus_on
        d.polygon(pts, fill=FOCUS if focus else LAND)
        d.line(pts + pts[:1], fill="#6f6759" if focus else LINE, width=(3 if focus else 1) * S)
    # "disputed": areas that declared themselves independent. Same fill as the country, dashed line between them.
    own = {tuple(p) for sh in shapes if sh["c"] in focus_on for p in sh["r"]}
    for sh in [q for q in shapes if q["c"] in m.get("disputed", [])]:
        ring = sh["r"] + sh["r"][:1]
        d.polygon([xy(*p) for p in ring], fill=FOCUS)
        inner = []
        for a, b in zip(ring, ring[1:]):
            if tuple(a) in own and tuple(b) in own:
                inner.append((xy(*a), xy(*b)))
            else:
                d.line([xy(*a), xy(*b)], fill="#6f6759", width=3 * S)
        for a, b in inner:
            d.line([a, b], fill=FOCUS, width=6 * S)
        run = 0
        for (ax, ay), (bx, by) in inner:
            length = math.hypot(bx - ax, by - ay)
            for q in range(int(length)):
                if int(run / (12 * S)) % 2 == 0:
                    x, y = ax + (bx - ax) * q / length, ay + (by - ay) * q / length
                    d.ellipse([x - 1.5 * S, y - 1.5 * S, x + 1.5 * S, y + 1.5 * S], fill="#6f6759")
                run += 1
    for text, x, y in m.get("labels", []):
        d.text(xy(x, y), text, font=font(23), fill=MUTED, anchor="mm")
    for p in m["places"]:
        x, y = xy(p["lon"], p["lat"])
        r = 14 * S
        key = m["legend"][p["k"]]
        if "ring" in key[2:]:
            d.ellipse([x - r, y - r, x + r, y + r], fill="#ffffff", outline=key[0], width=5 * S)
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=key[0], outline="#ffffff", width=3 * S)
        dx, dy, a = {"r": (22, 0, "lm"), "l": (-22, 0, "rm"), "t": (0, -20, "mb"), "b": (0, 20, "mt")}[p.get("at", "r")]
        d.text((x + dx * S, y + dy * S), p["n"], font=font(31, True), fill=INK, anchor=a,
               stroke_width=3 * S, stroke_fill="#fffdf8")
    im.paste(mapim, (0, head * S))
    d = ImageDraw.Draw(im)
    d.text((28 * S, 36 * S), m["title"], font=font(36, True), fill=INK, anchor="lm")
    d.text((28 * S, 78 * S), m["note"], font=font(22), fill=MUTED, anchor="lm")
    y = head + mh + 34
    for colour, label, *style in m["legend"].values():
        d.ellipse([28 * S, (y - 10) * S, 48 * S, (y + 10) * S], fill="#ffffff" if style else colour, outline=colour, width=4 * S)
        d.text((62 * S, y * S), label, font=font(25), fill=INK, anchor="lm")
        y += 38
    d.text(((W - 28) * S, (H - 22) * S), "insnaps.app  |  outlines: Natural Earth", font=font(19), fill=MUTED, anchor="rm")
    im = im.resize((W, H), Image.LANCZOS)
    im = im.quantize(256, method=Image.Quantize.MAXCOVERAGE)   # the default method turns the dots grey
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, m["file"])
    im.save(path, optimize=True)
    print(f"  {m['file']}: {W}x{H}, {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    if sys.argv[1:2] == ["clip"]:
        clip(sys.argv[2])
    else:
        for slug, m in load(DATA).items():
            draw(slug, m)
