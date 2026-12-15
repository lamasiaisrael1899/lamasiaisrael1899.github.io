"""Write a WebP copy next to every JPEG photo of the site (players, news, articles, the landing screen),
and a small one (-s.webp, 240px) of each player photo for faces in lists.

    python tools/make_webp.py

The JPEG stays: link previews (og:image) keep using it. build.py serves the WebP on the pages wherever one exists.
Quality 82 keeps the photos as they look; a copy is made again only when its JPEG is newer. Needs Pillow."""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
made = saved = 0
for folder in ("players", "news", "articles", "landing"):
    for jpg in (ROOT / "assets" / folder).rglob("*.jpg"):
        webp, small = jpg.with_suffix(".webp"), jpg.with_name(jpg.stem + "-s.webp")
        if not (webp.exists() and webp.stat().st_mtime >= jpg.stat().st_mtime):
            Image.open(jpg).save(webp, "WEBP", quality=82, method=6)
            made += 1
            saved += jpg.stat().st_size - webp.stat().st_size
        if folder == "players" and not (small.exists() and small.stat().st_mtime >= jpg.stat().st_mtime):
            im = Image.open(jpg)   # a small copy for faces in lists and cards (up to about 120px on screen)
            im.thumbnail((240, 320))
            im.save(small, "WEBP", quality=80, method=6)
            made += 1
print(made, "WebP copies,", saved // 1024, "KB lighter")
