#!/usr/bin/env python3
"""Make the paper illustration of one article with the Cursor command line tool (logged in on this Mac).

  python3 _scripts/make_art.py a|b <slug> "<scene>" "<what the picture shows, for people who cannot see it>"

a = /answers/<slug>/, b = /blog/<slug>/. Then LOOK at assets/art/<a|b>-<slug>.jpg before you publish: no text, numbers,
logos, flags, borders or real people, and the last argument must match the picture. If not, run it again.
Needs ffmpeg and cwebp. Then run gen_answers.py, gen_blog_posts.py, page_schema.py, gen_sitemap.py, check_site.py.
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE = ("""Editorial illustration for a news magazine article, landscape 16:9. Hand-made look: flat gouache and cut-paper shapes with light paper grain, calm composition, one clear idea, generous empty space. Palette only: warm cream background #FAF6F0, deep ink #16202B, teal #0B5C5C, burnt orange #C74416, muted navy #2A4470, soft sand #E8DFD2. No text, no letters, no numbers, no logos, no flags, no maps with borders, no real people, no photo look, no glow, no gradient. Layered cut paper with soft real shadows. Keep the main thing in the centre.""")

if len(sys.argv) != 5 or sys.argv[1] not in ("a", "b"):
    sys.exit(__doc__)
kind, slug, scene, alt = sys.argv[1:]
key = f"{kind}-{slug}"
art = os.path.join(ROOT, "assets", "art")
os.makedirs(os.path.join(art, "s"), exist_ok=True)
with tempfile.TemporaryDirectory() as t:
    raw, png = os.path.join(t, "raw.png"), os.path.join(t, "p.png")
    subprocess.run(["cursor-agent", "-p", f"Generate one image with your image generation tool, aspect ratio 16:9, and save it as {raw} . "
                    f"Make only this image, change nothing else, answer with one word. Prompt: {STYLE} Scene: {scene}",
                    "--cwd", t, "--always-approve", "--max-turns", "6", "--no-memory", "--no-subagents"],
                   stdin=subprocess.DEVNULL, timeout=300, check=True)
    ff = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i"]
    subprocess.run(ff + [raw, "-vf", "scale=1200:675:force_original_aspect_ratio=increase:flags=lanczos,crop=1200:675", png], check=True)
    subprocess.run(["cwebp", "-quiet", "-q", "76", "-m", "6", png, "-o", os.path.join(art, key + ".webp")], check=True)
    subprocess.run(["cwebp", "-quiet", "-q", "74", "-resize", "320", "180", png, "-o", os.path.join(art, "s", key + ".webp")], check=True)
    subprocess.run(ff + [png, "-q:v", "5", os.path.join(art, key + ".jpg")], check=True)
p = os.path.join(ROOT, "_data", "art.json")
d = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}
d[key] = "Paper illustration: " + alt
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("made", key)
