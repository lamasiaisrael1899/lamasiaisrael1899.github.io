"""Build the static La Masia site from data/content.json, data/picks.json and data/posts.json.

Run:  python build.py   (writes index.html, israeli.html, graduates.html, reviews/, players/, teams/, articles/ next to this file)
"""
import datetime
import json
import unicodedata
import re
import urllib.parse
from html import escape as e
from pathlib import Path

# ---------------------------------------------------------------- data and settings
ROOT = Path(__file__).parent   # the site folder (this file sits in it)
# every piece of content (players, teams, articles, results) comes from this one file
D = json.loads((ROOT / "data/content.json").read_text(encoding="utf-8"))
TG = "https://t.me/la_masiafcb/"   # a source number N links to this channel's post N
# data/players.json is the one list of players: name, team, position, number and birth date live only there, and the
# squads, the roster and the player pages' details below are made from it (a player moving team is one edit there)
PDB = json.loads((ROOT / "data/players.json").read_text(encoding="utf-8"))["players"]
PDB_ID = {x["id"]: x for x in PDB}


def _squad_entry(x):
    m = {"id": x["id"], "name_he": x["name_he"] + (" (קפטן)" if x.get("captain") else ""), "pos_short": x["pos"]}
    if x.get("number") is not None:
        m["number"] = x["number"]
    return m


for _t in D["teams"]:
    _t["squad"] = [_squad_entry(x) for x in PDB if x["team"] == _t["slug"]]
D["squads"] = {}
for _x in PDB:
    if not any(t["slug"] == _x["team"] for t in D["teams"]):
        D["squads"].setdefault(_x["team"], []).append(_squad_entry(_x))
for _p in D["players"]:   # the full player pages: their identity comes from players.json too
    _x = next(x for x in PDB if x.get("page") == _p["slug"])
    _p.update({"name_he": _x["name_he"], "name_lat": _x["name_lat"], "team": _x["team"], "pos_short": _x["pos"],
               "position_he": _x.get("position_he") or _p.get("position_he"), "born": _x.get("born")})
TEAMS = {t["slug"]: t for t in D["teams"]}
PLAYERS = {p["slug"]: p for p in D["players"]}
# the academy's ladder for 2026/27, top to bottom: (slug, name, Latin name, age, coach, the post that says so).
# ages: #21448 and #21489; coaches: the latest post that names each one (#22062 is the season's full list)
LADDER = [
    ("הבוגרים", [
        ("first-team", "הקבוצה הבוגרת", "FIRST TEAM", None, "האנזי פליק", None),
        ("barca-atletic", "בארסה אתלטיק", "BARÇA ATLÈTIC", None, "ז'וליאנו בלטי", 23776)]),
    ("11 על 11", [
        ("juvenil-a", "נוער א'", "JUVENIL A", 19, "אלברט פריס", 23202),
        ("juvenil-b", "נוער ב'", "JUVENIL B", 18, "ססק בוש", 22062),
        ("cadete-a", "קאדטים א'", "CADET A", 16, "אלכס פרננדס", 23235),
        ("cadete-b", "קאדטים ב'", "CADET B", 15, "סרג'י בוראיו", 23235),
        ("infantil-a", "אינפאנטיל א'", "INFANTIL A", 14, "ארנאו בלנקו", 23099),
        ("infantil-b", "אינפאנטיל ב'", "INFANTIL B", 13, "ז'ורדי פרס", 22062),
        ("infantil-c", "אינפאנטיל ג'", "INFANTIL C", 12, "חואנאן חיל", 22062)]),
    ("7 על 7", [
        ("u11-a", "עד 11 א'", "U11 A", 11, "אלבאר אקוסטה", 22062),
        ("u11-b", "עד 11 ב'", "U11 B", 11, "פאקו רברט", 22062),
        ("u10-a", "עד 10 א'", "U10 A", 10, "אלברט אמטלר", 22062),
        ("u10-b", "עד 10 ב'", "U10 B", 10, "דני סגוביה", 22062),
        ("u9-a", "עד 9 א'", "U9 A", 9, "מריו חורדאנו", 22062),
        ("u9-b", "עד 9 ב'", "U9 B", 9, "אלברט מורטאיה", 22062),
        ("u8-a", "עד 8 א'", "U8 A", 8, "אלברט בטאיה", 22062),
        ("u8-b", "עד 8 ב'", "U8 B", 8, "אוריול חואן", 22062)]),
]
RUNGS = {t[0]: t for _, ts in LADDER for t in ts}
# the first team's list on the site is its La Masia graduates only, not Barcelona's whole squad: its headings say so
FIRST_TEAM_TITLE = "בוגרי לה מאסיה בקבוצה הראשונה"
# why the teams are named by age: the reform post #18500, as written (its 26/27 forecast for נוער ב' is left out: later posts give U18)
REFORM = (18500, ["עד היום בכדורגל הקטלוני השתמשו בשמות המסורתיים והמוכרים לקבוצות נוער: בנחמין, אלבין, אינפנטיל, קאדטים וחובניל.",
                  "אבל בעונה הנוכחית, אנחנו נכנסים לחלק השני מתוך 3 של רפורמה חדשה, במסגרתה מבטלים את השמות האלו, ועוברים לשיטה העולמית שמבוססת על שנתונים לפי גיל",
                  "מה המשמעות? כל קבוצה תשחק מול יריבות באותו גיל בדיוק, במקום בליגות מעורבות עם שנתון אחד למעלה או למטה."])
SITE = "לה מאסיה"
SITE_URL = "https://lamasiaisrael1899.github.io/"
# the day this build ran, in Israel: the footer's "updated" date
from zoneinfo import ZoneInfo
BUILT = datetime.datetime.now(ZoneInfo("Asia/Jerusalem")).date().isoformat()
# a version stamp on the stylesheet and script, so a browser fetches them again after every change
import hashlib
import html
ASSET_V = hashlib.sha1(b"".join((ROOT / f"assets/{f}").read_bytes() for f in ("site.css", "site.js", "locker.css", "locker.js", "locker3d.js", "locker3d-shirt.js", "three.min.js", "lineup.js", "extras.js", "intro.js")
                                 if (ROOT / f"assets/{f}").exists())).hexdigest()[:8]


def team_name(slug):
    """A team's Hebrew name from its slug (its id in content.json)."""
    return TEAMS[slug]["name_he"] if slug in TEAMS else RUNGS[slug][1] if slug in RUNGS else slug


def date_he(iso):
    """2026-12-11 -> 11.12.2026 (a bare year stays as it is)."""
    if not iso:
        return ""
    parts = iso.split("-")
    if len(parts) == 1:
        return parts[0]
    y, m, d = parts
    return f"{int(d)}.{int(m)}.{y}"


def year(iso):
    """Just the year of a date."""
    return iso.split("-")[0] if iso else ""


# the small arrow drawn next to "read more" style links
ARROW = ('<svg class="arrow" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H5M11 5l-7 7 7 7" '
         'fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="square"/></svg>')


def og_tags(title, desc, path, image, kind):
    """What WhatsApp, Telegram and other apps show when a link is shared: title, summary, picture and address."""
    img = SITE_URL + (image or "assets/og.jpg")
    url = f'\n<meta property="og:url" content="{e(SITE_URL + path)}">\n<link rel="canonical" href="{e(SITE_URL + path)}">' if path is not None else ""
    return (f'<meta property="og:type" content="{kind}">\n<meta property="og:site_name" content="{SITE}">\n'
            f'<meta property="og:locale" content="he_IL">\n<meta property="og:title" content="{e(title)}">\n'
            f'<meta property="og:description" content="{e(desc)}">\n<meta property="og:image" content="{e(img)}">{url}\n'
            f'<meta name="twitter:card" content="summary_large_image">')


def ld(*objs):
    """Structured data for search engines (schema.org, JSON-LD)."""
    return "".join(f'\n<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", **o}, ensure_ascii=False).replace("</", "<\\/")}</script>' for o in objs if o)


def crumbs_ld(*steps):
    """A breadcrumb trail: (name, path) from the site's root."""
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": k + 1, "name": n, "item": SITE_URL + h}
                                                           for k, (n, h) in enumerate((("לה מאסיה", ""),) + steps)]}


PUBLISHER = {"@type": "Organization", "name": "בארסה מאניה: לה מאסיה", "url": SITE_URL, "logo": SITE_URL + "assets/logo/full.webp",
             "sameAs": ["https://t.me/la_masiafcb", "https://www.instagram.com/lamasia_barcamanil/"]}


def head(title, desc, r, extra="", path="", image=None, kind="website", data=()):
    """The top of every page: title, description, fonts, styles, and the script that applies the saved colours.
    r is the way back to the site folder from the page ("" or "../"), so links work from any depth."""
    full = f"{title} · {SITE}" if title != SITE else f"{SITE} · האקדמיה של ברצלונה בעברית"
    return f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google-site-verification" content="oSKFqDGsfbAiiGM94pzxBBtgwCn4AlKmSepVR349qjE">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
{og_tags(full, desc, path, image, kind)}{ld(*data)}
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#12397a">
<link rel="icon" href="{r}assets/logo/medallion.webp">
<link rel="preload" href="{r}assets/fonts/rubik-hebrew.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/site.css?v={ASSET_V}">
<script>(()=>{{const d=document.documentElement,m=matchMedia('(prefers-color-scheme: dark)'),c=document.querySelector('meta[name=theme-color]');d.classList.add('js');
window.setTheme=()=>{{let t,k;try{{t=localStorage.getItem('theme');k=window.kitPick||localStorage.getItem('kit');d.dataset.tone=localStorage.getItem('tone')==='blend'?'blend':'sharp'}}catch(e){{}}if(t!=='light'&&t!=='dark')t=m.matches?'dark':'light';d.dataset.theme=t;const K={{third:['#2e1a6b','#1c0f45'],black:['#161512','#0e0d0a']}};if(K[k])d.dataset.kit=k;else delete d.dataset.kit;c.content=(K[k]||['#12397a','#0a1d45'])[t==='dark'?1:0]}};setTheme();m.addEventListener('change',setTheme)}})()</script>{extra}
</head>
<body>
<a class="skip" href="#main">דילוג לתוכן</a>
"""


# the menu links: (address, label, section)
NAV = [("news/index.html", "אקטואליה", "news"), ("articles/index.html", "כתבות", "articles"), ("teams/index.html", "קבוצות", "teams"),
       ("reviews/index.html", "סיקורים", "reviews"), ("transfers.html", "הגעות ועזיבות", "transfers"), ("israeli.html", "הפינה הישראלית", "israeli"),
       ("graduates.html", "בוגרים", "graduates"), ("lineup.html", "בניית הרכב", "lineup"), ("index.html#about", "אודות", "about")]


def topbar(r, current=None, home=False):
    """The floating menu with the logo, plus the settings panel (shirts, colour mode, light/dark)."""
    items = []
    for href, label, key in NAV:
        cur = ' aria-current="page"' if key == current else ""
        if home and href.startswith("index.html#"):
            href = href[len("index.html"):]
        items.append(f'<li><a href="{r + href}"{cur}>{label}</a></li>')
    brand = f"{r}index.html"   # the logo leads back to the home page
    return f"""<header class="band blau top-band float" style="padding-block:0">
  <div class="wrap top">
    <a class="brand" href="{brand}"><img src="{r}assets/logo/full.webp" alt="" width="48" height="50">{SITE}</a>
    <button class="menu-btn" type="button" aria-expanded="false" aria-controls="main-nav" aria-label="תפריט"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><line class="l1" x1="4" y1="7" x2="20" y2="7"/><line class="l2" x1="4" y1="12" x2="20" y2="12"/><line class="l3" x1="4" y1="17" x2="20" y2="17"/></svg></button>
    <nav aria-label="ניווט ראשי" id="main-nav"><ul>{''.join(items)}<li class="nav-tools"><button type="button" class="tools-btn" aria-expanded="false" aria-controls="nav-more">כלים<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3 4.5 6 7.5 9 4.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button></li></ul>
      <ul class="nav-more" id="nav-more" aria-label="כלים"><li><a href="{r}players/index.html">כל השחקנים</a></li><li><a href="{r}seasons.html">ארכיון עונות</a></li><li><a href="{r}compare.html">השוואת שחקנים</a></li><li><a href="{r}quiz.html">חידון</a></li><li><a href="{r}favorites.html">השחקנים שלי</a></li></ul></nav>
    <button class="find" type="button" aria-haspopup="dialog" aria-controls="search" aria-label="חיפוש"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4.2-4.2"/></svg></button>
    <dialog class="search" id="search" aria-label="חיפוש באתר">
      <form method="dialog" class="search-bar"><input type="search" id="search-q" placeholder="שחקן, קבוצה או כתבה, בעברית או באנגלית" autocomplete="off" aria-label="חיפוש"><button type="submit" class="lbtn">סגירה</button></form>
      <ul class="search-results" id="search-results" aria-live="polite"></ul>
    </dialog>
    <button class="gear" type="button" aria-expanded="false" aria-controls="settings" aria-label="הגדרות"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg></button>
    <div class="settings" id="settings" hidden>
      <fieldset class="rack"><legend>איזו חולצה בא לכם שהאתר ילבש?</legend>
        <div class="rail">
          <label class="shirt"><input type="radio" name="kit" value="home"><svg viewBox="0 0 100 124" aria-hidden="true"><g class="cloth"><defs><pattern id="kit-home" width="22" height="10" patternUnits="userSpaceOnUse"><rect width="11" height="10" fill="#1a4fa0"/><rect x="11" width="11" height="10" fill="#8a0c38"/></pattern></defs><path d="M50 15v-4.5a5 5 0 1 0-5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M50 15 17 30h66z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M35 27 18 33 5 54l15 8 6-11v63h48V51l6 11 15-8-13-21-17-6c-4 8-26 8-30 0z" fill="url(#kit-home)"/><path d="M35 27c4 8 26 8 30 0" fill="none" stroke="#e9b949" stroke-width="2.5"/></g></svg><span>בית</span></label>
          <label class="shirt"><input type="radio" name="kit" value="third"><svg viewBox="0 0 100 124" aria-hidden="true"><g class="cloth"><defs><linearGradient id="kit-third" x1="0" y1="0" x2="0" y2="1"><stop offset=".25" stop-color="#0e0b14"/><stop offset="1" stop-color="#5b33c4"/></linearGradient></defs><path d="M50 15v-4.5a5 5 0 1 0-5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M50 15 17 30h66z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M35 27 18 33 5 54l15 8 6-11v63h48V51l6 11 15-8-13-21-17-6c-4 8-26 8-30 0z" fill="url(#kit-third)"/><path d="M35 27c4 8 26 8 30 0M20 33l-6 11M80 33l6 11" fill="none" stroke="#6b45d6" stroke-width="2.5"/><circle cx="50" cy="66" r="9" fill="#e8b779"/></g></svg><span>סגולה</span></label>
          <label class="shirt"><input type="radio" name="kit" value="black"><svg viewBox="0 0 100 124" aria-hidden="true"><g class="cloth"><path d="M50 15v-4.5a5 5 0 1 0-5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M50 15 17 30h66z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M35 27 18 33 5 54l15 8 6-11v63h48V51l6 11 15-8-13-21-17-6c-4 8-26 8-30 0z" fill="#111110"/><path d="M35 27c4 8 26 8 30 0M18 33l-7 13M82 33l7 13M27 52v61M73 52v61" fill="none" stroke="#d9b45a" stroke-width="1.6"/><circle cx="50" cy="66" r="9" fill="#d9b45a"/></g></svg><span>שחורה</span></label>
        </div>
        <a class="kit-ok" href="{r}index.html" hidden>אישור</a>
      </fieldset>
      <fieldset><legend>צבעים</legend>
        <label><input type="radio" name="tone" value="sharp">חד</label>
        <label><input type="radio" name="tone" value="blend">משתלב</label>
      </fieldset>
      <fieldset><legend>מצב תצוגה</legend>
        <label><input type="radio" name="theme" value="auto">לפי המכשיר</label>
        <label><input type="radio" name="theme" value="light">בהיר</label>
        <label><input type="radio" name="theme" value="dark">כהה</label>
      </fieldset>
    </div>
  </div>
  <div class="rib" aria-hidden="true"></div>
</header>
"""


def content_date():
    """The day of the newest content on the site (not the day the pages were built): the newest post, news item,
    result, article or data screenshot, never later than today."""
    days = [D.get("updated") or ""]
    days += [p["date"] for p in POSTS.values()] + [x["date"] for x in D.get("latest", [])] + [x["date"] for x in D.get("results", [])]
    days += [a.get("date") or "" for a in D.get("articles", [])] + [TM.get("as_of") or ""]
    return max(d for d in days if d and d <= BUILT)


def footer(r):
    """The bottom of every page: links to the channels, and the unofficial-site note."""
    return f"""<div class="rib" aria-hidden="true"></div>
<footer class="band navy about" id="about">
  <div class="wrap">
    <h2 class="knit knit-l">אודות</h2>
    <nav class="links more-links" aria-label="עוד באתר">
      <a href="{r}index.html#results">משחקים ותוצאות</a><a href="{r}seasons.html">ארכיון עונות</a><a href="{r}players/index.html">כל השחקנים</a>
      <a href="{r}compare.html">השוואת שחקנים</a><a href="{r}quiz.html">חידון לה מאסיה</a><a href="{r}favorites.html">השחקנים שלי</a>
    </nav>
    <div class="links">
      <a href="https://t.me/la_masiafcb">טלגרם: לה מאסיה</a>
      <a href="https://www.instagram.com/lamasia_barcamanil/">אינסטגרם: לה מאסיה</a>
      <a href="https://t.me/barcamaniail">טלגרם: בארסה מאניה</a>
      <a href="https://www.instagram.com/barcamanil/">אינסטגרם: בארסה מאניה</a>
    </div>
    <p class="disclaimer">אתר אוהדים לא רשמי, ללא קשר למועדון ברצלונה. המידע מבוסס על הפוסטים בערוץ, ומעודכן ל-{date_he(content_date())}.</p>
  </div>
</footer>
<div class="fringe" aria-hidden="true"></div>
<a class="to-top" href="#main" aria-label="חזרה לראש העמוד" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="square"/></svg></a>
<script src="{r}assets/site.js?v={ASSET_V}" defer></script>
</body>
</html>
"""


def sources(ids):
    """The "sources in the channel" line: each post number links to that post."""
    if not ids:
        return ""
    links = " ".join(f'<a href="{TG}{i}">#{i}</a>' for i in ids)
    return f'<p class="sources">מקורות בערוץ: {links}</p>'


def monogram(p):
    """A player's initials, shown on their card instead of a photo."""
    parts = p["name_lat"].replace(".", "").split()
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def plate(p, r):
    """A player's card in a grid: photo (or initials and position), name, team, birth year, status."""
    ps = photo_set(p["slug"], r)
    # the picture is there before any script (a player with one photo gets it as src; with several, site.js picks one,
    # and without scripts a <noscript> copy of the first shows), so no card is ever an empty frame
    one = f' src="{ps[0]["s"]}" width="{ps[0]["w"]}" height="{ps[0]["h"]}"' if len(ps) == 1 else ""
    alt_img = f'<noscript><img alt="" src="{ps[0]["s"]}" loading="lazy"></noscript>' if len(ps) > 1 else ""
    face = (f'<div class="face" aria-hidden="true" data-photos="{e(json.dumps(ps, ensure_ascii=False))}"><img alt="" loading="lazy"{one}>{alt_img}</div>' if ps else
            f'<div class="face" aria-hidden="true"><b>{monogram(p)}</b><i>{e(p["pos_short"])}</i></div>')
    born = year(p.get("born"))
    caption = [f"<span>{e(team_name(p['team']))}</span>", f"<span>{e(p['position_he'])}</span>"]
    if born:
        caption.append(f'<span class="num">{born}</span>')
    status = (f'  <p class="caption" style="border:0;padding-top:0;margin-top:2px"><span class="status">{e(p["status_tag"])}</span></p>\n'
              if p.get('status_tag') else '')
    return f"""<li class="plate"><a href="{r}players/{p['slug']}.html">
  {face}
  <h3>{e(p['name_he'])}</h3>
  <p class="caption">{''.join(caption)}</p>
{status}</a></li>"""


# ---------------------------------------------------------------- the channel's own words
# every sentence on the site comes from a post, as written; only the headlines are the site's.
# picks.json says which posts go where; posts.json holds their text (made by analysis/make_posts.py)
PICKS = json.loads((ROOT / "data/picks.json").read_text(encoding="utf-8"))
POSTS = json.loads((ROOT / "data/posts.json").read_text(encoding="utf-8"))
REVIEWS = PICKS["reviews"]
GROUPS = PICKS["review_groups"]
# two reviews of the same player (written at different times): only the newest is listed; the older one stays, linked from it
NEWER = {}
for v in REVIEWS:
    for w in REVIEWS:
        if w["name"] == v["name"] and w["id"] > v["id"]:
            NEWER[v["slug"]] = w
OLDER = {w["slug"]: v for v_slug, w in NEWER.items() for v in REVIEWS if v["slug"] == v_slug}
LISTED = [v for v in REVIEWS if v["slug"] not in NEWER]
CURRENT = [v for v in LISTED if v.get("group") in GROUPS]
FAILED = [v for v in LISTED if v.get("group") == PICKS["review_failed"]]
LEGENDS = [v for v in LISTED if v.get("legend")]
REVIEW_OF = {v["player"]: v for v in REVIEWS if v.get("player")}
# photos per player (Wikimedia Commons with credit, and the channel's own) and per article (the image it ran with);
# an article about one player also borrows that player's photos
PHOTOS = json.loads((ROOT / "data/photos.json").read_text(encoding="utf-8"))
ARTICLE_PHOTOS = {"marset-gavi": "gavi", "cubarsi-u17": "cubarsi", "campos-debut": "alex-campos",
                  "ebrima-radio": "ebrima-tunkara", "cubillo-ebrima": "ebrima-tunkara",
                  "marset-goren": "orian-goren", "mayans-world-cup": "sergi-mayans",
                  "marset-exposito": "raul-exposito", "pesquer-romero": "jordi-pesquer",
                  "mayans-u17-summary": "sergi-mayans", "pesquer-u17-summary": "jordi-pesquer",
                  "ebrima-u17-summary": "ebrima-tunkara", "exposito-ayo-final": "raul-exposito"}


SOCIAL = ""  # the channel's own photos carry no credit line (the admin's choice); an empty credit is not shown anywhere


# the landing screen's legends: the boy and the man, cropped for that screen only (assets/landing/<slug>-boy.jpg, -man.jpg);
# kept apart from PHOTOS so these crops never turn up on the review pages. The boys come from the channel's review posts
LANDING = [("xavi", 20157, None, None, None), ("iniesta", 19989, None, None, None), ("gerard-pique", 20723, None, None, None),
           ("sergio-busquets", 20304, None, None, None),
           ("puyol", None, None, None, None)]   # Puyol as a boy: a photo the page's admin sent (no post of its own: its credit leads to the channel)
# the men are the hall of fame's portraits (assets/legends/), which the page's admin sent; so their credit is the social one too


def thumb(src):
    """The small copy of a player photo (tools/make_webp.py) for faces in lists and cards, if there is one."""
    m = re.match(r"(.*?)(assets/players/.+)\.jpg$", src or "")
    return f"{m.group(1)}{m.group(2)}-s.webp" if m and (ROOT / f"{m.group(2)}-s.webp").exists() else src


def first_src(slug):
    """The first photo of a player or article, from the site's root (for link previews), or None."""
    return PHOTOS[slug][0]["src"] if PHOTOS.get(slug) else None


def photo_set(slug, r):
    return [{"s": r + p["src"], "w": p["w"], "h": p["h"], "p": p["page"],
             **({"a": SOCIAL, "l": ""} if p["license"] == "טלגרם" else {"a": p["artist"], "l": p["license"]})}
            for p in PHOTOS.get(slug, [])]


def photo(slug, r, alt, also=""):
    """A player's photo and its credit. site.js picks one of their photos at random on every visit."""
    ps = photo_set(slug, r)
    ps += [p for p in photo_set(also, r) if p["p"] not in {q["p"] for q in ps}]
    if not ps:
        return ""
    p = ps[0]
    return (f'<figure class="pfig" data-photos="{e(json.dumps(ps, ensure_ascii=False))}">'
            f'<img width="{p["w"]}" height="{p["h"]}" alt="{e(alt)}" decoding="async" loading="lazy">'
            f'<figcaption{"" if p["a"] else " hidden"}>צילום: <a href="{p["p"]}">{e(p["a"])}</a><span>{" · " + e(p["l"]) if p["l"] else ""}</span></figcaption></figure>')


def post(i):
    return POSTS[str(i)]


def paras(i, limit=None):
    """A post's paragraphs, line breaks kept."""
    return "".join("<p>" + "<br>".join(e(l) for l in par.split("\n")) + "</p>" for par in post(i)["paras"][:limit])


def is_stats(par):
    """A paragraph that is a list of numbers ("label: 3" on most lines), not words."""
    lines = [l for l in par.split("\n") if l.strip()]
    stat = [l for l in lines if re.match(r"^\s*[-•]?\s*[^:]{1,40}:\s*[\d(]", l)]
    return len(lines) > 2 and len(stat) * 2 >= len(lines)


def opening(i):
    """The first real paragraph of a post (skipping a short line before it, and lists of numbers)."""
    ps = post(i)["paras"]
    return next((p for p in ps if len(p) >= 80 and not is_stats(p)),
                next((p for p in ps if not is_stats(p)), ps[0]))


def excerpt(text, n=170):
    """The start of a text, cut at a word: its own words, never reworded."""
    text = text.split("\n")[0]
    return text if len(text) <= n else text[:text.rfind(" ", 0, n)] + "…"


def tg_link(i):
    return f'<p class="sources"><a href="{TG}{i}">לפוסט המקורי בערוץ</a></p>'


def initials(name):
    """Two Hebrew letters for a medallion: first name, last name."""
    w = name.replace("'", "").split()
    return w[0][0] + (w[-1][0] if len(w) > 1 else "")


def rcard(v, r, i):
    """A review's card: number, name, its opening words, date."""
    d = post(v["id"])
    ps = photo_set(v["slug"], r)
    badge = (f'<span class="rnum rphoto" aria-hidden="true" data-photos="{e(json.dumps(ps, ensure_ascii=False))}"><img alt="" loading="lazy"></span>'
             if ps else f'<span class="rnum num" aria-hidden="true">{initials(v["name"])}</span>')
    x = REVIEW_PLAYER.get(v["slug"])
    born = (x or {}).get("born") or ""
    team = ("הקבוצה הבוגרת" if x["team"] == "first-team" else team_name(x["team"])) if x else ""
    info = " · ".join(f for f in (team, (x.get("position_he") or x["pos"]) if x else "", f'בן <span data-born="{born}">{age_on(born, BUILT)}</span>' if len(born) == 10 and x["id"] not in NO_BIRTHDATE else "") if f)
    attrs = f' data-team="{x["team"] if x else ""}" data-year="{born[:4] if x and x["id"] not in NO_BIRTHDATE else ""}" data-group="{e(v.get("group", ""))}" data-month="{d["date"][:7]}"'
    return f"""<li class="rcard" style="--i:{i % 9}"{attrs}><a href="{r}reviews/{v['slug']}.html">
  {badge}
  <h3>{e(v['name'])}</h3>{f'<p class="rinfo">{info}</p>' if info else ''}
  <p>{e(excerpt(opening(v['id']), 130))}</p>
  <span class="rfoot"><time>{date_he(d['date'])}</time>{ARROW}</span>
</a></li>"""


def text_tags(ids, tag=""):
    """What a text can be filtered by: the teams and players it names (and a news item's own team tag), its month."""
    found = mentions(ids)
    teams = {h[6:-5] for h in found if h.startswith("teams/")}
    teams |= {sl for _, rungs in LADDER for sl, name, *_ in rungs if tag and (tag == name or (tag == "אתלטיק" and sl == "barca-atletic") or (tag == "קבוצה בוגרת" and sl == "first-team"))}
    players = {h[8:-5] for h in found if h.startswith("players/")}
    return f' data-teams=" {" ".join(sorted(teams))} " data-players=" {" ".join(sorted(players))} " data-month="{post(ids[0])["date"][:7]}"'


def text_filter(items_sel, texts):
    """The filter form over a list of texts: team, player and month (assets/site.js, the .lfilter part)."""
    MONTHS_HE = ["ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני", "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר"]
    teams, players, months = set(), set(), set()
    for ids, tag in texts:
        found = mentions(ids)
        teams |= {h[6:-5] for h in found if h.startswith("teams/")}
        teams |= set(re.search(r'data-teams=" (.*?) "', text_tags(ids, tag))[1].split())   # and the team of a news item's own tag
        players |= {h[8:-5] for h in found if h.startswith("players/")}
        months.add(post(ids[0])["date"][:7])
    names = {f"players/{x['id']}.html": x["name_he"] for x in PDB}
    opt_t = "".join(f'<option value="{sl}">{e(n)}</option>' for _, rungs in LADDER for sl, n, *_ in rungs if sl in teams)   # only teams with texts
    lat = {x["id"]: x.get("name_lat") or "" for x in PDB}
    opt_p = "".join(f'<option value="{pid}" data-lat="{e(lat.get(pid, ""))}">{e(names.get(f"players/{pid}.html", pid))}</option>' for pid in sorted(players, key=lambda p_: names.get(f"players/{p_}.html", p_)))
    opt_m = "".join(f'<option value="{m}">{MONTHS_HE[int(m[5:]) - 1]} {m[:4]}</option>' for m in sorted(months, reverse=True))
    return (f'<form class="tfilter lfilter" data-items="{items_sel}" aria-label="סינון">'
            f'<label>קבוצה<select name="teams"><option value="">כל הקבוצות</option>{opt_t}</select></label>'
            f'<label class="lf-players">שחקן<input type="search" class="lf-find" placeholder="חיפוש שם, בעברית או באנגלית" aria-label="חיפוש שחקן ברשימה" autocomplete="off">'
            f'<select name="players"><option value="">כל השחקנים</option>{opt_p}</select></label>'
            f'<label>חודש<select name="month"><option value="">כל החודשים</option>{opt_m}</select></label></form>'
            f'<p class="lf-status"><span class="lf-count" aria-live="polite"></span> <button type="button" class="lf-reset" hidden>איפוס הסינון</button></p>'
            f'<p class="tnone lnone" hidden>אין פריטים שמתאימים לסינון.</p>')


def alist(items, r):
    """Articles as a list: headline, date, the article's opening words."""
    return "".join(f"""<li style="--i:{n}"{text_tags([a['id'], *a.get('parts', [])])}><a href="{r}articles/{a['slug']}.html"><h3>{e(a['title'])}</h3><time>{date_he(post(a['id'])['date'])} · {reading_time([a['id'], *a.get('parts', [])])}</time><p>{e(excerpt(opening(a['id']), 150))}</p></a></li>"""
                   for n, a in enumerate(items))


def article_pic(a, r):
    """An article's picture: its own, or a photo of the player it is about (None if neither)."""
    ps = photo_set(a["slug"], r) or photo_set(ARTICLE_PHOTOS.get(a["slug"], ""), r)
    return ps[0] if ps else None


def lead_article(a, r):
    """The newest article, bigger than the rest: its picture, headline and opening."""
    pic = article_pic(a, r)
    img = f'<img src="{pic["s"]}" alt="" width="{pic["w"]}" height="{pic["h"]}" loading="lazy" decoding="async">' if pic else ""
    return (f'<a class="lead-article{" has-pic" if pic else ""}" href="{r}articles/{a["slug"]}.html">{img}'
            f'<span class="lead-body"><span class="kicker">הכתבה המרכזית</span><h3>{e(a["title"])}</h3>'
            f'<time>{date_he(post(a["id"])["date"])} · {reading_time([a["id"], *a.get("parts", [])])}</time><p>{e(excerpt(opening(a["id"]), 220))}</p></span></a>')


# ---------------------------------------------------------------- birthdays
# roster players with a review but no player page: matched by hand (same birth date or Latin name as the review).
# the academy's players (all but the first team), in the shape the pages below were written for
ROSTER = [{"id": x["id"], "name_he": x["name_he"], "name_lat": x.get("name_lat"), "team": x["team"], "pos_short": x["pos"],
           "born": x.get("born"), "born_sources": x.get("born_sources", []), "slug": x.get("page")} for x in PDB if x["team"] != "first-team"]
ROSTER_REVIEW = {"איקר רודריגס": "iker-rodriguez", "חאפיז גאריבה": "hafiz-gariba", "פדרו ויאר": "pedro-villar",
                 "סאמה נומוקו": "sama-nomoko", "ראול אקספוסיטו": "raul-exposito", "לוקאס ברנאל": "lucas-bernal",
                 "דוד מורנו": "david-moreno", "אוסקר ג'יסטאו": "oscar-gistau", "הוגו גראסס": "hugo-grasas",
                 "רוסלן מבה": "ruslan-mbe", "אלן גרה": "alan-guerra", "לאנדרי פארה": "landry-farre"}


def roster_face(p, r):
    """A roster player's name as the site spells it, the page about them, and their photos."""
    if p["slug"]:
        return PLAYERS[p["slug"]]["name_he"], f"{r}players/{p['slug']}.html", photo_set(p["slug"], r)
    if p["name_he"] in ROSTER_REVIEW:
        v = next(v for v in REVIEWS if v["slug"] == ROSTER_REVIEW[p["name_he"]])
        return v["name"], f"{r}reviews/{v['slug']}.html", photo_set(v["slug"], r)
    # no page: photos.json holds a face crop under the Hebrew name, or (photos the admin sent) under the player's id
    return p["name_he"], "", photo_set(p["name_he"], r) or photo_set(p["id"], r)


def birthdays(r):
    """Every dated player of the academy; the page itself picks whose birthday it is today."""
    out = []
    for p in ROSTER:
        if not p["born"] or not p["name_he"]:
            continue
        name, href, pics = roster_face(p, r)
        out.append({"b": p["born"], "n": name, "a": initials(name), "t": team_name(p["team"]), "h": href, "ph": pics[:1]})
    return out


# ---------------------------------------------------------------- reading aids: names as links, reading time, sharing
def name_links():
    """Every name that has a page on the site, longest first: players, reviewed players, teams (address from the site's root)."""
    out = {}
    for p in D["players"]:
        out.setdefault(p["name_he"], f"players/{p['slug']}.html")
    for x in PDB:
        if pdb_by_name(x["name_he"]):
            out.setdefault(x["name_he"], f"players/{x['id']}.html")
    for v in LISTED:
        out.setdefault(v["name"], f"reviews/{v['slug']}.html")
    for n, slug in {**ROSTER_REVIEW, **SQUAD_REVIEW}.items():
        out.setdefault(n, f"reviews/{slug}.html")
    for _, rungs in LADDER:
        for slug, name, *_ in rungs:
            if slug != "first-team":
                out.setdefault(name, f"teams/{slug}.html")
    return sorted(out.items(), key=lambda x: -len(x[0]))


NAME_LINKS = None
NAME_RE = None


def linkify(body, r, self_href=""):
    """The first time each name with a page of its own appears in a text, it becomes a link to that page.
    The words stay exactly as written: only a link is put around them."""
    global NAME_LINKS, NAME_RE
    if NAME_LINKS is None:
        NAME_LINKS = dict(name_links())
        alts = "|".join(re.escape(e(n)) for n in NAME_LINKS)
        # a name stands alone, or after one Hebrew prefix letter (ו, ש, ל, מ, ה, ב, כ)
        NAME_RE = re.compile(rf"(?<![֐-׿])([ובלשהמכ]?)({alts})(?![֐-׿])")
    unesc = {e(n): n for n in NAME_LINKS}
    used, found = set(), set()
    def sub(m):
        href = NAME_LINKS[unesc[m.group(2)]]
        if href == self_href or href in used:
            return m.group(0)
        used.add(href)
        found.add(href)
        return f'{m.group(1)}<a class="mention" href="{r}{href}">{m.group(2)}</a>'
    parts = re.split(r"(<[^>]+>)", body)
    inside_a = False
    for k, part in enumerate(parts):
        if part.startswith("<"):
            inside_a = part.startswith("<a ") or (inside_a and not part.startswith("</a"))
            continue
        if not inside_a:
            parts[k] = NAME_RE.sub(sub, part)
    return "".join(parts), found


def related_block(ids, r, self_href=""):
    """The players and teams a text names, as links (players first, in the order of the squads)."""
    found = mentions(ids) - {self_href}
    names = {h: n for n, h in name_links()}
    players = [h for h in found if h.startswith("players/")]
    teams = [h for h in found if h.startswith("teams/")]
    order = {f"players/{x['id']}.html": k for k, x in enumerate(PDB)}
    players.sort(key=lambda h: order.get(h, 9999))
    teams.sort(key=lambda h: [s for _, rungs in LADDER for s, *_ in rungs].index(h[6:-5]) if h[6:-5] in RUNGS else 99)
    if not players and not teams:
        return ""
    chips = "".join(f'<li><a href="{r}{h}">{e(names[h])}</a></li>' for h in players + teams if h in names)
    return f'<nav class="related" aria-label="שחקנים וקבוצות בטקסט"><h2 class="knit knit-s">שחקנים וקבוצות בטקסט</h2><ul class="chips">{chips}</ul></nav>'


def mentions(ids):
    """The pages a text names (for related articles)."""
    return linkify("".join(paras(i) for i in ids), "")[1]


_ABOUT = None


def texts_about(href):
    """Every review, article and news item that names a page (a player's page or review), newest first."""
    global _ABOUT
    if _ABOUT is None:
        _ABOUT = []
        for v in LISTED:
            ids = [v["id"], *v.get("parts", [])]
            own = {f"reviews/{v['slug']}.html"}
            # the reviews of past players (legends, talents that did not make it) speak of their own era: a name
            # there is usually someone else of the same name, so they count only for the player they review
            found = own if v in LEGENDS or v in FAILED else mentions(ids) | own
            _ABOUT.append(("סיקור", v["name"], f"reviews/{v['slug']}.html", v["id"], found))
        for a in PICKS["articles"]:
            _ABOUT.append(("כתבה", a["title"], f"articles/{a['slug']}.html", a["id"], mentions([a["id"], *a.get("parts", [])])))
        for n in all_news():
            _ABOUT.append(("אקטואליה", n["title"], f"news/{n['id']}.html", n["id"], mentions([n["id"]])))
    hrefs = href if isinstance(href, set) else {href}
    return sorted((x for x in _ABOUT if x[4] & hrefs or short_named(x, hrefs)), key=lambda x: -x[3])


_SHORT = None
# first names the channel uses on their own for one player only (most first names are shared, so they are not counted)
SHORT_EXTRA = {"players/ebrima-tunkara.html": {"אברימה"}, "players/orian-goren.html": {"אוריין"}, "players/omri-weiss-sharabi.html": {"עומרי"}}


def short_named(x, hrefs):
    """A text that names a player by one of his names only ("אברימה", "מאייאנס"), where that name belongs to no one else."""
    global _SHORT
    if _SHORT is None:
        everyone = [m["name_he"] for t in D["teams"] for m in t["squad"]] + [m["name_he"] for v in D.get("squads", {}).values() for m in v]
        everyone += [p["name_he"] for p in D["players"]] + [v["name"] for v in REVIEWS] + [x["name_he"] for x in ROSTER if x["name_he"]]
        words = {}
        for n in set(everyone):
            for w in n.replace(" (קפטן)", "").split():
                words.setdefault(w, set()).add(n)
        _SHORT = {}
        for n, href in dict(name_links()).items():
            if href.startswith("teams/"):
                continue
            last = n.split()[-1]   # a surname only: first names are shared too often (סרג'י רוברטו is not רוברטו תומאס)
            own = [last] if len(n.split()) > 1 and len(last) >= 4 and len(words.get(last, ())) == 1 else []
            if own:
                _SHORT.setdefault(href, set()).update(own)
    text = x[1] + " " + " ".join(" ".join(post(i)["paras"]) for i in [x[3]])
    for h, ws in SHORT_EXTRA.items():
        _SHORT.setdefault(h, set()).update(ws)
    if x[0] == "סיקור" and x[4] == {x[2]}:
        return False   # a past player's review (see texts_about)
    return any(re.search(rf"(?<![\u0590-\u05FF])[ובלשהמכ]?{re.escape(w)}(?![\u0590-\u05FF])", text) for h in hrefs for w in _SHORT.get(h, ()))


def age_on(born, day):
    y, m, d = (int(x) for x in born.split("-"))
    Y, M, Dd = (int(x) for x in day.split("-"))
    return Y - y - ((M, Dd) < (m, d))


def age_span(born):
    """", בן 17": worked out at build time, and again in the reader's browser so it is right on any day."""
    if not born or len(born) != 10:
        return ""
    return f', בן <span class="age-of" data-born="{born}">{age_on(born, BUILT)}</span>'


def reading_time(ids):
    words = sum(len(" ".join(post(i)["paras"]).split()) for i in ids)
    m = max(1, round(words / 200))
    return "דקת קריאה" if m == 1 else f"{m} דקות קריאה"


def share_bar(path, title):
    """Share this page: the device's own share sheet where there is one, WhatsApp, Telegram, or copying the link."""
    from urllib.parse import quote
    url = SITE_URL + path
    return (f'<div class="share" data-url="{e(url)}" data-title="{e(title)}"><span class="share-label">שיתוף:</span>'
            f'<button type="button" class="share-native" hidden>שיתוף</button>'
            f'<a href="https://wa.me/?text={quote(title + " " + url)}" target="_blank" rel="noopener">וואטסאפ</a>'
            f'<a href="https://t.me/share/url?url={quote(url)}&amp;text={quote(title)}" target="_blank" rel="noopener">טלגרם</a>'
            f'<button type="button" class="share-copy">העתקת קישור</button></div>')


# ---------------------------------------------------------------- results and fixtures

def latest_results():
    """The newest result of each team, from the teams' recent_results and the weekend summaries in content.json."""
    allr = [{**x, "team": t["slug"]} for t in D["teams"] for x in t.get("recent_results", [])] + D.get("results", [])
    best = {}
    for x in allr:
        if x["team"] not in best or x["date"] > best[x["team"]]["date"]:
            best[x["team"]] = x
    order = [slug for _, rungs in LADDER for slug, *_ in rungs]
    return sorted(best.values(), key=lambda x: order.index(x["team"]))


def upcoming():
    """Each team's next game (not played yet by the build date), team by team down the academy's ladder
    (the first team, Barça Atlètic, Juvenil A...)."""
    order = [slug for _, rungs in LADDER for slug, *_ in rungs]
    games = sorted((x for x in D.get("upcoming", []) if x["date"] >= BUILT),
                   key=lambda x: (order.index(x["team"]), x["date"], x.get("time") or "99"))
    # one game per team: its next one (the later ones stay in content.json and show up once that one is played)
    return [x for k, x in enumerate(games) if k == 0 or games[k - 1]["team"] != x["team"]]


def il_time(x):
    """A game's kick-off in Israel time. The times come from Spanish sources (lapreferente, the club), in Spain's time."""
    if not x.get("time") or not x.get("date"):
        return ""
    t = datetime.datetime.fromisoformat(f'{x["date"]}T{x["time"]}').replace(tzinfo=ZoneInfo("Europe/Madrid"))
    return t.astimezone(ZoneInfo("Asia/Jerusalem")).strftime("%H:%M")


def comp_parts(comp):
    """'ליגת הכבוד, בית 3, מחזור 14' -> ('ליגת הכבוד', 'בית 3, מחזור 14'): the competition, and the round or stage."""
    a, _, b = (comp or "").partition(", ")
    return a, b


def scorers_line(x):
    """Who scored and who set them up, only where the game's record says so."""
    parts = []
    if x.get("scorers_he"):
        parts.append("כבשו: " + e(x["scorers_he"]))
    if x.get("assists_he"):
        parts.append("בישלו: " + e(x["assists_he"]))
    return f'<span class="g-meta">{" · ".join(parts)}</span>' if parts else ""


HOME_TEAMS = ("barca-atletic", "juvenil-a")   # always open on the home page; the rest open with the arrow


def games_list(games, li, r, more):
    """Barça Atlètic's and Juvenil A's games, then every other team's behind an arrow that opens them."""
    top = [x for x in games if x["team"] in HOME_TEAMS]
    rest = [x for x in games if x["team"] not in HOME_TEAMS]
    out = f'<ul class="results">{"".join(li(x, r) for x in top)}</ul>'
    if rest:
        out += (f'<details class="more-games"><summary><span>{more} <span class="num">({len(rest)})</span></span>'
                f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></summary>'
                f'<ul class="results">{"".join(li(x, r) for x in rest)}</ul></details>')
    return out


def next_games(games, r, show=5):
    """A team's coming games: the nearest ones, and the rest of the season behind an arrow."""
    top, rest = (games, []) if len(games) <= show + 1 else (games[:show], games[show:])
    out = f'<ul class="results">{"".join(upcoming_li(x, r) for x in top)}</ul>'
    if rest:
        out += (f'<details class="more-games"><summary><span>כל המשחקים עד סוף העונה <span class="num">({len(rest)})</span></span>'
                f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg></summary>'
                f'<ul class="results">{"".join(upcoming_li(x, r) for x in rest)}</ul></details>')
    return out


def result_li(x, r):
    """A played game as a scoreboard line: our team, the score in the middle, the opponent; under it the date, the
    competition and the sources. The result (win, draw, loss) is its own small tag beside the line, apart from the names."""
    a, b = (int(n) for n in x["score"].split("-"))
    res, label, word = ("w", "נ", "ניצחון") if a > b else ("l", "ה", "הפסד") if a < b else ("d", "ת", "תיקו")
    src = (f' · <a href="{TG}{x["source"]}">מקור</a>' if x.get("source") else "") + \
          (f' · <a href="{e(x["source_url"])}">{e(x["source_he"])}</a>' if x.get("source_url") else "")
    where = {True: "בבית", False: "בחוץ"}.get(x.get("home"), "")
    return (f'<li class="sb"><span class="res {res}" title="{word}"><span aria-hidden="true">{label}</span><span class="sr-only">{word}</span></span>'
            f'<span class="g-body"><span class="sb-row"><a class="g-team" href="{r}teams/{x["team"]}.html">{e(team_name(x["team"]))}</a>'
            f'<b class="num g-score sb-mid" dir="ltr">{x["score"]}</b><span class="sb-opp">{e(x["opponent_he"])}{f" <small>({where})</small>" if where else ""}</span></span>'
            f'<span class="g-meta"><time>{date_he(x["date"])}</time>{" · " + e(x["comp"]) if x.get("comp") else ""}{src}</span>{scorers_line(x)}</span></li>')


def upcoming_li(x, r):
    """A game to come, on the same scoreboard line: the kick-off time where the score will be."""
    when = e(x.get("date_he") or date_he(x["date"]))
    where = {True: "בבית", False: "בחוץ"}.get(x.get("home"), "")
    src = (f' · <a href="{e(x["source_url"])}">{e(x["source_he"])}</a>' if x.get("source_url")
           else f' · <a href="{TG}{x["source"]}">מקור</a>' if x.get("source") else "")
    mid = f'<span class="num sb-mid sb-time">{il_time(x)}</span>' if x.get("time") else '<span class="sb-mid sb-time">נגד</span>'
    return (f'<li class="sb"><span class="res next" aria-hidden="true">·</span>'
            f'<span class="g-body"><span class="sb-row"><a class="g-team" href="{r}teams/{x["team"]}.html">{e(team_name(x["team"]))}</a>'
            f'{mid}<span class="sb-opp">{e(x["opponent_he"])}{f" <small>({where})</small>" if where else ""}</span></span>'
            f'<span class="g-meta"><time>{when}</time> · {e(x["comp"])}{" · " + e(x["note_he"]) if x.get("note_he") else ""}{src}</span></span></li>')


# ---------------------------------------------------------------- home

def legend_pair(slug, boy_post, artist, lic, page):
    """One legend on the landing screen: the two photos with their credits, and the way to the review."""
    name = e(next(v["name"] for v in LEGENDS if v["slug"] == slug))
    def half(who, alt, href, credit):
        return (f'<figure class="{who}"><img src="assets/landing/{slug}-{who}.jpg" width="900" height="1250" alt="{alt}">'
                + (f'<figcaption>צילום: <a href="{href}">{e(credit)}</a></figcaption>' if credit else "") + '</figure>')
    return (half("boy", name + " בילדותו", f"{TG}{boy_post}" if boy_post else TG.rstrip("/"), SOCIAL)
            + half("man", name, page or TG.rstrip("/"), f"{artist}, {lic}" if artist else SOCIAL)
            + f'<a class="who" href="reviews/{slug}.html">{name} {ARROW}</a>')


def build_home():
    """index.html: the opening, the motto, reviews, articles and news, player of the day."""
    r = ""
    out = [head(SITE, "כל מה שקורה באקדמיה של ברצלונה, בעברית: סיקורים, כתבות ואקטואליה מלה מאסיה.", r, path="",
                data=({"@type": "WebSite", "name": SITE, "alternateName": "בארסה מאניה: לה מאסיה", "url": SITE_URL, "inLanguage": "he"}, PUBLISHER), extra=
                # the opening's four logo layers are fetched first, so the big logo is ready the moment the page shows
                '\n<link rel="preload" href="assets/logo/shield.webp" as="image" fetchpriority="high">'
                '\n<link rel="preload" href="assets/logo/captain.webp" as="image" fetchpriority="high">'
                '\n<link rel="preload" href="assets/logo/banner.webp" as="image" fetchpriority="high">'
                '\n<link rel="preload" href="assets/logo/medallion.webp" as="image" fetchpriority="high">'
                # the opening plays once a visit: on a later entry (the menu logo's too) it is not drawn at all
                '\n<script>try{var S=sessionStorage;if(S.getItem(\'intro-seen\')&&!location.hash)document.documentElement.classList.add(\'no-intro\')}catch(e){}</script>'
                f'\n<script src="assets/intro.js?v={ASSET_V}" defer></script>')]

    out.append("""<section class="intro" id="intro" aria-label="פתיחה">
  <div class="sticky">
    <div class="stage" id="stage">
      <img class="shield" src="assets/logo/shield.webp" decoding="sync" data-depth="0.25" alt="">
      <img class="captain" src="assets/logo/captain.webp" decoding="sync" data-depth="0.9" alt="">
      <img class="banner" src="assets/logo/banner.webp" decoding="sync" data-depth="1.5" alt="בארסה מאניה">
      <img class="medallion" src="assets/logo/medallion.webp" decoding="sync" data-depth="2.1" alt="לה מאסיה">
      <img class="real" src="assets/logo/medallion_real.webp" alt="" decoding="async">
    </div>
    <div class="veil" id="veil"></div>
    <div class="hint" id="hint">גללו פנימה</div>
    <button type="button" class="intro-skip" id="intro-skip">דלגו</button>
  </div>
</section>
""")
    out.append(topbar("", home=True))
    # the landing screen: a legend as a boy and as a man under the motto, and windows to the reviews and the news
    boy, man = PICKS["motto"].split(" ואתן ")
    # each half of the motto in its column: the words before it small, the boy and the man big; an arrow from one to the other
    def half(words):
        lead, last = words.rsplit(" ", 1)
        return f'<span class="duo-half"><small>{e(lead)}</small> <b>{e(last)}</b></span>'
    halves = (half(boy) + '<svg class="duo-arrow" viewBox="4 9 74 46" aria-hidden="true"><path d="M45 9 L20 32 L45 55 H29 L4 32 L29 9 Z" fill="#A50044"/><path d="M78 9 L53 32 L78 55 H62 L37 32 L62 9 Z" fill="#3867B8"/></svg> '
              + half("ואתן " + man))
    def win_review(v):
        # square crop around the face: "face" in photos.json is [centre x, centre y, crop width] as shares of the picture; the default fits the channel's posters
        pic = [f'<img src="{r}{p["src"]}" alt="" style="width:{100 / w:.1f}%;left:{50 - 100 * x / w:.1f}%;top:{50 - 100 * y * p["h"] / p["w"] / w:.1f}%">'
               for p in PHOTOS.get(rv_key(v["slug"]), [])[:1] for x, y, w in [p.get("face", [.5, .18, .42])]]
        return (f'<li><a href="reviews/{v["slug"]}.html"><span class="thumb">{pic[0] if pic else initials(v["name"])}</span>'
                f'<span><strong>{e(v["name"])}</strong><span class="meta">{e(v["group"])}</span></span><time>{date_he(post(v["id"])["date"])}</time></a></li>')
    def win_news(n):
        return (f'<li><a href="news/{n["id"]}.html"><time>{date_he(post(n["id"])["date"]).rsplit(".", 1)[0]}</time>'
                f'<strong>{e(n["title"])}</strong><span class="pill">{e(n["tag"])}</span></a></li>')
    out.append(f"""<main id="main">
<div class="unroll" id="unroll">
  <section class="band yarn land" aria-labelledby="lead-title">
      <div class="card duo">
        <h1 class="knit" id="lead-title">{halves}</h1>
        <script>(()=>{{const P={json.dumps([legend_pair(*l) for l in LANDING], ensure_ascii=False).replace('</', '<\\/')};let last=-1;
try{{last=+(localStorage.getItem('legend')??-1)}}catch(e){{}}
let i=Math.floor(Math.random()*(P.length-1));if(last<0)i=Math.floor(Math.random()*P.length);else if(i>=last)i++;
try{{localStorage.setItem('legend',i)}}catch(e){{}}
document.currentScript.insertAdjacentHTML('beforebegin',P[i])}})()</script>
        <noscript>{legend_pair(*LANDING[0])}</noscript>
      </div>
      <section class="card win win-reviews" id="reviews" aria-labelledby="win-reviews">
        <h2 id="win-reviews"><a href="reviews/index.html">סיקורים אחרונים <span class="all-link">לכל הסיקורים {ARROW}</span></a></h2>
        <ul>{"".join(win_review(v) for v in CURRENT[:4])}</ul>
      </section>
      <section class="card win win-news" aria-labelledby="win-news">
        <h2 id="win-news"><a href="news/index.html">אקטואליה <span class="all-link">לכל העדכונים {ARROW}</span></a></h2>
        <ul>{"".join(win_news(n) for n in all_news()[:6])}</ul>
      </section>
      <aside class="card bday" id="bday" aria-labelledby="bday-title" hidden>
        <h2 id="bday-title">יום הולדת היום</h2>
        <ul></ul>
      </aside>
      <script>(()=>{{const B={json.dumps(birthdays(r), ensure_ascii=False).replace('</', '<\\/')},d=new Intl.DateTimeFormat('en-CA',{{timeZone:'Asia/Jerusalem',year:'numeric',month:'2-digit',day:'2-digit'}}).format(new Date()),box=document.getElementById('bday'),T=B.filter(p=>p.b.slice(5)===d.slice(5));
if(!T.length)return box.remove();
for(const p of T){{const li=document.createElement('li'),c=document.createElement(p.h?'a':'div');if(p.h)c.href=p.h;
c.innerHTML='<span class="medal" aria-hidden="true"><b></b><img alt=""></span><span><strong></strong><span class="meta"></span></span>';
c.querySelector('b').textContent=p.a;c.querySelector('strong').textContent=p.n;c.querySelector('.meta').textContent='בן '+(d.slice(0,4)-p.b.slice(0,4))+' · '+p.t;
if(p.ph.length)c.querySelector('.medal').dataset.photos=JSON.stringify(p.ph);li.append(c);box.querySelector('ul').append(li)}}
box.hidden=false}})()</script>
  </section>
</div>
<div class="rib alt" aria-hidden="true"></div>
""")

    # results and upcoming games, and a way straight to each team
    out.append(f"""<section class="band navy" id="results" aria-labelledby="results-title">
  <div class="wrap">
    <h2 class="knit knit-l" id="results-title">תוצאות ומשחקים</h2>
    <div class="games">
      <div><h3 class="knit knit-m">תוצאות אחרונות</h3>{games_list(latest_results(), result_li, r, "לכל התוצאות")}</div>
      <div><h3 class="knit knit-m">משחקים קרובים</h3>{games_list(upcoming(), upcoming_li, r, "לכל המשחקים הקרובים")}</div>
    </div>
    <h3 class="knit knit-m teams-title">לקבוצות האקדמיה</h3>
    <nav aria-label="מעבר מהיר לקבוצות"><ul class="chips">{"".join(f'<li><a href="{r}teams/{slug}.html">{e(name)}</a></li>' for _, rungs in LADDER for slug, name, *_ in rungs)}</ul></nav>
  </div>
</section>
<div class="rib" aria-hidden="true"></div>
""")

    # articles: the main one big, the next three beside it, and the way to all of them
    out.append(f"""<section class="band grana" id="articles" aria-labelledby="articles-title">
  <div class="wrap">
    <h2 class="knit knit-l" id="articles-title">כתבות</h2>
    <div class="press">
      <div>{lead_article(PICKS['articles'][0], r)}</div>
      <div><ul class="article-list compact">{alist(PICKS['articles'][1:4], r)}</ul></div>
    </div>
    <p class="all"><a href="articles/index.html">לכל הכתבות {ARROW}</a></p>
  </div>
</section>
<div class="rib alt" aria-hidden="true"></div>
""")

    # player of the day: one review a day, the same for everyone that day; only players who are in one of the club's squads today
    pool = []
    for v in CURRENT[4:]:
        p = REVIEW_PLAYER.get(v["slug"])
        if not p:   # he has left the club
            continue
        meta = " · ".join(x for x in (team_name(p["team"]).split(" (")[0], p.get("position_he") or p.get("pos")) if x)
        pool.append({"n": v["name"], "a": initials(v["name"]), "m": meta,
                     "t": excerpt(opening(v["id"]), 320), "h": f"reviews/{v['slug']}.html", "ph": photo_set(v["slug"], r)})
    first = pool[0]
    out.append(f"""<section class="band blau" id="today" aria-labelledby="today-title">
  <div class="wrap">
    <h2 class="knit knit-l" id="today-title">שחקן היום</h2>
    <a class="today" id="today-card" href="{first['h']}">
      <span class="medal" aria-hidden="true"><b>{e(first['a'])}</b><img alt=""></span>
      <span class="today-body">
        <strong class="knit knit-xl">{e(first['n'])}</strong>
        <span class="meta">{e(first['m'])}</span>
        <span class="today-text">{e(first['t'])}</span>
        <span class="more">לסיקור המלא {ARROW}</span>
      </span>
    </a>
  </div>
</section>
<script>(()=>{{const P={json.dumps(pool, ensure_ascii=False).replace('</', '<\\/')},p=P[Math.floor((Date.now()/864e5)-new Date().getTimezoneOffset()/1440)%P.length],c=document.getElementById('today-card');
c.href=p.h;c.querySelector('.medal b').textContent=p.a;c.querySelector('strong').textContent=p.n;c.querySelector('.meta').textContent=p.m;c.querySelector('.today-text').textContent=p.t;if(p.ph.length)c.querySelector('.medal').dataset.photos=JSON.stringify(p.ph)}})()</script>
</main>
""")
    out.append(footer(r))
    (ROOT / "index.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- reviews

def news_li(it, n, r):
    d = post(it["id"])
    tag_cls = "tag grana" if it["tag"] in ("קבוצה בוגרת", "נבחרות") else "tag"
    return f"""<li style="--i:{n}"{text_tags([it['id']], it['tag'])}><a href="{r}news/{it['id']}.html">
  <p class="meta"><span class="{tag_cls}">{e(it['tag'])}</span><time>{date_he(d['date'])}</time></p>
  <h3>{e(it['title'])}</h3>
  <p>{e(excerpt(opening(it['id']), 200))}</p>
</a></li>"""


def build_articles_index():
    """articles/index.html, a library: every article, newest first, in one even grid (four a row, three or two on a tablet,
    one on a phone); each a 4:5 picture, the headline under it, the date and reading time. The filter bar (team,
    player, month, a search in the headlines) is the same as before (site.js, .lfilter)."""
    r = "../"
    arts = PICKS["articles"]
    def item(a, k):
        ids = [a["id"], *a.get("parts", [])]
        pic = article_pic(a, r)
        lazy = "" if k < 4 else ' loading="lazy"'
        if pic and .7 <= pic["w"] / pic["h"] <= .9:   # the channel's own 4:5 (or near it): fills the frame
            img = (f'<span class="al-pic"><img class="al-front al-fill" src="{r + webp_of(pic["s"][len(r):])}" alt="" width="{pic["w"]}" height="{pic["h"]}"{lazy} decoding="async"></span>')
        elif pic:   # another shape: the whole picture in the 4:5 frame, nothing cut; the same picture, soft, fills the rest
            src = r + webp_of(pic["s"][len(r):])
            img = (f'<span class="al-pic"><img class="al-back" src="{src}" alt="" width="{pic["w"]}" height="{pic["h"]}"{lazy} decoding="async" aria-hidden="true">'
                   f'<img class="al-front" src="{src}" alt="" width="{pic["w"]}" height="{pic["h"]}"{lazy} decoding="async"></span>')
        else:     # no picture of its own: the page's logo on the frame in the club's colours
            img = (f'<span class="al-pic al-nopic" aria-hidden="true"><img class="al-logo" src="{r}assets/logo/full-hd.webp" alt="" width="564" height="640"'
                   f'{lazy} decoding="async"></span>')
        d = post(a["id"])["date"]
        return (f'<li class="ar-item"{text_tags(ids)} data-title="{e(a["title"])}"><a class="al-link" href="{r}articles/{a["slug"]}.html">{img}'
                f'<h2 class="al-title">{e(a["title"])}</h2>'
                f'<span class="al-meta"><time datetime="{d}">{date_he(d)}</time><span aria-hidden="true">·</span><span>{reading_time(ids)}</span></span></a></li>')
    out = [head("כתבות", "הכתבות הארוכות על לה מאסיה: ניתוחים, סיכומים ורקע על השחקנים והקבוצות של האקדמיה.", r, path="articles/"), topbar(r, "articles")]
    flt = text_filter(".ar-item", [([a["id"], *a.get("parts", [])], "") for a in arts])
    flt = flt.replace('<form class="tfilter lfilter"', '<form class="lfilter ar-filter"', 1).replace(
        '</select></label></form>', '</select></label><label class="ar-q">חיפוש<input type="search" name="q" placeholder="בכותרות" autocomplete="off"></label></form>', 1)
    out.append(f"""<main id="main" class="ar al">
<section class="band al-top" aria-labelledby="ar-title"><div class="wrap">
  <h1 class="al-h1" id="ar-title">כתבות <span class="al-count num">{len(arts)}</span></h1>
</div></section>
<section class="band ar-stream" aria-label="כל הכתבות"><div class="wrap">
  {flt}
  <ul class="al-grid">{"".join(item(a, k) for k, a in enumerate(arts))}</ul>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "articles/index.html").write_text("".join(out), encoding="utf-8")


# ---- the news feed: what kind of update each item is, and where it comes from
NEWS_TYPES = json.loads((ROOT / "data/news_types.json").read_text(encoding="utf-8"))["items"]
NEWS_KINDS = {   # key: (name, the icon's path on a 24 grid)
    "transfer": ("העברות וחוזים", "M4 8h14M14 4l4 4-4 4M20 16H6M10 12l-4 4 4 4"),
    "injury": ("פציעות והחלמה", "M9 4h6v5h5v6h-5v5H9v-5H4V9h5z"),
    "game": ("משחקים ותוצאות", "M4 6h16v12H4zM12 6v12M4 10h2.5v4H4M20 10h-2.5v4H20"),
    "quote": ("ראיונות וציטוטים", "M4 5h16v11h-9l-4 4v-4H4zM8 9h8M8 12.5h5"),
    "promo": ("קידום שחקנים", "M4 20v-5h5v-5h5V5h6M16 5h4v4"),
    "general": ("חדשות כלליות", "M5 4h14v16H5zM8.5 8h7M8.5 12h7M8.5 16h4"),
}
NEWS_STATUS = {"official": "הודעה רשמית", "report": "דיווח", "rumour": "שמועה"}
# for an item added after data/news_types.json was last filled: a kind only where the words are plain, else "general"
NEWS_WORDS = [("injury", r"פציע|פצוע|נפצע|החלמה|ניתוח|קרע ב"), ("transfer", r"חוזה|חוזהו|חוזים|להחתים|החתמ|השאלה|להשאיל|מעבר ל|סעיף השחרור|מעוניינ"),
              ("game", r"סיום המשחק|ניצחון|מנצח|מפסיד|תיקו|הוגרל|מחזור"), ("promo", r"הופעת הבכורה|זימון|מתאמן עם הקבוצה הבוגרת|להתאמן עם הקבוצה הבוגרת"),
              ("quote", r"^[^\n:]{3,60}:\s*[\"'״”“]")]


def news_info(it):
    """An item's kind, and its status and source where the post states them. Never a guess about a source: without one, there is none."""
    known = NEWS_TYPES.get(str(it["id"]))
    if known:
        return known
    first = it["title"] + "\n" + post(it["id"])["paras"][0]
    return {"kind": next((k for k, rx in NEWS_WORDS if re.search(rx, first, re.M)), "general")}


def news_icon(kind):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{NEWS_KINDS[kind][1]}"/></svg>'


def news_thumb(i):
    """A small copy (240 px wide) of an item's first photo, made once; None for an item with no photo."""
    from PIL import Image, ImageOps
    src = next(iter(sorted((ROOT / "assets/news").glob(f"{i}-*.jpg"))), None)
    if not src:
        return None
    small = src.with_name(src.stem + "-s.webp")
    if not small.exists():
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        im.thumbnail((240, 400))
        im.save(small, "WEBP", quality=80, method=6)
    return f"assets/news/{small.name}"


def build_news_index():
    """news/index.html: the updates as a feed, day by day, newest first: a thin line with an icon for each kind of update,
    the words, and a small photo where the post has one. A row opens in a side panel (assets/news.js), which reads the full
    texts from assets/news.json; without JS it leads to the item's own page. Rows after the first ones wait (.nf-later)."""
    from PIL import Image
    from itertools import groupby
    r, first = "../", 20
    items = all_news()
    days = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]
    names = {x["id"]: x["name_he"] for x in PDB}
    order = {x["id"]: k for k, x in enumerate(PDB)}
    texts, feed, k = {}, [], 0
    for day, group in groupby(items, key=lambda it: post(it["id"])["date"]):
        rows, start = [], k
        for it in group:
            i, info, thumb = it["id"], news_info(it), news_thumb(it["id"])
            kind, src = info["kind"], info.get("source", "")
            status = NEWS_STATUS.get(info.get("status"), "")
            origin = " · ".join(x for x in (status, src) if x)
            pics = []
            for f in sorted((ROOT / "assets/news").glob(f"{i}-*.jpg")):
                w, h = Image.open(f).size
                pics.append({"s": r + webp_of(f"assets/news/{f.name}"), "w": w, "h": h})
            who = sorted((h[8:-5] for h in mentions([i]) if h.startswith("players/")), key=lambda p: order.get(p, 9999))
            texts[i] = {"b": linkify(paras(i), r)[0], "p": pics, "w": [[names[p], f"{r}players/{p}.html"] for p in who if p in names],
                        "s": src, "st": status, "u": f"{SITE_URL}news/{i}.html", "tg": f"{TG}{i}"}
            img = f'<img class="nf-thumb" src="{r}{thumb}" alt="" width="80" height="100" loading="{"eager" if k < 4 else "lazy"}" decoding="async">' if thumb else ""
            rows.append(f'<li class="nf-item{" nf-later" if k >= first else ""}" data-id="{i}" data-kind="{kind}"{text_tags([i], it["tag"])} data-title="{e(it["title"])}">'
                        f'<a class="nf-row" href="{i}.html"><span class="nf-icon">{news_icon(kind)}</span><span class="nf-text">'
                        f'<span class="nf-meta"><b>{e(it["tag"])}</b><span class="nf-kind">{NEWS_KINDS[kind][0]}</span>{f"<span class=nf-origin>{e(origin)}</span>" if origin else ""}</span>'
                        f'<strong class="nf-title">{e(it["title"])}</strong><span class="nf-sum">{e(excerpt(opening(i), 220))}</span></span>{img}'
                        f'<svg class="nf-go" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></a></li>')
            k += 1
        d = datetime.date.fromisoformat(day)
        label = ("שבת" if d.weekday() == 5 else f"יום {days[d.weekday()]}") + f", {d.day} ב{HE_MONTHS[d.month - 1]}" + (f" {d.year}" if day[:4] != BUILT[:4] else "")
        feed.append(f'<section class="nf-day{" nf-later" if start >= first else ""}" aria-labelledby="d{day}"><h2 class="nf-date" id="d{day}"><time datetime="{day}">{label}</time></h2><ol>{"".join(rows)}</ol></section>')
    blob = json.dumps(texts, ensure_ascii=False, separators=(",", ":"))
    (ROOT / "assets/news.json").write_text(blob, encoding="utf-8")
    stamp = lambda b: hashlib.sha1(b).hexdigest()[:8]
    ver = {f: stamp((ROOT / f"assets/{f}").read_bytes()) for f in ("news.css", "news.js", "news.json")}
    fields = text_filter(".nf-item", [([it["id"]], it["tag"]) for it in items]).split('aria-label="סינון">', 1)[1].split("</form>", 1)[0]
    kinds = "".join(f'<button type="button" class="nf-k" data-kind="{key}" aria-pressed="false">{news_icon(key)}<span>{n}</span></button>' for key, (n, _) in NEWS_KINDS.items())
    opts = "".join(f'<option value="{key}">{n}</option>' for key, (n, _) in NEWS_KINDS.items())
    ico = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>'
    out = [head("אקטואליה", "העדכונים הקצרים מלה מאסיה: תוצאות, זימונים, פציעות והעברות, מהחדש לישן.", r, path="news/",
                extra=f'<link rel="stylesheet" href="{r}assets/news.css?v={ver["news.css"]}">'), topbar(r, "news")]
    out.append(f"""<main id="main" class="nf" data-texts="{r}assets/news.json?v={ver['news.json']}"><div class="wrap nf-wrap" data-filter-box>
  <h1 class="nf-h1">אקטואליה</h1>
  <div class="nf-rail">
    <form class="lfilter nf-form" data-items=".nf-item" data-groups=".nf-day" aria-label="סינון העדכונים">
      <div class="nf-bar"><label class="nf-q">{ico("M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13zM15.5 15.5 20 20")}<input type="search" name="q" placeholder="חיפוש בעדכונים" aria-label="חיפוש בעדכונים" autocomplete="off" enterkeyhint="search"></label>
        <button type="button" class="nf-more" aria-expanded="false" aria-controls="nf-fields">{ico("M4 7h16M7 12h10M10 17h4")}<span>סינון</span><b hidden></b></button></div>
      <div class="nf-kinds" role="group" aria-label="סוג העדכון"><button type="button" class="nf-k" data-kind="" aria-pressed="true"><span>הכל</span></button>{kinds}</div>
      <div class="nf-fields" id="nf-fields">{fields}</div>
      <select name="kind" hidden aria-hidden="true" tabindex="-1"><option value=""></option>{opts}</select>
    </form>
    <p class="lf-status"><span class="lf-count" aria-live="polite"></span> <button type="button" class="lf-reset" hidden>איפוס הסינון</button></p>
  </div>
  <div class="nf-feed">
    <p class="lnone nf-none" hidden>אין פריטים שמתאימים לסינון.</p>
    {"".join(feed)}
    <button type="button" class="nf-load" hidden>עדכונים קודמים</button>
  </div>
</div>
<dialog class="nf-panel" id="nf-panel" aria-labelledby="nf-ptitle">
  <div class="nf-phead"><button type="button" class="nf-pbtn" data-go="-1" aria-label="העדכון הקודם ברשימה">{ico("M9 6l6 6-6 6")}</button><button type="button" class="nf-pbtn" data-go="1" aria-label="העדכון הבא ברשימה">{ico("M15 6l-6 6 6 6")}</button>
    <span class="nf-pos num" dir="ltr" aria-live="polite"></span><button type="button" class="nf-pbtn nf-close" aria-label="סגירה">{ico("M6 6l12 12M18 6L6 18")}</button></div>
  <article class="nf-pbody" tabindex="-1"></article>
</dialog>
</main>
<script src="{r}assets/news.js?v={ver['news.js']}" defer></script>""")
    out.append(footer(r))
    (ROOT / "news/index.html").write_text("".join(out), encoding="utf-8")


_RP = None


class _ReviewPlayers(dict):
    """review slug -> the player in players.json it is about (worked out once, on first use)."""
    def get(self, k, d=None):
        global _RP
        if _RP is None:
            _RP = {}
            for y in PDB:
                w = review_of_player(y)
                if w:
                    _RP.setdefault(w["slug"], y)
            for w in REVIEWS:   # an older review of the same player points to him too
                if w["slug"] in NEWER and NEWER[w["slug"]]["slug"] in _RP:
                    _RP.setdefault(w["slug"], _RP[NEWER[w["slug"]]["slug"]])
        return _RP.get(k, d)


REVIEW_PLAYER = _ReviewPlayers()


def rv_key(slug):
    """The photo key for a review's own pages and lists: the channel's poster for that review where photos.json keeps one
    apart ("review/<slug>"), so the player's own photo can be another everywhere else."""
    return f"review/{slug}" if PHOTOS.get(f"review/{slug}") else slug


def rv_kind(v):
    """Which shelf a review is on: current (the academy's players), failed (the talents who did not make it), legends."""
    return "legends" if v.get("legend") else "failed" if v in FAILED else "current"


RV_KIND_HE = {"current": "שחקני האקדמיה", "failed": "הכשרונות שנכשלו", "legends": "אגדות"}


def rv_pic(slug, r, alt="", eager=False, small=False):
    """The review's picture in a 4:5 frame: the photo nearest that shape; one that is not close to it is shown whole
    (contain), so nothing written on it is cut; a close one fills the frame."""
    ps = PHOTOS.get(rv_key(slug), [])
    if not ps:
        return '<span class="rv-pic rv-none" aria-hidden="true"></span>'
    p = min(ps, key=lambda q: abs(q["w"] / q["h"] - .8))
    ratio = p["w"] / p["h"]
    fit = "fill" if .7 <= ratio <= .9 else "whole"
    return (f'<span class="rv-pic {fit}"><img src="{thumb(r + p["src"]) if small else r + webp_of(p["src"])}" width="{p["w"]}" height="{p["h"]}" alt="{e(alt)}"'
            f'{"" if eager else " loading=\"lazy\""} decoding="async"></span>')


def webp_of(src):
    """The .webp beside a photo, where the build made one."""
    w = re.sub(r"\.(jpe?g|png)$", ".webp", src)
    return w if (ROOT / w).exists() else src


def rv_facts(v):
    """What the site holds about the player of a review, as (label, value) pairs: team, position, year of birth;
    for a legend his position and his years in the first team and at La Masia."""
    x = REVIEW_PLAYER.get(v["slug"])
    if x:
        born = x.get("born") or ""
        out = [("קבוצה", "הקבוצה הבוגרת" if x["team"] == "first-team" else team_name(x["team"])), ("עמדה", x.get("position_he") or x["pos"])]
        if len(born) >= 4 and x["id"] not in NO_BIRTHDATE:
            out.append(("שנתון", born[:4]))
        return [(k, val) for k, val in out if val]
    leg = next((l for l in D["legends"] if l["name_he"] == v["name"]), None)
    if leg:
        return [(k, val) for k, val in (("עמדה", leg.get("pos_he", "")), ("בקבוצה הראשונה", leg.get("years", "")), ("בלה מאסיה", leg.get("masia", ""))) if val]
    return []


def mcard(v, r, eager=False):
    """A review's card: the picture (4:5), the name large, what the site holds about him, the date. The whole card is the link."""
    d = post(v["id"])
    x = REVIEW_PLAYER.get(v["slug"])
    facts = rv_facts(v)
    meta = " · ".join(e(val) for _, val in facts)
    born = (x or {}).get("born") or ""
    attrs = (f' data-team="{x["team"] if x else ""}" data-year="{born[:4] if x and x["id"] not in NO_BIRTHDATE else ""}"'
             f' data-group="{e(v.get("group", ""))}" data-date="{d["date"]}" data-name="{e(v["name"])}"')
    return (f'<li class="rv-card {rv_kind(v)}"{attrs}><a href="{r}reviews/{v["slug"]}.html">{rv_pic(v["slug"], r, eager=eager)}'
            f'<span class="rv-text"><strong class="rv-name">{e(v["name"])}</strong>{f"<span class=rv-meta>{meta}</span>" if meta else ""}'
            f'<time datetime="{d["date"]}">{date_he(d["date"])}</time></span></a></li>')


def build_reviews_index():
    """reviews/index.html, a magazine: the four latest reviews on top (the newest large); then the three shelves as tabs
    (the academy's players, the talents who did not make it, the legends), with a search by name, a sort by date and,
    for the academy's players, filters by team, year and position and a view by position."""
    r = "../"
    latest = sorted(LISTED, key=lambda v: post(v["id"])["date"], reverse=True)[:4]
    lead, rest = latest[0], latest   # the large frame turns through every review (site.js); beside it, the four latest
    def slide(v):   # one review for the large frame, as the script builds it
        ps = PHOTOS.get(rv_key(v["slug"]), [])
        q = min(ps, key=lambda q: abs(q["w"] / q["h"] - .8)) if ps else None
        dt = post(v["id"])["date"]
        return {"h": f'{v["slug"]}.html', "n": v["name"], "k": rv_kind(v), "kh": RV_KIND_HE[rv_kind(v)],
                "m": " · ".join(val for _, val in rv_facts(v)), "d": date_he(dt), "dt": dt,
                **({"s": r + webp_of(q["src"]), "w": q["w"], "hh": q["h"], "f": "fill" if .7 <= q["w"] / q["h"] <= .9 else "whole"} if q else {})}
    deck = json.dumps([slide(v) for v in LISTED], ensure_ascii=False).replace("</", "<\\/")
    ld = post(lead["id"])
    lead_facts = rv_facts(lead)
    def mini(v):
        meta = " · ".join(e(val) for _, val in rv_facts(v))
        dt = post(v["id"])["date"]
        return (f'<li class="rv-mini {rv_kind(v)}"><a href="{r}reviews/{v["slug"]}.html">{rv_pic(v["slug"], r, small=True)}'
                f'<span class="rv-text"><span class="rv-kind">{RV_KIND_HE[rv_kind(v)]}</span><strong class="rv-name">{e(v["name"])}</strong>'
                f'{f"<span class=rv-meta>{meta}</span>" if meta else ""}<time datetime="{dt}">{date_he(dt)}</time></span></a></li>')
    side = "".join(mini(v) for v in rest)
    teams = [sl for _, rungs in LADDER for sl, *_ in rungs if any((REVIEW_PLAYER.get(v["slug"]) or {}).get("team") == sl for v in CURRENT)]
    years = sorted({(REVIEW_PLAYER.get(v["slug"]) or {}).get("born", "")[:4] for v in CURRENT} - {""}, reverse=True)
    def grid(vs):
        return f'<ul class="rv-grid">{"".join(mcard(v, r) for v in sorted(vs, key=lambda v: post(v["id"])["date"], reverse=True))}</ul>'
    out = [head("סיקורים", "סיקורי שחקנים של לה מאסיה: מאיפה הגיעו ואיך צמחו באקדמיה.", r, path="reviews/"), topbar(r, "reviews")]
    out.append(f"""<main id="main" class="rv">
<section class="band navy page-head rv-top"><div class="wrap">
  <h1 class="knit knit-xl">סיקורים</h1>
  <section class="rv-latest" aria-labelledby="rv-latest-t">
    <h2 class="rv-label" id="rv-latest-t">מבחר סיקורים</h2>
    <div class="rv-latest-grid">
      <div class="rv-deck" aria-roledescription="קרוסלה" aria-label="כל הסיקורים, בסדר אקראי">
      <article class="rv-lead {rv_kind(lead)}" aria-live="off"><a href="{r}reviews/{lead['slug']}.html">{rv_pic(lead['slug'], r, eager=True)}
        <span class="rv-text"><span class="rv-kind">{RV_KIND_HE[rv_kind(lead)]}</span><strong class="rv-name">{e(lead['name'])}</strong>
        {f'<span class="rv-meta">{" · ".join(e(val) for _, val in lead_facts)}</span>' if lead_facts else ''}
        <time datetime="{ld['date']}">{date_he(ld['date'])}</time></span></a></article>
      <div class="rv-deck-ctl" hidden>
        <button type="button" class="rv-prev" aria-label="הסיקור הקודם"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>
        <span class="rv-count num" dir="ltr" aria-live="polite"></span>
        <button type="button" class="rv-next" aria-label="הסיקור הבא"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>
        <button type="button" class="rv-pause" aria-pressed="false">עצירה</button>
      </div>
      <script type="application/json" class="rv-deck-data">{deck}</script>
      </div>
      <section class="rv-side-wrap" aria-labelledby="rv-side-t"><h3 class="rv-side-title" id="rv-side-t">הסיקורים האחרונים</h3>
      <ol class="rv-side">{side}</ol></section>
    </div>
  </section>
  <nav class="tabs rv-tabs" aria-label="סוג הסיקורים"><ul class="chips">
    <li><a href="#current" data-tab="current">שחקני האקדמיה <span class="num">{len(CURRENT)}</span></a></li>
    <li><a href="#failed" data-tab="failed" title="{e(PICKS["review_failed"])}">הכשרונות שנכשלו <span class="num">{len(FAILED)}</span></a></li>
    <li><a href="#legends" data-tab="legends">אגדות <span class="num">{len(LEGENDS)}</span></a></li>
  </ul></nav>
  <form class="rv-tools" id="rv-tools" role="search" aria-label="חיפוש ומיון סיקורים">
    <label class="grow">חיפוש<input type="search" name="q" placeholder="שם שחקן" autocomplete="off"></label>
    <label>מיון<select name="sort"><option value="new">מהחדש לישן</option><option value="old">מהישן לחדש</option></select></label>
    <label data-only="current">קבוצה<select name="team"><option value="">כל הקבוצות</option>{"".join(f'<option value="{sl}">{e("הקבוצה הבוגרת" if sl == "first-team" else team_name(sl))}</option>' for sl in teams)}</select></label>
    <label data-only="current">שנתון<select name="year"><option value="">כל השנתונים</option>{"".join(f"<option>{y}</option>" for y in years)}</select></label>
    <label data-only="current">עמדה<select name="group"><option value="">כל העמדות</option>{"".join(f"<option>{e(g)}</option>" for g in GROUPS)}</select></label>
    <fieldset class="rv-view" data-only="current"><legend>תצוגה</legend>
      <label><input type="radio" name="view" value="groups" checked><span>לפי עמדות</span></label>
      <label><input type="radio" name="view" value="all"><span>כל הסיקורים</span></label>
    </fieldset>
  </form>
  <p class="lf-status rv-status"><span class="lf-count" aria-live="polite"></span> <button type="button" class="lf-reset" hidden>איפוס הסינון</button></p>
</div></section>
<div class="tab-panel rv-panel current" id="current">
<section class="band yarn" aria-labelledby="cur-title"><div class="wrap">
  <h2 class="rv-h2" id="cur-title">שחקני האקדמיה בהווה ובעבר</h2>
  <div id="cur-list" class="rv-groups">
  {''.join(f'<section class="rv-block" data-group="{e(g)}"><h3 class="rv-group">{e(g)}</h3>{grid([x for x in CURRENT if x["group"] == g])}</section>' for g in GROUPS)}
  </div>
  <p class="tnone rv-none-msg" hidden>אין סיקורים שמתאימים לחיפוש.</p>
</div></section>
</div>
<div class="tab-panel rv-panel failed" id="failed">
<section class="band yarn" aria-labelledby="fail-title"><div class="wrap">
  <h2 class="rv-h2" id="fail-title">{e(PICKS["review_failed"])}</h2>
  {grid(FAILED)}
  <p class="tnone rv-none-msg" hidden>אין סיקורים שמתאימים לחיפוש.</p>
</div></section>
</div>
<div class="tab-panel rv-panel legends" id="legends">
<section class="band yarn" aria-labelledby="leg-title"><div class="wrap">
  <h2 class="rv-h2" id="leg-title">אגדות</h2>
  {grid(LEGENDS)}
  <p class="tnone rv-none-msg" hidden>אין סיקורים שמתאימים לחיפוש.</p>
</div></section>
</div>
</main>""")
    out.append(footer(r))
    (ROOT / "reviews").mkdir(exist_ok=True)
    (ROOT / "reviews/index.html").write_text("".join(out), encoding="utf-8")


def build_review(v):
    """reviews/<slug>.html, a magazine piece: the main photo beside the name, the date and what the site holds about him;
    the text as posted, in a column for reading; then more reviews from the same position or shelf."""
    r = "../"
    d = post(v["id"])
    p = PLAYERS.get(v.get("player"))
    x = PDB_ID.get(p["slug"]) if p else next((y for y in PDB if review_of_player(y) is v), None)
    kind = rv_kind(v)
    facts = rv_facts(v)
    notes = ""
    # the same player reviewed again later: each review points to the other
    if v["slug"] in NEWER:
        w = NEWER[v["slug"]]
        notes += f'<p class="note">יש סיקור חדש יותר על {e(v["name"])}: <a href="{r}reviews/{w["slug"]}.html">הסיקור מ-{date_he(post(w["id"])["date"])}</a></p>'
    if v["slug"] in OLDER:
        w = OLDER[v["slug"]]
        notes += f'<p class="note">סיקור קודם על {e(v["name"])}: <a href="{r}reviews/{w["slug"]}.html">הסיקור מ-{date_he(post(w["id"])["date"])}</a></p>'
    # more: the same position first (for the academy's players), then the rest of the shelf; newest first
    shelf = {"current": CURRENT, "failed": FAILED, "legends": LEGENDS}[kind]
    same = [m for m in shelf if m is not v and m["name"] != v["name"] and kind == "current" and m.get("group") == v.get("group")]
    others = [m for m in shelf if m is not v and m["name"] != v["name"] and m not in same]
    bydate = lambda ms: sorted(ms, key=lambda m: post(m["id"])["date"], reverse=True)
    more = (bydate(same) + bydate(others))[:4]
    more_title = f"עוד סיקורים: {v['group']}" if kind == "current" and same else f"עוד מ{RV_KIND_HE[kind]}" if kind != "current" else "עוד סיקורים"
    rtitle = f"סיקור: {v['name']}" + (f" ({d['date'][:4]})" if sum(1 for w in REVIEWS if w["name"] == v["name"]) > 1 else "")
    out = [head(rtitle, f"סיקור: {v['name']}. {excerpt(opening(v['id']), 110)}", r, path=f"reviews/{v['slug']}.html", image=first_src(rv_key(v["slug"])), kind="article",
                data=({"@type": "Article", "headline": f"סיקור: {v['name']}", "datePublished": d["date"], "inLanguage": "he", "author": PUBLISHER, "publisher": PUBLISHER,
                       **({"image": SITE_URL + first_src(rv_key(v["slug"]))} if first_src(rv_key(v["slug"])) else {})},
                      crumbs_ld(("סיקורים", "reviews/"), (v["name"], f"reviews/{v['slug']}.html")))),
           topbar(r, "reviews")]
    dl = "".join(f"<div><dt>{k}</dt><dd>{e(val)}</dd></div>" for k, val in facts)
    page = f'<div><dt>עמוד השחקן</dt><dd><a href="{r}players/{x["id"]}.html">{e(x["name_he"])}</a></dd></div>' if x else ""
    out.append(f"""<main id="main" class="rv">
<article class="rv-article {kind}">
<header class="band navy rv-head"><div class="wrap rv-head-grid">
  <div class="rv-head-text">
    <p class="crumbs"><a href="{r}reviews/index.html">סיקורים</a> / <a href="{r}reviews/index.html#{kind}">{RV_KIND_HE[kind]}</a></p>
    <h1 class="rv-title">{e(v['name'])}</h1>
    <p class="rv-dateline"><time datetime="{d['date']}">{date_he(d['date'])}</time> · {reading_time([v['id'], *v.get('parts', [])])}</p>
    {f'<dl class="rv-facts">{dl}{page}</dl>' if dl or page else ''}
    {notes}
  </div>
  <div class="rv-head-pic">{photo(rv_key(v['slug']), r, v['name'])}</div>
</div></header>
<div class="band yarn rv-body">
  <div class="wrap prose rv-prose">{linkify(''.join(paras(i) for i in [v['id'], *v.get('parts', [])]), r, f"reviews/{v['slug']}.html")[0]}{tg_link(v['id'])}{"" if v.get("legend") or v in FAILED else related_block([v['id'], *v.get('parts', [])], r, f"reviews/{v['slug']}.html")}{"" if v.get("legend") or v in FAILED else timeline(v["name"], r) or timeline(next((k for k, x in ROSTER_REVIEW.items() if x == v["slug"]), ""), r)}{share_bar(f"reviews/{v['slug']}.html", v['name'])}</div>
</div>
</article>
<section class="band yarn2 rv-more" aria-labelledby="more-title"><div class="wrap">
  <h2 class="rv-h2" id="more-title">{e(more_title)}</h2>
  <ul class="rv-grid">{''.join(mcard(m, r) for m in more)}</ul>
  <p class="il-more rv-all"><a href="{r}reviews/index.html#{kind}">לכל הסיקורים {ARROW}</a></p>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / f"reviews/{v['slug']}.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- players

# ---------------------------------------------------------------- profiles: a page for every player in players.json

NO_BIRTHDATE = {"omri-weiss-sharabi"}   # kept off his page, as before


def person_ld(x):
    """A player for search engines: name, the team, the position. No birth date or other personal details (most are minors)."""
    team = "הקבוצה הבוגרת" if x["team"] == "first-team" else team_name(x["team"])
    person = {"@type": "Person", "name": x["name_he"], **({"alternateName": x["name_lat"]} if x.get("name_lat") else {}),
              "jobTitle": f'שחקן כדורגל, {x.get("position_he") or x["pos"]}'.rstrip(", "), "memberOf": {"@type": "SportsTeam", "name": f"FC Barcelona · {team}"},
              "url": SITE_URL + f"players/{x['id']}.html"}
    return ({"@type": "ProfilePage", "mainEntity": person}, crumbs_ld(("קבוצות", "teams/"), (team, f"teams/{x['team']}.html"), (x["name_he"], f"players/{x['id']}.html")))


def fav_tools(pid, r):
    """On a player's page: follow him (a star kept on the device) and compare him with others."""
    return (f'<p class="ptools"><button type="button" class="fav" data-fav="{pid}" aria-pressed="false">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/></svg><span>מעקב</span></button>'
            f'<a class="lbtn-s" href="{r}compare.html?a={pid}">להשוואה</a> <a class="lbtn-s" href="{r}favorites.html">השחקנים שלי</a></p>')


def pdb_by_name(name):
    """The one player in players.json with this name, or None (no one, or two players share it)."""
    found = [x for x in PDB if x["name_he"] == name]
    return found[0] if len(found) == 1 else None


def review_of_player(x):
    """The review about this player, if the channel wrote one (matched by his page, by hand, or by a name only he has)."""
    if x.get("page") in REVIEW_OF:
        return REVIEW_OF[x["page"]]
    slug = ROSTER_REVIEW.get(x["name_he"]) or SQUAD_REVIEW.get(x["name_he"])
    if not slug and pdb_by_name(x["name_he"]):
        slug = next((v["slug"] for v in LISTED if v["name"] == x["name_he"] and v not in LEGENDS and v not in FAILED), None)
    return next((v for v in REVIEWS if v["slug"] == slug), None) if slug else None


def arrival_of(x):
    """The transfer that brought him to the academy, if the transfers page has it: (club, window)."""
    for w in D["transfer_windows"]:
        for m in w["arrivals"]:
            if m["name_he"] == x["name_he"] and m.get("club_he"):
                return m["club_he"], w["window_he"]
    return None


def player_photo_key(x):
    v = review_of_player(x)
    return next((k for k in (x.get("page"), v and v["slug"], x["id"], x["name_he"]) if k and PHOTOS.get(k)), None)


def player_facts(x, r):
    """The facts the site holds about a player, as a list; a fact it does not hold is left out, never guessed."""
    rows, t = fact_rows(x, r)
    src = f'<p class="note">{e(t["src"])}</p>' if t else ""
    return (f'<section class="pfacts" aria-labelledby="facts-{x["id"]}"><h2 class="knit knit-m" id="facts-{x["id"]}">פרטים</h2>'
            f'<dl>{"".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows)}</dl>{src}</section>')


def fact_rows(x, r):
    """(label, html) pairs for what the site holds about a player, and his Transfermarkt record ({} when it has none)."""
    t = tm_of(x["team"], x["name_he"])
    tm_pos = t.get("tm_pos") if TM_GROUP.get(t.get("tm_pos")) == x["pos"] else ""
    rows = []
    pos = x.get("position_he") or tm_pos or x["pos"]
    if pos:
        rows.append(("עמדה", e(pos)))
    if x["team"] in NUMBERED and x.get("number") is not None:
        rows.append(("מספר חולצה", f'<span class="num">{x["number"]}</span>'))
    born = x.get("born") or t.get("born") or ""
    if len(born) == 10 and x["id"] not in NO_BIRTHDATE:
        rows.append(("נולד", f'<span class="num">{date_he(born)}</span>{age_span(born)}'))
    for label, key in (("לאום", "nat"), ("רגל חזקה", "foot"), ("גובה", "height")):
        if t.get(key):
            rows.append((label, e(t[key])))
    team = "הקבוצה הבוגרת" if x["team"] == "first-team" else team_name(x["team"])
    rows.append(("קבוצה", f'<a href="{r}teams/{x["team"]}.html">{e(team)}</a>'))
    arr = arrival_of(x)
    if arr:
        rows.append(("הגיע מ", f'{e(arr[0])} <span class="muted">({e(arr[1])})</span>'))
    if t.get("joined"):
        rows.append(("בקבוצה מאז", f'<span class="num">{t["joined"]}</span>'))
    if t.get("contract"):
        rows.append(("חוזה עד", f'<span class="num">{t["contract"]}</span>'))
    return rows, t


# ---- a player's page (assets/player.css, player.js): one template for every player in players.json
CUTOUTS = json.loads((ROOT / "data/cutouts.json").read_text(encoding="utf-8")) if (ROOT / "data/cutouts.json").exists() else {}
ARROW_R, ARROW_L = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>', '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>'


def wide_pic(p, r, ratio, face=None, at=.46):
    """A photo in a wide frame, filled and never stretched: the crop is set by the face where photos.json marks it (else a
    little above the middle), so a head is not cut."""
    vis = (p["w"] / p["h"]) / ratio   # the share of its height that shows
    y = 0
    if vis < 1:
        cy = (p.get("face") or face or (.5, .27))[1]
        y = max(0, min(1, (cy - vis * at) / (1 - vis)))
    return (f'<img src="{r + webp_of(p["src"])}" alt="" width="{p["w"]}" height="{p["h"]}" loading="lazy" decoding="async" '
            f'style="object-position:50% {y * 100:.0f}%" onerror="this.remove()">')


def text_photo(href, ratio=16 / 9):
    """The photo of a review, an article or a news item (its page's address), the nearest to the frame's shape, or None."""
    kind, slug = href[:-5].split("/")
    if kind == "news":
        from PIL import Image
        src = next(iter(sorted((ROOT / "assets/news").glob(f"{slug}-*.jpg"))), None)
        if not src:
            return None
        w, h = Image.open(src).size
        return {"src": f"assets/news/{src.name}", "w": w, "h": h}
    ps = PHOTOS.get(rv_key(slug) if kind == "reviews" else slug) or (PHOTOS.get(ARTICLE_PHOTOS.get(slug, "")) if kind == "articles" else None)
    return min(ps, key=lambda p: abs(p["w"] / p["h"] - ratio)) if ps else None


def person_card(text, r):
    """One text about the player: its picture (or, with none, the page's logo, as on the articles page), what it is, the day, the headline."""
    kind, title, href, i, _ = text
    p = text_photo(href, .8)
    tag = next((n["tag"] for n in all_news() if n["id"] == i), kind) if kind == "אקטואליה" else kind
    if p and .7 <= p["w"] / p["h"] <= .9:   # 4:5, as on the articles page: a near shape fills the frame
        pic = wide_pic(p, r, 4 / 5)
    elif p:   # another shape is shown whole, over itself out of focus, so nobody and no writing is cut
        img = f'src="{r + webp_of(p["src"])}" alt="" width="{p["w"]}" height="{p["h"]}" loading="lazy" decoding="async" onerror="this.remove()"'
        pic = f'<img class="pp-back" {img} aria-hidden="true"><img class="pp-whole" {img}>'
    else:
        pic = f'<img class="pp-logo" src="{r}assets/logo/full-hd.webp" alt="" width="564" height="640" loading="lazy" decoding="async">'
    d = post(i)["date"]
    return (f'<li><a class="pp-card" href="{r}{href}"><span class="pp-frame{"" if p else " is-logo"}">{pic}</span><span class="pp-tag">{e(tag)}</span>'
            f'<time datetime="{d}">{date_he(d)}</time><strong>{e(title)}</strong></a></li>')


def player_path(x, r):
    """The way through the academy as a line of seasons, oldest first (right to left), this season in gold."""
    c = career(x["name_he"])
    if not pdb_by_name(x["name_he"]):   # two players of one name: only what is surely his, this season's team
        c = [(NOW, x["team"], None)]
    if not c:
        return ""
    seasons = {}   # two teams in one season stand under one point
    for s, slug, src in c:
        seasons.setdefault(s, []).append((slug, src))
    def step(s, slug, src):
        to = f"{slug}.html" if s == NOW else f"index.html#s{s[:4]}-{slug}"
        source = f'<a class="pp-src" href="{TG}{src}">מקור</a>' if src else ""
        return f'<a href="{r}teams/{to}">{e(team_name(slug).split(" (")[0])}</a>{source}'
    steps = "".join(f'<li{" class=now" if s == NOW else ""}><b class="num" dir="ltr">{s}</b><i></i>{"".join(step(s, *y) for y in ys)}</li>' for s, ys in seasons.items())
    return (f'<section class="pp-sec" aria-labelledby="path-title"><h2 class="pp-h" id="path-title">המסלול באקדמיה</h2>'
            f'<div class="pp-scroll"><ol class="pp-path" style="--n:{len(seasons)}">{steps}</ol></div></section>')


def build_profile(x):
    """players/<id>.html, the same template for every player: who he is over the Johan Cruyff stadium, with his photo when there is one,
    and the facts the site holds; the players before and after him in the squad; his seasons, his review, the texts that name him, his team.
    A part with nothing to show is not drawn at all."""
    r = "../"
    v = review_of_player(x)
    team = "הקבוצה הבוגרת" if x["team"] == "first-team" else team_name(x["team"])
    key = player_photo_key(x)
    lat = x.get("name_lat") or ""
    href = f"players/{x['id']}.html"
    title = f"{x['name_he']} ({team})" if not pdb_by_name(x["name_he"]) else x["name_he"]   # two players of one name: the team tells them apart
    rows, tm = fact_rows(x, r)
    pos = next((val for k, val in rows if k == "עמדה"), "")
    desc = f"{x['name_he']}{f' ({lat})' if lat else ''}{f', {html.unescape(pos)}' if pos else ''} ב{team}: פרטים, המסלול באקדמיה וכל מה שנכתב עליו באתר."

    born = x.get("born") or tm.get("born") or ""
    facts = []
    for k, val in rows:
        if k == "נולד":
            facts += [("תאריך לידה", f'<bdi class="num" dir="ltr">{date_he(born)}</bdi>'), ("גיל", f'<span class="num age-of" data-born="{born}">{age_on(born, BUILT)}</span>')]
        else:
            facts.append((k, val))
    # the photo: cut from its background (tools/make_cutouts.py) where that was done, else the photo itself, its edges fading into the stadium
    shot = credit = ""
    if key:
        p = PHOTOS[key][0]
        cut = CUTOUTS.get(p["src"])
        cut = None if cut and cut.get("skip") else cut
        if cut:
            fade = "".join(f" cut-{s}" for s in cut.get("edges", "")) + (" cut-near" if cut["w"] / cut["h"] > .84 else "")
            shot = f'<img class="pp-cut{fade}" src="{r}{cut["src"]}" width="{cut["w"]}" height="{cut["h"]}" style="--h:{cut["h"]}px"'
        else:
            shot = f'<img class="pp-raw" src="{r}{webp_of(p["src"])}" width="{p["w"]}" height="{p["h"]}" style="--h:{p["h"]}px"'
        shot = f'<div class="pp-shot">{shot} alt="{e(x["name_he"])}" fetchpriority="high" onerror="this.closest(\'.pp-hero\').classList.replace(\'has-pic\',\'no-pic\');this.parentNode.remove()"></div>'
        if p["license"] != "טלגרם":
            credit = f'צילום: <a href="{e(p["page"])}">{e(p["artist"])}</a> · {e(p["license"])}{" · הרקע הוסר" if cut else ""}'
    notes = "".join(f"<p>{n}</p>" for n in (e(tm["src"]) if tm.get("src") else "", credit) if n)

    squad = [PDB_ID[m["id"]] for m in squad_of(x["team"]) if m.get("id") in PDB_ID] or [y for y in PDB if y["team"] == x["team"]]
    at = next((k for k, y in enumerate(squad) if y["id"] == x["id"]), None)
    choose = turn = ""
    if at is not None and len(squad) > 1:
        choose = (f'<details class="pp-choose"><summary>בחר שחקן<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 9l7 7 7-7"/></svg></summary><ul>'
                  + "".join(f'<li><a href="{y["id"]}.html"{" aria-current=page" if y is x or y["id"] == x["id"] else ""}><span>{e(y["name_he"])}</span><small>{e(y["pos"])}</small></a></li>' for y in squad) + "</ul></details>")
        before, after = squad[at - 1], squad[(at + 1) % len(squad)]
        turn = (f'<nav class="pp-turn" aria-label="שחקני {e(team)}"><div class="wrap"><a href="{before["id"]}.html" rel="prev">{ARROW_R}<span><small>השחקן הקודם</small><b>{e(before["name_he"])}</b></span></a>'
                f'<a class="pp-grid" href="{r}teams/{x["team"]}.html" aria-label="לסגל של {e(team)}" title="לסגל של {e(team)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3h5v5H3zM9.5 3h5v5h-5zM16 3h5v5h-5zM3 9.5h5v5H3zM9.5 9.5h5v5h-5zM16 9.5h5v5h-5zM3 16h5v5H3zM9.5 16h5v5h-5zM16 16h5v5h-5z"/></svg></a>'
                f'<a href="{after["id"]}.html" rel="next"><span><small>השחקן הבא</small><b>{e(after["name_he"])}</b></span>{ARROW_L}</a></div></nav>')
    table = (f'<section class="pp-facts" aria-labelledby="facts-title"><div class="pp-bar"><h2 id="facts-title">פרטי שחקן</h2>{choose}</div>'
             f'<dl>{"".join(f"<div><dt>{k}</dt><dd>{val}</dd></div>" for k, val in facts)}</dl><div class="pp-under">{f"<div class=pp-notes>{notes}</div>" if notes else ""}{fav_tools(x["id"], r)}</div></section>')

    story = ""
    post_id = PICKS["player_posts"].get(x["id"])
    if v:   # the opening of the review, its picture, and the way to the rest
        p = text_photo(f"reviews/{v['slug']}.html")
        story = (f'<section class="pp-sec pp-story{"" if p else " no-pic"}" aria-labelledby="story-title"><div class="pp-copy"><h2 class="pp-h" id="story-title">מתוך הסיקור</h2>{paras(v["id"], 2)}'
                 f'<a class="pp-go" href="{r}reviews/{v["slug"]}.html">לסיקור המלא {ARROW}</a></div>{f"<div class=pp-frame>{wide_pic(p, r, 16 / 9)}</div>" if p else ""}</section>')
    elif post_id:   # no review: what the channel wrote about him
        story = (f'<section class="pp-sec pp-story no-pic" aria-labelledby="story-title"><div class="pp-copy"><h2 class="pp-h" id="story-title">מהערוץ</h2>{paras(post_id)}{tg_link(post_id)}</div></section>')

    texts = [y for y in texts_about({href} | ({f"reviews/{v['slug']}.html"} if v else set())) if not (v and y[2] == f"reviews/{v['slug']}.html")]
    about = ""
    if texts:
        cards = [person_card(y, r) for y in texts]
        more = f'<button type="button" class="pp-all" aria-expanded="false" aria-controls="pp-rest">לכל הכתבות ({len(texts)}) {ARROW}</button>' if len(texts) > 4 else ""
        about = (f'<section class="pp-sec" aria-labelledby="about-title"><div class="pp-top"><h2 class="pp-h" id="about-title">כתבות ועדכונים</h2>{more}</div>'
                 f'<ul class="pp-cards">{"".join(cards[:4])}</ul>{f"<ul class=pp-cards id=pp-rest>{chr(10).join(cards[4:])}</ul>" if more else ""}</section>')

    # four team mates, those after him in the squad, players with a photo first; the others by name
    ring = squad[at + 1:] + squad[:at] if at is not None else [y for y in squad if y["id"] != x["id"]]
    four = sorted(ring, key=lambda y: not player_photo_key(y))[:4]
    def mate(y):
        k = player_photo_key(y)
        pic = wide_pic(PHOTOS[k][0], r, 5 / 4, (.5, .3), .37) if k else ""
        return (f'<li><a class="pp-mate{"" if k else " is-text"}" href="{y["id"]}.html">{pic}<span><strong>{e(y["name_he"])}</strong>{f"<small>{e(y['pos'])}</small>" if y["pos"] else ""}</span></a></li>')
    mates = ""
    if four:
        rest = [y for y in ring if y not in four]
        others = f'<details class="pp-others"><summary>עוד {len(rest)} שחקנים בקבוצה</summary><ul>{"".join(f"<li><a href={y['id']}.html>{e(y['name_he'])}</a></li>" for y in rest)}</ul></details>' if rest else ""
        mates = f'<section class="pp-sec" aria-labelledby="mates-title"><h2 class="pp-h" id="mates-title">עוד מ{"קבוצת " if team.startswith("עד ") else ""}{e(team)}</h2><ul class="pp-mates">{"".join(mate(y) for y in four)}</ul>{others}</section>'

    ver = {n: hashlib.sha1((ROOT / f"assets/{n}").read_bytes()).hexdigest()[:8] for n in ("player.css", "player.js")}
    out = [head(title, desc, r, path=href, image=first_src(key) if key else None, kind="profile", data=person_ld(x),
                extra=f'\n<link rel="stylesheet" href="{r}assets/player.css?v={ver["player.css"]}">'), topbar(r, "teams")]
    out.append(f"""<main id="main" class="pp">
<header class="pp-hero {'has-pic' if shot else 'no-pic'}" style="--rows:{len(facts)}"><div class="wrap">
  <div class="pp-id">
    <p class="crumbs"><a href="{r}teams/index.html">קבוצות</a> / <a href="{r}teams/{x['team']}.html">{e(team)}</a> / <span aria-current="page">{e(x['name_he'])}</span></p>
    <div class="pp-name"><img src="{r}assets/il-fcb.webp" alt="" width="81" height="83">
      <h1{' class="is-long"' if len(x['name_he']) > 13 else ''}>{e(x['name_he'])}</h1>
      <p class="pp-role">{pos or e(team)}</p>
      {f'<p class="pp-lat" lang="en" dir="ltr">{e(lat)}</p>' if lat else ''}</div>
  </div>
  {shot}
  {table}
</div></header>
{turn}
<div class="wrap pp-body">{player_path(x, r)}{story}{about}{mates}{share_bar(href, x['name_he'])}</div>
</main>
<script src="{r}assets/player.js?v={ver['player.js']}" defer></script>""")
    out.append(footer(r))
    (ROOT / href).write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- teams

RACKS = json.loads((ROOT / "assets/kit/rack/sizes.json").read_text()) if (ROOT / "assets/kit/rack/sizes.json").exists() else {}


def rack_still(gk, n):
    """The still picture of a rack of n shirts, shown until the 3D one is ready: one for wide screens, one for phones."""
    name = f'{"g" if gk else "k"}{n}'
    if name not in RACKS.get("racks", []):
        return ""
    url = lambda k: f"url(/assets/kit/rack/{k}-{name}.webp?v={ASSET_V})"
    return f'<i class="lk-still" aria-hidden="true" style="--d:{url("d")};--p:{url("p")};--dh:{RACKS["d"]}px;--ph:{RACKS["p"]}px"></i>'


def rack3d_head(r, squad=()):
    """For the head of a page with a locker room: the 3D shirts' two files are asked for at once, and until they arrive (12 seconds
    at most) a still picture of the same rack is shown (rack_still), not the flat shirts. Not where locker3d.js would not draw them anyway."""
    n = {k: sum(m["pos_short"] == k for m in squad) for k, _ in LOCKER_GROUPS + [("", "")]}
    gk = LOCKER_GROUPS[0][0]
    names = [x for x in dict.fromkeys(f'{"g" if k == gk else "k"}{c}' for k, c in n.items() if c) if x in RACKS.get("racks", [])]
    return (f'''\n<script>(()=>{{let d=document.documentElement,off;try{{off=localStorage.lk3d==='0'}}catch(e){{}}
if(off||!window.WebGL2RenderingContext||navigator.connection?.saveData||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
d.classList.add('lk3d-wait');let t;window.LK3D_SETTLE=()=>{{clearTimeout(t);if(d.classList.contains('lk3d-wait')){{d.classList.remove('lk3d-wait');dispatchEvent(new Event('lk3d-ready'))}}}};
if(!location.hash)for(const n of {json.dumps(names)})document.head.append(Object.assign(document.createElement('link'),{{rel:'preload',as:'image',fetchPriority:'high',href:'/assets/kit/rack/'+(matchMedia('(max-width:760px)').matches?'p-':'d-')+n+'.webp?v={ASSET_V}'}}));t=setTimeout(LK3D_SETTLE,12000);
for(const f of ['three.min.js','locker3d-shirt.js'])document.head.append(Object.assign(document.createElement('link'),{{rel:'preload',as:'script',fetchPriority:'low',href:'{r}assets/'+f+'?v={ASSET_V}'}}))}})()</script>''')


def build_teams():
    """teams/index.html: a team picker down the academy's ladder, then one panel per team: its age, coach, the players
    with a page or a review, and its locker room (every team but the first team, whose squad stays a list).
    Only the chosen team is shown (site.js, by the address's #team); without JS every panel is simply there."""
    r = "../"
    out = [head("קבוצות", "קבוצות לה מאסיה בעונת 2026/27: כל קבוצה בחדר ההלבשה שלה, מבארסה אתלטיק ועד הקבוצה עד גיל 8.", r, path="teams/",
                extra=f'\n<link rel="stylesheet" href="{r}assets/locker.css?v={ASSET_V}">' + rack3d_head(r, squad_of("barca-atletic"))),
           topbar(r, "teams")]
    picker = "".join(f'<div class="pick-group"><p class="pick-label">{e(g)}</p><ul class="chips">'
                     + "".join(f'<li><a href="#{slug}" data-team="{slug}">{e(name)}</a></li>' for slug, name, *_ in rungs) + "</ul></div>"
                     for g, rungs in LADDER)
    out.append(f"""<main id="main"><section class="band navy page-head"><div class="wrap">
  <h1 class="knit knit-xl">קבוצות</h1>
  <nav class="team-picker" aria-label="בחירת קבוצה">{picker}</nav>
  <p class="all"><a href="{r}players/index.html">כל השחקנים בטבלה {ARROW}</a></p>
</div></section>
{SHIRT_DEFS}""")
    for g, rungs in LADDER:
        for slug, name, lat, age, coach, src in rungs:
            who = f'<a href="{TG}{src}">{e(coach)}</a>' if src else e(coach)
            squad = squad_of(slug)
            # shortcuts: our player pages first, then everyone in the squad with a review
            ours = [(p["name_he"], f'{r}players/{p["slug"]}.html') for p in D["players"] if p["team"] == slug]
            for x in squad:
                href = _squad_href(x, r)
                if href and review_of_player(PDB_ID[x["id"]]) and all(href != h for _, h in ours):
                    ours.append((x["name_he"].replace(" (קפטן)", ""), href))
            ours = (f'<ul class="ours" aria-label="שחקנים עם עמוד או סיקור">'
                    + "".join(f'<li><a href="{h}">{e(n)}</a></li>' for n, h in ours) + "</ul>") if ours else ""
            age_txt = f'עד גיל <b class="num">{age}</b> · ' if age else ""
            if squad:   # each team's locker waits in a template until that team is chosen: one locker in the page, not seventeen
                body = f'<div class="wrap"><template class="lk-later">{locker(slug, r, defs=False)}</template></div>'
            else:
                body = '<div class="wrap"><p class="lede">הסגל של הקבוצה עוד לא באתר.</p></div>'
            out.append(f"""<section class="team-panel" id="{slug}" aria-labelledby="h-{slug}">
<div class="band navy team-head"><div class="wrap">
  <p class="crumbs">{e(g)}</p>
  <h2 class="knit knit-l" id="h-{slug}">{e(FIRST_TEAM_TITLE if slug == "first-team" else name)} <span class="lat" lang="en" dir="ltr">{e(lat)}</span></h2>
  <p class="coach">{age_txt}מאמן: {who}{f' · <span class="num">{len(squad)}</span> {"בוגרים" if slug == "first-team" else "שחקנים"}' if squad else ""}</p>{ours}
  <p class="all"><a href="{r}teams/{slug}.html">לעמוד הקבוצה {ARROW}</a></p>
</div></div>
<div class="band locker-band">{body}</div>
</section>""")
    out.append(past_seasons(r))
    out.append(f'</main>\n<script src="{r}assets/locker.js?v={ASSET_V}" defer></script>\n<script src="{r}assets/locker3d.js?v={ASSET_V}" defer></script>')
    out.append(footer(r))
    (ROOT / "teams").mkdir(exist_ok=True)
    (ROOT / "teams/index.html").write_text("".join(out), encoding="utf-8")


def team_body(slug, r):
    """A team's squad: the locker room (for the first team, its graduates)."""
    squad = squad_of(slug)
    if slug == "first-team" and squad:   # the first team's graduates hang in a locker room too
        return f'<div class="wrap">{locker(slug, r, defs=False)}<p class="note">רק שחקני הסגל שגדלו בלה מאסיה, לא הסגל המלא של ברצלונה.</p></div>'
    if squad:
        return f'<div class="wrap">{locker(slug, r, defs=False)}</div>'
    return '<div class="wrap"><p class="lede">הסגל של הקבוצה עוד לא באתר.</p></div>'


def build_team_page(group, slug, name, lat, age, coach, src):
    """teams/<slug>.html: one team: who coaches it, its squad (the locker room), its latest results and next games,
    its squads of past seasons, and every text that names it."""
    r = "../"
    t = TEAMS.get(slug, {})
    squad = squad_of(slug)
    title = FIRST_TEAM_TITLE if slug == "first-team" else name
    who = f'<a href="{TG}{src}">{e(coach)}</a>' if src else e(coach)
    facts = [f'עד גיל <b class="num">{age}</b>' if age else "", f"מאמן: {who}",
             f'<span class="num">{len(squad)}</span> {"בוגרים" if slug == "first-team" else "שחקנים"}' if squad else "",
             e(t["competition_he"]) if t.get("competition_he") else ""]
    href = f"teams/{slug}.html"
    desc = f"{title} ({lat}): הסגל בחדר ההלבשה, המאמן, תוצאות ומשחקים קרובים, ומה שנכתב על הקבוצה." if slug != "first-team" else \
           "בוגרי לה מאסיה בסגל הקבוצה הראשונה של ברצלונה, עם תוצאות ומשחקים קרובים."
    team_ld = {"@type": "SportsTeam", "name": f"FC Barcelona {lat.title()}" if slug != "first-team" else "FC Barcelona", "alternateName": title, "sport": "Soccer",
               "coach": {"@type": "Person", "name": coach}, "athlete": [{"@type": "Person", "name": m["name_he"].replace(" (קפטן)", ""), "url": SITE_URL + f"players/{m['id']}.html"} for m in squad]}
    out = [head(title, desc, r, path=href, extra=f'\n<link rel="stylesheet" href="{r}assets/locker.css?v={ASSET_V}">' + (rack3d_head(r, squad) if squad else ""),
                data=(team_ld, crumbs_ld(("קבוצות", "teams/"), (title, href)))), topbar(r, "teams")]
    about = ""
    if t.get("summary_he") or t.get("standing_he"):
        about = (f'<p class="lede" style="margin-top:16px;max-width:70ch">{e(t.get("summary_he") or "")}</p>'
                 + (f'<p class="note">{e(t["standing_he"])}</p>' if t.get("standing_he") and t["standing_he"] != "לא נמצא" else ""))
    out.append(f"""<main id="main"><section class="band navy page-head"><div class="wrap">
  <p class="crumbs"><a href="{r}teams/index.html">קבוצות</a> / {e(group)}</p>
  <h1 class="knit knit-xl">{e(title)} <span class="lat" lang="en" dir="ltr">{e(lat)}</span></h1>
  <p class="coach">{" · ".join(f for f in facts if f)}</p>{about}
</div></section>
{SHIRT_DEFS}
<div class="band locker-band">{team_body(slug, r)}</div>""")
    allr = [{**x, "team": slug} for x in t.get("recent_results", [])] + [x for x in D.get("results", []) if x["team"] == slug]
    seen, res = set(), []
    for x in sorted(allr, key=lambda x: x["date"], reverse=True):
        if (x["date"], x["opponent_he"]) not in seen:
            seen.add((x["date"], x["opponent_he"])); res.append(x)
    nxt = sorted((x for x in D.get("upcoming", []) if x["team"] == slug and x["date"] >= BUILT), key=lambda x: (x["date"], x.get("time") or ""))
    if res or nxt:
        out.append(f"""<div class="rib" aria-hidden="true"></div>
<section class="band navy" aria-labelledby="games-title"><div class="wrap">
  <h2 class="knit knit-l" id="games-title">משחקים</h2>
  <div class="games">
    {f'<div><h3 class="knit knit-m">המשחקים הבאים</h3>{next_games(nxt, r)}</div>' if nxt else ''}
    {f'<div><h3 class="knit knit-m">תוצאות אחרונות</h3><ul class="results">{"".join(result_li(x, r) for x in res[:6])}</ul></div>' if res else ''}
  </div>
</div></section>""")
    pasts = []
    for season in sorted(SEASONS, reverse=True):
        if slug in SEASONS[season]:
            ps = SEASONS[season][slug]
            pasts.append(f'<li><a href="{r}teams/index.html#s{season[:4]}-{slug}"><span class="num">{season}</span> '
                         f'<span>{len(ps["players"])} שחקנים{" · סגל חלקי" if ps.get("partial_he") else ""}</span></a></li>')
    texts = texts_about({href})
    if pasts or texts:
        out.append(f"""<div class="rib alt" aria-hidden="true"></div>
<section class="band yarn2"><div class="wrap">
  {f'<h2 class="knit knit-m">עונות קודמות</h2><ul class="about-list">{"".join(pasts)}</ul>' if pasts else ''}
  {f'<h2 class="knit knit-m" style="margin-top:32px">כתבות ועדכונים על הקבוצה <span class="num">({len(texts)})</span></h2><ul class="about-list">{"".join(f'<li><a href="{r}{h}"><span class="tag">{k}</span><strong>{e(tt)}</strong><time>{date_he(post(i)["date"])}</time></a></li>' for k, tt, h, i, _ in texts)}</ul>' if texts else ''}
</div></section>""")
    out.append(f'<div class="wrap" style="padding-block:24px">{share_bar(href, title)}</div>')
    out.append(f'</main>\n<script src="{r}assets/locker.js?v={ASSET_V}" defer></script>\n<script src="{r}assets/locker3d.js?v={ASSET_V}" defer></script>')
    out.append(footer(r))
    (ROOT / href).write_text("".join(out), encoding="utf-8")


def past_seasons(r):
    """The squads the channel published at the start of each past season (the teams hub and the seasons archive)."""
    tabs = "".join(f'<li><a href="#s{s[:4]}">{s}</a></li>' for s in SEASONS)
    blocks = []
    order = [slug for _, rungs in LADDER for slug, *_ in rungs]
    for s, teams in SEASONS.items():
        items = []
        for slug in sorted(teams, key=order.index):
            t = teams[slug]
            rows = "".join(f"<li><span class='num'>{p.get('number') or ''}</span>{_squad_name(p, r, slug)}"
                           f"{f'<span class=lat-s lang=en dir=ltr>{e(p[chr(108)+chr(97)+chr(116)])}</span>' if p.get('lat') else ''}<i>{e(p['pos'])}</i></li>" for p in t["players"])
            coach = f' · מאמן: {e(t["coach_he"])}' if t.get("coach_he") else ""
            items.append(f"""<li class="past" id="s{s[:4]}-{slug}"><details><summary><b>{e(team_name(slug))}</b> <span class="num">({len(t['players'])})</span>{' <span class="tag">סגל חלקי</span>' if t.get('partial_he') else ''}</summary>
  <p class="meta">{e(t['partial_he']) + ". " if t.get('partial_he') else ""}כפי שפורסם בערוץ ב-{date_he(t['date'])}{coach} · <a href="{TG}{t['source']}">לפוסט</a></p>
  <ol class="squadlist">{rows}</ol></details></li>""")
        blocks.append(f'<div class="season" id="s{s[:4]}"><h3 class="knit knit-m">עונת {s}</h3><ul class="pasts">{"".join(items)}</ul></div>')
    return (f"""<div class="rib" aria-hidden="true"></div>
<section class="band navy" aria-labelledby="past-title"><div class="wrap">
  <h2 class="knit knit-l" id="past-title">עונות קודמות</h2>
  <p class="lede">הסגלים שפורסמו בערוץ בתחילת כל עונה. בעונות שבהן לא פורסם סגל מלא מופיע סגל של משחק או של טורניר, מסומן "סגל חלקי". קבוצות שלא נמצא עליהן פוסט חסרות.</p>
  <nav aria-label="עונות"><ul class="switch">{tabs}</ul></nav>
  {"".join(blocks)}
</div></section>""")


# ---------------------------------------------------------------- extras: seasons archive, comparison, quiz, favourites

def player_record(x, r):
    """What the comparison, the quiz and the favourites know about a player: only what the site itself holds."""
    t = tm_of(x["team"], x["name_he"])
    key = player_photo_key(x)
    v = review_of_player(x)
    born = (x.get("born") or t.get("born") or "") if x["id"] not in NO_BIRTHDATE else ""
    tm_pos = t.get("tm_pos") if TM_GROUP.get(t.get("tm_pos")) == x["pos"] else ""
    rec = {"id": x["id"], "n": x["name_he"], "l": x.get("name_lat") or "", "t": "הקבוצה הבוגרת" if x["team"] == "first-team" else team_name(x["team"]),
           "ts": x["team"], "g": x["pos"], "p": x.get("position_he") or tm_pos or x["pos"], "b": born if len(born) == 10 else "",
           "h": f"{r}players/{x['id']}.html", "a": initials(x["name_he"])}
    if x["team"] in NUMBERED and x.get("number") is not None:
        rec["no"] = x["number"]
    for k in ("height", "foot", "nat"):
        if t.get(k):
            rec[k] = t[k]
    if key:
        rec["ph"] = thumb(r + PHOTOS[key][0]["src"])
    if v:
        rec["rv"] = f"{r}reviews/{v['slug']}.html"
    path = [[s_, team_name(t_)] for s_, t_, _ in career(x["name_he"])]
    if len({s_ for s_, _ in path}) > 1:
        rec["path"] = path
    return rec


def extra_page(name, title, desc, body, data=None, r=""):
    out = [head(title, desc, r, path=name), topbar(r, None)]
    out.append(f"""<main id="main"><section class="band navy page-head"><div class="wrap">
  <h1 class="knit knit-xl">{e(title)}</h1>
</div></section>
<div class="rib" aria-hidden="true"></div>
{body}
</main>""")
    if data is not None:
        out.append(f'<script type="application/json" id="xdata">{json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}</script>'
                   f'<script src="{r}assets/extras.js?v={ASSET_V}" defer></script>')
    out.append(footer(r))
    (ROOT / name).write_text("".join(out), encoding="utf-8")


def build_extras():
    r = ""
    players = [player_record(x, r) for x in PDB]
    # the seasons archive: every past squad the channel published, and the way to this season's teams
    extra_page("seasons.html", "ארכיון עונות", "הסגלים של קבוצות לה מאסיה בעונות קודמות, כפי שפורסמו בערוץ, ומעבר לסגלים של העונה הנוכחית.",
               f"""<section class="band yarn"><div class="wrap"><p class="lede">כל הסגלים שהערוץ פרסם בעונות קודמות. הסגלים של העונה הנוכחית ({NOW}) נמצאים ב<a href="teams/index.html">עמוד הקבוצות</a>.</p></div></section>
{past_seasons(r)}""")
    # comparing players: two or three side by side, by what the site knows (no statistics)
    extra_page("compare.html", "השוואת שחקנים", "משווים שניים או שלושה משחקני לה מאסיה זה לצד זה: עמדה, גיל, גובה, רגל, לאום והמסלול באקדמיה.",
               """<section class="band yarn"><div class="wrap">
  <p class="lede">בחרו שניים או שלושה שחקנים. ההשוואה מציגה את מה שידוע עליהם באתר. כדאי להשוות שחקנים באותה עמדה ובגילים קרובים: שחקן צעיר יותר בקבוצה גבוהה יותר אומר יותר מאשר שורה בטבלה.</p>
  <form class="tfilter cmp-pick" id="cmp" aria-label="בחירת שחקנים להשוואה">
    <label>שחקן א'<input name="a" list="cmp-list" autocomplete="off" placeholder="שם בעברית או באנגלית"></label>
    <label>שחקן ב'<input name="b" list="cmp-list" autocomplete="off" placeholder="שם בעברית או באנגלית"></label>
    <label>שחקן ג' (לא חובה)<input name="c" list="cmp-list" autocomplete="off" placeholder="שם בעברית או באנגלית"></label>
  </form>
  <datalist id="cmp-list"></datalist>
  <div class="cmp" id="cmp-out" aria-live="polite"></div>
</div></section>""", {"players": players})
    # the quiz: questions made from the site's own data (teams, positions, graduates' clubs, academy years)
    grads = [{"n": g["name_he"], "club": g.get("club_he"), "country": g.get("country"), "from": g.get("masia_from"), "pos": g.get("pos")}
             for g in GRAD["graduates"] if g.get("club_he") and not g.get("free")]
    extra_page("quiz.html", "חידון לה מאסיה", "חידון על לה מאסיה: באיזו קבוצה משחק כל שחקן, איפה משחקים הבוגרים, ועוד. השאלות נבנות מהמידע שבאתר.",
               f"""<section class="band yarn"><div class="wrap">
  <div class="quiz" id="quiz" aria-live="polite"><p class="lede">עשר שאלות, כל פעם אחרות. מוכנים?</p><button type="button" class="lbtn" id="quiz-start">להתחיל</button></div>
</div></section>
<div class="rib alt" aria-hidden="true"></div>
<section class="band navy"><div class="wrap">
  <h2 class="knit knit-l">הצבעות וטורנירים</h2>
  <p class="lede">את ההצבעות של הקהילה (שחקן החודש, הטורנירים בין השחקנים ועוד) אנחנו עושים בסקרים בערוץ הטלגרם, שם כל אחד מצביע פעם אחת.</p>
  <p class="all"><a href="https://t.me/la_masiafcb">להצבעות בערוץ הטלגרם {ARROW}</a></p>
</div></section>""", {"players": [{k: p[k] for k in ("n", "t", "g", "p", "b") if k in p} for p in players if p["ts"] != "first-team"], "grads": grads,
                       "teams": [n for _, rungs in LADDER for s_, n, *_ in rungs if s_ != "first-team"]})
    # favourites: the players a reader follows, kept on the device, with the newest texts about each
    latest = {}
    for x in PDB:
        v = review_of_player(x)
        hrefs = {f"players/{x['id']}.html"} | ({f"reviews/{v['slug']}.html"} if v else set())
        if pdb_by_name(x["name_he"]) or v:
            about = texts_about(hrefs)[:3]
            if about:
                latest[x["id"]] = [[k, t_, h, date_he(post(i)["date"])] for k, t_, h, i, _ in about]
    extra_page("favorites.html", "השחקנים שלי", "השחקנים שסימנתם בכוכב, עם הכתבות והעדכונים האחרונים עליהם. הרשימה נשמרת במכשיר שלכם בלבד.",
               """<section class="band yarn"><div class="wrap">
  <p class="lede">סמנו שחקנים בכוכב בעמוד שלהם, והם יופיעו כאן עם מה שנכתב עליהם לאחרונה. הרשימה נשמרת במכשיר שלכם בלבד.</p>
  <ul class="favs" id="favs"></ul>
  <p class="tnone" id="favs-none" hidden>עוד לא סימנתם שחקנים. אפשר להתחיל מ<a href="players/index.html">טבלת השחקנים</a>.</p>
</div></section>""", {"players": players, "latest": latest})


def build_players_index():
    """players/index.html: every player in the academy's squads in one table: team, position, birth date and age.
    Sorting and filters (team, position, birth year) work in the page (site.js)."""
    r = "../"
    born = {x["name_he"]: x for x in ROSTER if x["name_he"]}
    for p in D["players"]:
        born.setdefault(p["name_he"], {"born": p.get("born"), "name_lat": p["name_lat"]})
    rows, years = [], set()
    order = [slug for _, rungs in LADDER for slug, *_ in rungs]
    for slug in order:
        squad = TEAMS[slug]["squad"] if slug in TEAMS else D.get("squads", {}).get(slug, [])
        for m in squad:
            n = m["name_he"].replace(" (קפטן)", "")
            b = (born.get(n) or {}).get("born") or ""
            b = b if len(b) == 10 else ""
            lat = (born.get(n) or {}).get("name_lat") or ""
            if b:
                years.add(b[:4])
            rows.append(f'<tr data-team="{slug}" data-pos="{e(m["pos_short"])}" data-year="{b[:4]}">'
                        f'<td class="name">{_squad_name({"name_he": n}, r, slug)}{f"<span class=lat-s lang=en dir=ltr>{e(lat)}</span>" if lat else ""}</td>'
                        f'<td data-l="קבוצה" data-v="{order.index(slug):02d}"><a href="{r}teams/{slug}.html">{e(team_name(slug))}</a></td>'
                        f'<td data-l="עמדה">{e(m["pos_short"]) or "–"}</td><td class="num" data-l="לידה" data-v="{b}">{date_he(b) if b else "–"}</td>'
                        f'<td class="num" data-l="גיל" data-v="{b}">{f'<span data-born="{b}">{age_on(b, BUILT)}</span>' if b else "–"}</td></tr>')
    teams = "".join(f'<option value="{slug}">{e(team_name(slug))}</option>' for slug in order
                    if (TEAMS[slug]["squad"] if slug in TEAMS else D.get("squads", {}).get(slug)))
    yrs = "".join(f"<option>{y}</option>" for y in sorted(years, reverse=True))
    out = [head("שחקנים", "כל שחקני הסגלים של לה מאסיה בטבלה אחת: קבוצה, עמדה, תאריך לידה וגיל.", r, path="players/"), topbar(r, "teams")]
    out.append(f"""<main id="main"><section class="band navy page-head"><div class="wrap">
  <p class="crumbs"><a href="{r}teams/index.html">קבוצות</a></p>
  <h1 class="knit knit-xl">שחקנים</h1>
  <p class="lede">כל השחקנים בסגלים של האקדמיה. אפשר למיין לפי כל עמודה ולסנן לפי קבוצה, עמדה ושנתון. תאריכי הלידה מטרנספרמרקט ומהערוץ, ולא לכל השחקנים יש תאריך.</p>
  <form class="tfilter" id="pfilter" aria-label="סינון שחקנים">
    <label>קבוצה<select name="team"><option value="">כל הקבוצות</option>{teams}</select></label>
    <label>עמדה<select name="pos"><option value="">כל העמדות</option><option>שוער</option><option>הגנה</option><option>קשר</option><option>התקפה</option></select></label>
    <label>שנתון<select name="year"><option value="">כל השנתונים</option>{yrs}</select></label>
    <label class="grow">חיפוש<input type="search" name="q" placeholder="שם בעברית או באנגלית" autocomplete="off"></label>
  </form>
  <p class="pcount" aria-live="polite"><b class="num" id="p-n">{len(rows)}</b> שחקנים</p>
</div></section>
<div class="rib" aria-hidden="true"></div>
<section class="band yarn"><div class="wrap">
  <div class="tablewrap"><table class="grid sortable" id="ptable">
    <thead><tr><th><button type="button" data-k="0">שחקן</button></th><th><button type="button" data-k="1">קבוצה</button></th><th><button type="button" data-k="2">עמדה</button></th><th><button type="button" data-k="3">תאריך לידה</button></th><th><button type="button" data-k="4" data-rev="1">גיל</button></th></tr></thead>
    <tbody>{"".join(rows)}</tbody></table></div>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "players/index.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- past seasons
SEASONS = json.loads((ROOT / "data/seasons.json").read_text(encoding="utf-8"))["seasons"]
NOW = "2026/27"


def squad_of(slug):
    return TEAMS[slug]["squad"] if slug in TEAMS else D.get("squads", {}).get(slug, [])


def career(name):
    """A player's way through the academy: [(season, team slug, source post or None)], oldest first,
    from the squads the channel published each season and this season's squads."""
    out = []
    for season in sorted(SEASONS):
        for slug, t in SEASONS[season].items():
            if any(p["name_he"] == name for p in t["players"]):
                out.append((season, slug, t["source"]))
    for _, rungs in LADDER:
        for slug, *_ in rungs:
            if any(m["name_he"].replace(" (קפטן)", "") == name for m in squad_of(slug)):
                out.append((NOW, slug, None))
    return out


def timeline(name, r):
    """The career as a short list of steps; nothing when only this season is known."""
    c = career(name)
    if len({s for s, *_ in c}) < 2:
        return ""
    steps = "".join(f'<li><span class="num">{s}</span><a href="{r}teams/{slug + ".html" if s == NOW else "index.html#s" + s[:4] + "-" + slug}">{e(team_name(slug))}</a>'
                    f'{f" <a class=src href={TG}{src}>מקור</a>" if src else ""}</li>' for s, slug, src in c)
    return f'<section class="path" aria-labelledby="path-title"><h2 class="knit knit-m" id="path-title">המסלול באקדמיה</h2><ol class="steps">{steps}</ol></section>'


# ---------------------------------------------------------------- the locker room: a team's shirts on a rack
# racks go in pairs, one pair a row: goalkeepers beside defence, midfield beside attack
LOCKER_GROUPS = [("שוער", "שוערים"), ("הגנה", "הגנה"), ("קשר", "קשר"), ("התקפה", "התקפה")]

SHIRT_DEFS = """<svg class="defs" width="0" height="0" aria-hidden="true" focusable="false"><defs>
<!-- this season's kit: blau and grana stripes with a thin dark stripe between them; the goalkeepers in green with a yellow zigzag -->
<pattern id="lk-stripes" width="40" height="10" patternUnits="userSpaceOnUse"><rect width="40" height="10" fill="#151b45"/><rect x="1.5" width="17" height="10" fill="#a51443"/><rect x="21.5" width="17" height="10" fill="#1d3f9e"/></pattern>
<pattern id="lk-gk" width="18" height="12" patternUnits="userSpaceOnUse"><rect width="18" height="12" fill="#14a04a"/><path d="M0 9 L4.5 4 L9 9 L13.5 4 L18 9" fill="none" stroke="#c6e43a" stroke-width="2.2" stroke-linejoin="miter"/></pattern>
<linearGradient id="lk-gkfade" x1="0" y1="0" x2="0" y2="1"><stop offset=".25" stop-color="#14a04a" stop-opacity=".9"/><stop offset=".75" stop-color="#14a04a" stop-opacity="0"/></linearGradient>
<linearGradient id="lk-shade" x1="0" x2="1"><stop offset="0" stop-color="#000" stop-opacity=".45"/><stop offset=".22" stop-color="#000" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset=".78" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".45"/></linearGradient>
<linearGradient id="lk-fold" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".28"/></linearGradient>
<path id="lk-body" d="M70 24 L36 36 L4 82 L34 100 L46 80 L46 232 Q100 240 154 232 L154 80 L166 100 L196 82 L164 36 L130 24 C120 42 80 42 70 24 Z"/>
<path id="lk-body-gk" d="M70 24 L38 36 L18 76 L6 196 L30 200 L42 104 L48 90 L48 232 Q100 240 152 232 L152 90 L158 104 L170 200 L194 196 L182 76 L162 36 L130 24 C120 42 80 42 70 24 Z"/>
<!-- this season's kit, from the layers the page's admin put together: the front (Nike's product shot) and the back; the rack shows the fronts (in the small copy), an opened shirt turns to its back -->
<symbol id="lk-front" viewBox="0 0 200 240"><image href="../assets/kit/front.webp" width="200" height="240" preserveAspectRatio="xMidYMax meet"/></symbol>
<symbol id="lk-back" viewBox="0 0 200 240"><image href="../assets/kit/back.webp" width="200" height="240" preserveAspectRatio="xMidYMax meet"/></symbol>
<symbol id="lk-rack" viewBox="0 0 200 240"><image href="../assets/kit/front-s.webp" width="200" height="240" preserveAspectRatio="xMidYMax meet"/></symbol>
<symbol id="lk-front-gk" viewBox="0 0 200 240"><image href="../assets/kit/gk-front.webp" width="200" height="240" preserveAspectRatio="xMidYMax meet"/></symbol>
<symbol id="lk-back-gk" viewBox="0 0 200 240"><image href="../assets/kit/gk-back.webp" width="200" height="240" preserveAspectRatio="xMidYMax meet"/></symbol>
<symbol id="lk-rack-gk" viewBox="0 0 200 240"><image href="../assets/kit/gk-front-s.webp" width="200" height="240" preserveAspectRatio="xMidYMax meet"/></symbol>
<symbol id="lk-hanger" viewBox="0 0 200 60"><path d="M100 30 V16 a8 8 0 1 0 -8 -8" fill="none" stroke="#c9c3b6" stroke-width="3.5" stroke-linecap="round"/><path d="M100 30 L40 56 H160 Z" fill="none" stroke="#c9c3b6" stroke-width="3.5" stroke-linejoin="round"/></symbol>
</defs></svg>"""
# the kit's pictures carry a short hash of their bytes, so a new picture is fetched at once and not served from a cache
KIT_V = hashlib.sha1(b"".join(f.read_bytes() for f in sorted((ROOT / "assets/kit").rglob("*.webp")))).hexdigest()[:8]
SHIRT_DEFS = re.sub(r'(assets/kit/[\w-]+\.webp)"', rf'\1?v={KIT_V}"', SHIRT_DEFS)



# only these teams wear personal numbers; the academy teams below them have none, so none is shown there
NUMBERED = {"barca-atletic", "first-team"}


# Hebrew names for the clubs and leagues of the graduates (data/clubs_he.json); a name it lacks stays as it is
CLUBS_HE = json.loads((ROOT / "data/clubs_he.json").read_text(encoding="utf-8"))


def club_he(name):
    """"Getafe / Las Palmas" -> "חטאפה / לאס פאלמאס"."""
    return " / ".join(CLUBS_HE["clubs"].get(x.strip(), x.strip()) for x in name.split("/")) if name else ""


def league_he(name):
    return CLUBS_HE["leagues"].get(name, name) if name else ""


# what Transfermarkt shows for a team's players (data/transfermarkt.json, copied from screenshots the admin sends)
TM = json.loads((ROOT / "data/transfermarkt.json").read_text(encoding="utf-8"))
TM_POS = {"Goalkeeper": "שוער", "Centre-Back": "בלם", "Left-Back": "מגן שמאלי", "Right-Back": "מגן ימני",
          "Defensive Midfield": "קשר אחורי", "Central Midfield": "קשר מרכזי", "Attacking Midfield": "קשר התקפי",
          "Left Midfield": "קשר שמאלי", "Right Midfield": "קשר ימני", "Left Winger": "כנף שמאל", "Right Winger": "כנף ימין",
          "Second Striker": "חלוץ שני", "Centre-Forward": "חלוץ"}
# Transfermarkt's detailed position is shown only where it agrees with the site's own (players.json decides)
TM_GROUP = {"שוער": "שוער", "בלם": "הגנה", "מגן שמאלי": "הגנה", "מגן ימני": "הגנה", "קשר אחורי": "קשר", "קשר מרכזי": "קשר",
            "קשר התקפי": "קשר", "קשר שמאלי": "קשר", "קשר ימני": "קשר", "כנף שמאל": "התקפה", "כנף ימין": "התקפה",
            "חלוץ שני": "התקפה", "חלוץ": "התקפה"}
TM_FOOT = {"right": "ימין", "left": "שמאל", "both": "שתיהן"}
TM_NAT = {"ES": "ספרד", "NL": "הולנד", "SR": "סורינאם", "GH": "גאנה", "UY": "אורוגוואי", "IT": "איטליה", "EC": "אקוודור",
          "EN": "אנגליה", "CI": "חוף השנהב", "DE": "גרמניה", "RS": "סרביה", "IL": "ישראל", "CZ": "צ'כיה", "GM": "גמביה",
          "BE": "בלגיה", "ML": "מאלי", "FR": "צרפת", "PT": "פורטוגל", "MA": "מרוקו", "SN": "סנגל", "CM": "קמרון",
          "CU": "קובה", "UA": "אוקראינה", "MX": "מקסיקו", "GQ": "גינאה המשוונית", "LU": "לוקסמבורג",
          "NG": "ניגריה", "EG": "מצרים", "AR": "ארגנטינה", "PR": "פוארטו ריקו", "PL": "פולין", "AZ": "אזרבייג'ן", "CH": "שווייץ", "DO": "הרפובליקה הדומיניקנית", "GN": "גינאה", "RO": "רומניה", "KZ": "קזחסטן"}


def tm_value(v):
    """"500K" -> "€500 אלף", "4.00M" -> "€4 מיליון"."""
    if not v:
        return ""
    n = float(v[:-1])
    return f"€{n:g} מיליון" if v.endswith("M") else f"€{n:g} אלף"


def tm_of(slug, n):
    x = next((p for p in TM["teams"].get(slug, []) if p.get("name_he") == n), None)
    if not x:
        return {}
    # 1 January is often only the year of birth, so it is not shown as a date
    born = x.get("born") or ""
    return {"tm_pos": TM_POS.get(x["pos"], ""), "born": "" if born.endswith("-01-01") else born,
            "height": f'{x["height_m"]:.2f} מ\'' if x.get("height_m") else "", "foot": TM_FOOT.get(x.get("foot") or "", ""),
            "nat": ", ".join(TM_NAT[c] for c in x.get("nat") or [] if c in TM_NAT),
            "contract": date_he(x["contract_until"]) if x.get("contract_until") else "", "value": tm_value(x.get("market_value_eur")),
            "joined": date_he(x["joined"]) if x.get("joined") else "",
            "src": f'נתוני גובה, רגל, לאום{", הצטרפות" if x.get("joined") else ""}, חוזה ושווי: {TM["source"]}, {date_he(TM["as_of"])}'}


def locker_player(m, slug, r):
    """One shirt's data for the player card: what the site knows, nothing more."""
    born = {x["name_he"]: x for x in ROSTER if x["name_he"]}
    for p in D["players"]:
        born.setdefault(p["name_he"], {"born": p.get("born"), "name_lat": p["name_lat"]})
    n = m["name_he"].replace(" (קפטן)", "")
    b = (born.get(n) or {}).get("born") or ""
    page = _squad_href({"name_he": n}, r, slug)
    rev = REVIEW_OF.get(next((p["slug"] for p in D["players"] if p["name_he"] == n), ""))
    review = f"{r}reviews/{rev['slug']}.html" if rev else (page if page and "/reviews/" in page else "")
    player = page if page and "/players/" in page else ""
    path = [{"s": s, "t": team_name(t)} for s, t, _ in career(n)]
    return {"n": n, "back": n.split()[-1] if len(n.split()) > 1 else n, "num": m.get("number") if slug in NUMBERED else None,
            "pos": m["pos_short"], "gk": m["pos_short"] == "שוער", "lat": (born.get(n) or {}).get("name_lat") or "",
            "born": b if len(b) == 10 else "", "cap": "(קפטן)" in m["name_he"], "path": path if len({x["s"] for x in path}) > 1 else [],
            "review": review, "player": player, **({"ph": ph} if (ph := locker_photo(n, player, review, r)) else {}),
            **{k: v for k, v in tm_of(slug, n).items() if v and not (k == "tm_pos" and TM_GROUP.get(v) != m["pos_short"])}}


def locker_photo(n, player, review, r):
    """The player's first photo on the site (his page, his review, or a photo kept under his Hebrew name), shown whole, with its credit."""
    keys = [x.rsplit("/", 1)[-1].removesuffix(".html") for x in (player, review) if x] + [n]
    me = PDB_ID.get(player.rsplit("/", 1)[-1].removesuffix(".html")) if player else None
    if me and (k := player_photo_key(me)):
        keys.insert(0, k)
    p = next((PHOTOS[k][0] for k in keys if PHOTOS.get(k)), None)
    if not p:
        return None
    credit = SOCIAL if p["license"] == "טלגרם" else f'{p["artist"]}, {p["license"]}'
    return {"s": r + p["src"], "r": round(p["h"] / p["w"], 3), "c": credit, "p": p["page"]}


def locker(slug, r, defs=True):
    """A team's locker room: its shirts on a rack, grouped by position. A shirt opens to its back and the player's card (assets/locker.js)."""
    squad = TEAMS[slug]["squad"] if slug in TEAMS else D.get("squads", {}).get(slug, [])
    data, groups = [], []
    for key, label in LOCKER_GROUPS + [("", "שחקנים")]:
        members = [m for m in squad if m["pos_short"] == key]
        if not members:
            continue
        shirts = []
        for m in members:
            k = len(data)
            d = locker_player(m, slug, r)
            data.append(d)
            kit = "-gk" if d["gk"] else ""
            num = ""   # the kits' real fronts carry no number (it is on the back, when a shirt opens)
            shirts.append(f'<li><button type="button" class="hang{" gk" if d["gk"] else ""}" data-k="{k}" aria-label="{e(d["n"])}{", מספר " + str(d["num"]) if d["num"] else ""}">'
                          f'<svg class="hook" viewBox="0 0 200 60" aria-hidden="true"><use href="#lk-hanger"/></svg>'
                          f'<span class="tee"><svg viewBox="0 0 200 240" aria-hidden="true"><use href="#lk-rack{kit}"/></svg>{num}</span>'
                          f'<span class="hname" aria-hidden="true"><span class="short">{e(d["n"])}</span><span class="full">{f"<b class=num>{d[chr(110)+chr(117)+chr(109)]}</b> " if d["num"] else ""}{e(d["n"])}</span></span></button></li>')
        groups.append(f'<div class="lgroup"><p class="lgroup-name">{e(label)} <span class="num">{len(members)}</span></p><div class="rk"><ul class="rack">{"".join(shirts)}</ul>{rack_still(data[-1]["gk"], len(members))}</div></div>')
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (f'{SHIRT_DEFS if defs else ""}<div class="locker" data-team="{e(team_name(slug))}" data-kitv="{KIT_V}">'
            f'<div class="lgroups">{"".join(f"<div class=lrow>{chr(10).join(groups[i:i + 2])}</div>" for i in range(0, len(groups), 2))}</div></div>'
            f'<script type="application/json" class="locker-data">{blob}</script>')


def build_locker_trial():
    """teams/locker.html was the locker room's trial page (Barça Atlètic); it now leads to that team on the teams page."""
    url = "index.html#barca-atletic"
    (ROOT / "teams/locker.html").write_text(f"""<!DOCTYPE html>
<html lang="he" dir="rtl"><head><meta charset="utf-8"><title>{SITE}</title>
<meta http-equiv="refresh" content="0; url={url}"><link rel="canonical" href="{SITE_URL}teams/"><meta name="robots" content="noindex">
<script>location.replace({json.dumps(url)})</script></head>
<body><p><a href="{url}">לחדר ההלבשה של בארסה אתלטיק</a></p></body></html>
""", encoding="utf-8")


# squad names whose review spells the name differently
SQUAD_REVIEW = {"גאבי": "gavi"}


def _squad_href(s, r, team=None):
    """Where a player's name leads: his profile (every player in players.json has one); for a name that is not
    one current player, his full page or the review about him (None if neither). Two players with one name
    (Eric García of the first team and a boy in u10-b) are told apart by the team, where it is known."""
    n = s["name_he"].replace(" (קפטן)", "")
    x = PDB_ID.get(s.get("id")) or pdb_by_name(n) or (team and next((p for p in PDB if p["name_he"] == n and p["team"] == team), None))
    if x:
        return f"{r}players/{x['id']}.html"
    match = next((p for p in D["players"] if p["name_he"] == s["name_he"]), None)
    if match:
        return f"{r}players/{match['slug']}.html"
    # a review under the same name, or one matched by hand where the spellings differ
    rev = (ROSTER_REVIEW.get(s["name_he"]) or SQUAD_REVIEW.get(s["name_he"])
           or next((v["slug"] for v in REVIEWS if v["name"] == s["name_he"]), None))
    return f"{r}reviews/{rev}.html" if rev else None


def _squad_name(s, r, team=None):
    """A squad member's name, linked to their player page or review when there is one."""
    href = _squad_href(s, r, team)
    return f'<a href="{href}">{e(s["name_he"])}</a>' if href else e(s["name_he"])


# ---------------------------------------------------------------- articles

def build_article(a):
    """articles/<slug>.html: one article, as posted."""
    r = "../"
    d = post(a["id"])
    ids = [a["id"], *a.get("parts", [])]
    mine = mentions(ids)
    # related: the articles that name the most of the same players and teams, then the newest
    others = sorted((o for o in PICKS["articles"] if o["slug"] != a["slug"]),
                    key=lambda o: (-len(mine & mentions([o["id"], *o.get("parts", [])])), -o["id"]))[:4]
    pic = (article_pic(a, "") or {}).get("s")
    out = [head(a["title"], excerpt(opening(a["id"]), 150), r, path=f"articles/{a['slug']}.html", image=pic, kind="article",
                data=({"@type": "NewsArticle", "headline": a["title"], "datePublished": d["date"], "inLanguage": "he", "author": PUBLISHER, "publisher": PUBLISHER,
                       **({"image": SITE_URL + pic} if pic else {})}, crumbs_ld(("כתבות", "articles/"), (a["title"], f"articles/{a['slug']}.html")))), topbar(r, "articles")]
    out.append(f"""<main id="main">
<article>
<header class="band grana page-head">
  <div class="wrap">
    <p class="crumbs"><a href="{r}articles/index.html">כתבות</a> / <time>{date_he(d['date'])}</time> · {reading_time(ids)}</p>
    <h1 class="knit knit-xl" style="max-width:18ch">{e(a['title'])}</h1>
  </div>
</header>
<div class="rib alt" aria-hidden="true"></div>
<div class="band yarn">
  <div class="wrap prose">{photo(a['slug'], r, a['title'], ARTICLE_PHOTOS.get(a['slug'], ''))}{linkify(''.join(paras(i) for i in ids), r)[0]}{tg_link(a['id'])}{related_block(ids, r)}{share_bar(f"articles/{a['slug']}.html", a['title'])}</div>
</div>
</article>
<div class="rib" aria-hidden="true"></div>
<section class="band navy" aria-labelledby="more-title"><div class="wrap">
  <h2 class="knit knit-m" id="more-title">כתבות קשורות</h2>
  <ul class="article-list">{alist(others, r)}</ul>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "articles").mkdir(exist_ok=True)
    (ROOT / f"articles/{a['slug']}.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- news

def all_news():
    """Every item that was ever in אקטואליה, newest first: today's box, and older ones from the update log,
    so a link to an item keeps working after it drops out of the box."""
    seen = {n["id"]: n for n in PICKS["news"]}
    for x in json.loads((ROOT / "tools/log.json").read_text(encoding="utf-8")):
        if x["kind"] in ("add", "weekly-add") and x["id"] not in seen:
            tag, title = x["note"][1:].split("] ", 1)
            seen[x["id"]] = {"id": x["id"], "title": title, "tag": tag}
    return sorted(seen.values(), key=lambda n: -n["id"])


def news_photos(i, r, alt):
    """The photos of the original post (assets/news/<id>-<n>.jpg, saved by tools/news.py): the first, beside the text, and the others
    as a row for after it (each "" when there are none)."""
    from PIL import Image
    out = []
    for f in sorted((ROOT / "assets/news").glob(f"{i}-*.jpg")):
        w, h = Image.open(f).size
        out.append(f'<figure class="pfig"><img src="{r}assets/news/{f.name}" width="{w}" height="{h}" alt="{e(alt)}" decoding="async" loading="lazy"></figure>')
    return "".join(out[:1]), f'<div class="ngal">{"".join(out[1:])}</div>' if out[1:] else ""


def build_news(it):
    """news/<id>.html: one news item, as posted."""
    r = "../"
    pics = news_photos(it["id"], r, it["title"])
    d = post(it["id"])
    tag_cls = "tag grana" if it["tag"] in ("קבוצה בוגרת", "נבחרות") else "tag"
    more = "".join(f"""<li><a href="{o['id']}.html">
  <p class="meta"><span class="{'tag grana' if o['tag'] in ('קבוצה בוגרת', 'נבחרות') else 'tag'}">{e(o['tag'])}</span><time>{date_he(post(o['id'])['date'])}</time></p>
  <h3>{e(o['title'])}</h3>
</a></li>""" for o in [o for o in PICKS["news"] if o["id"] != it["id"]][:10])
    out = [head(it["title"], excerpt(opening(it["id"]), 150), r, path=f"news/{it['id']}.html", image=next((f"assets/news/{f.name}" for f in sorted((ROOT / "assets/news").glob(f"{it['id']}-*.jpg"))), None), kind="article", data=({"@type": "NewsArticle", "headline": it["title"], "datePublished": d["date"], "inLanguage": "he", "author": PUBLISHER, "publisher": PUBLISHER}, crumbs_ld(("אקטואליה", "news/"), (it["title"], f"news/{it['id']}.html")))), topbar(r, "news")]
    out.append(f"""<main id="main">
<article>
<header class="band grana page-head">
  <div class="wrap">
    <p class="crumbs"><a href="{r}news/index.html">אקטואליה</a> / <span class="{tag_cls}">{e(it['tag'])}</span> <time>{date_he(d['date'])}</time> · {reading_time([it['id']])}</p>
    <h1 class="knit knit-xl" style="max-width:18ch">{e(it['title'])}</h1>
  </div>
</header>
<div class="rib alt" aria-hidden="true"></div>
<div class="band yarn">
  <div class="wrap prose">{pics[0]}{linkify(paras(it['id']), r)[0]}{pics[1]}{tg_link(it['id'])}{related_block([it['id']], r)}{share_bar(f"news/{it['id']}.html", it['title'])}</div>
</div>
</article>
<div class="rib" aria-hidden="true"></div>
<section class="band grana" aria-labelledby="more-title"><div class="wrap">
  <h2 class="knit knit-m" id="more-title">עוד באקטואליה</h2>
  <ul class="news">{more}</ul>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "news").mkdir(exist_ok=True)
    (ROOT / f"news/{it['id']}.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- Israeli corner, graduates

IL_FLAG = ('<svg class="il-flag" viewBox="0 0 22 16" aria-hidden="true"><rect width="22" height="16" fill="#fff"/>'
           '<rect y="1.6" width="22" height="2.2" fill="#0038b8"/><rect y="12.2" width="22" height="2.2" fill="#0038b8"/>'
           '<path d="M11 4.6 14 9.8H8Z M11 11.4 8 6.2H14Z" fill="none" stroke="#0038b8" stroke-width=".9"/></svg>')


HE_MONTHS = ["ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני", "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר"]


def season_of(iso):
    """2026-10-25 -> 2026/27 (a season runs from July to June)."""
    y, m = int(iso[:4]), int(iso[5:7])
    y0 = y if m >= 7 else y - 1
    return f"{y0}/{(y0 + 1) % 100:02d}"


def build_israeli():
    """israeli.html, "from Israel to La Masia": a short opening, then a magazine feature for each Israeli in the academy
    (a large photo; his story; four tabs: overview, his way through the academy, achievements, texts about him),
    and Guy Assulin, the Israeli who came before them all.
    More players need only their slug in content.json israeli_corner.players."""
    r = ""
    ic = D["israeli_corner"]
    first = {"orian-goren": "אוריין", "omri-weiss-sharabi": "עומרי"}
    def fact_dates(p):   # the dates his stated facts carry ("...ב-29.9.2026"): a moment on such a date is that fact
        out = {}
        for f in p.get("facts", []):
            mm = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", f)
            if mm:
                out[f"{mm[3]}-{int(mm[2]):02d}-{int(mm[1]):02d}"] = f
        return out
    def about_him(i, slug, p):
        return (first.get(slug, p["name_he"].split()[0]) in i["title"] + i["summary"] or p["name_he"] in i["title"] + i["summary"]
                or i["date"] in fact_dates(p))
    def src_links(i):
        return "".join(f' <a class="src" href="{TG}{n}">מקור</a>' for n in i["source_post_ids"][:1])
    blocks, index = [], []
    for n, slug in enumerate(ic["players"], 1):
        p, x = PLAYERS[slug], PDB_ID[slug]
        name1 = first.get(slug, p["name_he"].split()[0])
        items = sorted((i for i in ic["items"] if about_him(i, slug, p)), key=lambda i: i["date"])
        rows, _ = fact_rows(x, r)
        team = "הקבוצה הבוגרת" if x["team"] == "first-team" else team_name(x["team"])
        keys = [("קבוצה", f'<a href="{r}teams/{x["team"]}.html">{e(team)}</a>')] + [(k, v) for k, v in rows if k in ("עמדה", "מספר חולצה")]
        rest = [(k, v) for k, v in rows if k not in ("קבוצה", "עמדה", "מספר חולצה")]
        # overview: everything the site holds about him, and the latest moment the channel covered
        last = items[-1] if items else None
        overview = ((f'<dl class="il-facts">{"".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rest)}</dl>' if rest else "")
                    + (f'<p class="il-latest"><span>לאחרונה</span><time>{date_he(last["date"])}</time> <strong>{e(last["title"])}</strong> {e(last["summary"])}{src_links(last)}</p>' if last else ""))
        # his way: the club he came from (when the transfers page has it), then each season's team; the moments of each season under it
        steps = []
        arr = arrival_of(x)
        if arr:
            steps.append(f'<li class="il-step origin"><span class="il-season">לפני לה מאסיה</span><strong>{IL_FLAG}{e(arr[0])}</strong></li>')
        for season, tslug, src in career(p["name_he"]):
            ms = [i for i in items if season_of(i["date"]) == season and (i["date"] in fact_dates(p) or "בכורה" in i["title"])]   # only the milestones
            now = season == NOW
            marks = "".join(f'<li><time>{date_he(i["date"])}</time> {e(i["title"])}</li>' for i in ms)
            href = f'{r}teams/{tslug}.html' if now else f'{r}teams/index.html#s{season[:4]}-{tslug}'
            steps.append(f'<li class="il-step{" now" if now else ""}"{" aria-current=\"step\"" if now else ""}><span class="il-season num">{season}</span>'
                         f'<strong><a href="{href}">{e(team_name(tslug))}</a></strong>{" <span class=il-nowtag>העונה</span>" if now else ""}'
                         + (f'<ul class="il-marks">{marks}</ul>' if ms else "")
                         + "</li>")
        path = f'<ol class="il-path">{"".join(steps)}</ol>'
        # achievements: the facts the channel stated (gold) and the dated moments; a moment on a fact's date is that fact
        # a debut is always a milestone; so is every fact the channel stated
        facts, fact_date = p.get("facts", []), fact_dates(p)
        ach = [(i["date"], date_he(i["date"]), i["title"], i["summary"], i["date"] in fact_date or "בכורה" in i["title"], src_links(i)) for i in items]
        for f in facts:
            if f in fact_date.values() and any(fact_date.get(i["date"]) == f for i in items):
                continue
            mm = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", f)
            mo = re.search(r"ב(" + "|".join(HE_MONTHS) + r") (\d{4})", f)
            if mm:
                key, label = f"{mm[3]}-{int(mm[2]):02d}-{int(mm[1]):02d}", date_he(f"{mm[3]}-{int(mm[2]):02d}-{int(mm[1]):02d}")
            elif mo:
                key, label = f"{mo[2]}-{HE_MONTHS.index(mo[1]) + 1:02d}-00", f"{mo[1]} {mo[2]}"
            else:
                key, label = "0", ""
            ach.append((key, label, f, "", True, ""))
        ach.sort(key=lambda a: a[0], reverse=True)
        achievements = "".join(f'<li class="{"gold" if g else ""}"><time>{d}</time><div><strong>{e(t)}</strong>{f"<span>{e(sm)}</span>" if sm else ""}{sl}</div></li>'
                               for _, d, t, sm, g, sl in ach)
        # the texts about him: those that name him in the title or open with him, and his own review; newest first
        own = {f"players/{slug}.html"} | ({f"reviews/{REVIEW_OF[slug]['slug']}.html"} if slug in REVIEW_OF else set())
        texts = [t for t in texts_about(own) if t[2] in own or name1 in t[1] or p["name_he"] in t[1]
                 or (t[0] != "סיקור" and (name1 in post(t[3])["paras"][0] or p["name_he"] in post(t[3])["paras"][0]))]
        news = "".join(f'<li><a href="{r}{h}"><time>{date_he(post(i)["date"])}</time><span class="il-kind">{k}</span><strong>{e(t)}</strong></a></li>' for k, t, h, i, _ in texts)
        tabs = [("overview", "סקירה", overview, None), ("path", "מסלול באקדמיה", path, None),
                ("ach", "הישגים", f'<ol class="il-ach">{achievements}</ol>' if ach else '<p class="il-none">עוד אין הישגים מתועדים.</p>', len(ach)),
                ("news", "כתבות ועדכונים", f'<ul class="il-news">{news}</ul>' if news else '<p class="il-none">עוד אין כתבות עליו.</p>', len(texts))]
        tablist = "".join(f'<button type="button" role="tab" id="t-{slug}-{k}" aria-controls="tp-{slug}-{k}" aria-selected="{"true" if j == 0 else "false"}"{" tabindex=-1" if j else ""}>'
                          f'{lbl}{f" <span class=num>{c}</span>" if c else ""}</button>' for j, (k, lbl, _, c) in enumerate(tabs))
        panels = "".join(f'<section class="il-panel" role="tabpanel" id="tp-{slug}-{k}" aria-labelledby="t-{slug}-{k}">'
                         f'<h3 class="il-panel-title">{lbl}</h3>{body}</section>' for k, lbl, body, _ in tabs)
        index.append(f'<a href="#p-{slug}">{e(p["name_he"])}</a>')
        blocks.append(f"""<article class="il-feature" id="p-{slug}" aria-labelledby="il-{slug}">
  <div class="il-photo">{photo(slug, r, p['name_he'])}</div>
  <div class="il-body">
    <p class="il-kicker">{e(p.get('status_tag', ''))}</p>
    <h2 class="il-name" id="il-{slug}"><a href="{r}players/{slug}.html">{e(p['name_he'])}</a></h2>
    <p class="il-lat" lang="en" dir="ltr">{e(p['name_lat'])}</p>
    <p class="il-bio">{e(p['bio_he'])}</p>
    <dl class="il-keys">{"".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in keys)}</dl>
    <div class="il-tabs" data-tabs>
      <div class="il-tablist" role="tablist" aria-label="על {e(p['name_he'])}">{tablist}</div>
      {panels}
    </div>
    <p class="il-more"><a href="{r}players/{slug}.html">לעמוד של {e(name1)} {ARROW}</a></p>
  </div>
</article>""")
    v = next(v for v in REVIEWS if v["slug"] == "gai-assulin")
    index += ['<a href="#il-past">לפני כולם</a>']
    out = [head("הפינה הישראלית", "הישראלים של לה מאסיה: אוריין גורן ועומרי וייס שרעבי, המסלול שלהם, ציר זמן והישגים, וגיא אסולין שקדם להם.", r, path="israeli.html"), topbar(r, "israeli")]
    out.append(f"""<main id="main" class="il">
<section class="band il-hero" aria-labelledby="il-title"><div class="il-hero-bg" aria-hidden="true"></div><div class="wrap">
  <p class="il-eyebrow">מישראל ללה מאסיה</p>
  <h1 class="il-title" id="il-title">הפינה הישראלית</h1>
  <p class="il-intro">{e(ic['intro_he'])}</p>
  <div class="il-route" aria-hidden="true"><span>{IL_FLAG}ישראל</span><svg class="il-line" viewBox="0 0 300 24" preserveAspectRatio="none"><path d="M2 20 C 90 -6, 210 -6, 298 20"/></svg><span><img class="il-crest" src="assets/il-fcb.webp" alt="" width="81" height="83" decoding="async">ברצלונה</span></div>
  <nav class="il-index" aria-label="בעמוד הזה">{"".join(index)}</nav>
</div></section>
<section class="band yarn il-players" aria-label="הישראלים באקדמיה"><div class="wrap">{"".join(blocks)}</div></section>
<section class="band il-past" id="il-past" aria-labelledby="il-past-t"><div class="wrap">
  <div class="il-past-grid">
    <div class="il-past-photo">{photo(v['slug'], r, v['name'])}</div>
    <div class="il-past-text">
      <p class="il-eyebrow">מהעבר · גיא אסולין</p>
      <h2 class="il-past-title" id="il-past-t">לפני כולם</h2>
      <div class="il-past-story">{paras(v['id'], 2)}</div>
      <p class="il-more"><a href="{r}reviews/{v['slug']}.html">לסיקור המלא על גיא אסולין {ARROW}</a></p>
    </div>
  </div>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "israeli.html").write_text("".join(out), encoding="utf-8")


def all_results():
    """Every result the site has (the weekend summaries and the teams' recent results), newest first, each game once."""
    allr = [{**x, "team": t["slug"]} for t in D["teams"] for x in t.get("recent_results", [])] + D.get("results", [])
    best = {}
    for x in allr:   # the same game in both lists: the fuller record wins
        k = (x["team"], x["date"])
        if k not in best or len(x) > len(best[k]):
            best[k] = x
    return sorted(best.values(), key=lambda x: (x["date"], x.get("time") or ""), reverse=True)


def build_matches():
    """matches.html is gone (the games are on the home page and each team's page): the old address leads to the home page's games."""
    (ROOT / "matches.html").write_text(f"""<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>משחקים · {SITE}</title>
<meta http-equiv="refresh" content="0; url=index.html#results"><link rel="canonical" href="{SITE_URL}#results"><meta name="robots" content="noindex">
</head><body><p><a href="index.html#results">המשחקים והתוצאות נמצאים בעמוד הבית</a></p></body></html>""", encoding="utf-8")

# the direction of a move on the transfers board: in, an arrow coming down into the line; out, one going up and away
TX_ARROW = {"in": '<svg viewBox="0 0 16 16"><path d="M8 2v10M3.5 7.5 8 12l4.5-4.5M3 14.5h10" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
            "out": '<svg viewBox="0 0 16 16"><path d="M8 13V3M3.5 7.5 8 3l4.5 4.5M3 14.5h10" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'}


# the kinds of move the admin's lists name (field "type" in content.json transfer_windows), and the word before the other club
TX_TYPE = {"buy": "רכישה", "sale": "מכירה", "free": "העברה חופשית", "unknown": "סכום לא ידוע", "loan": "השאלה",
           "loan_return": "חזרה מהשאלה", "loan_end": "סיום השאלה"}
TX_FROM = {"loan_return": "חזר מ־", "loan_end": "חזר ל־"}


def build_transfers():
    """transfers.html: who joined the academy's teams and who left, window by window and team by team, from the club's graphics.
    Filters (window, team, kind, a name or club) work in the page itself (site.js)."""
    r = ""
    W = D["transfer_windows"]
    last_pos = {}   # a player who left is no longer in players.json: his position from the last squad that had him
    for season in sorted(SEASONS):
        for t in SEASONS[season].values():
            for p in t["players"]:
                if p.get("pos"):
                    last_pos[p["name_he"]] = p["pos"]
    def row(m, kind, w):
        # who he is: for an arrival, the player of that name in that team (two players can share a name)
        x = (next((y for y in PDB if y["name_he"] == m["name_he"] and y["team"] == m["team"]), None) or pdb_by_name(m["name_he"])) if kind == "in" else None
        # a player who left has no profile (he is not in players.json): his name leads to the review about him, if any
        rev = next((v for v in LISTED if v["name"] == m["name_he"] and v not in LEGENDS), None)
        href = f"{r}players/{x['id']}.html" if x else (_squad_href(m, r) if kind == "in" else f"{r}reviews/{rev['slug']}.html" if rev else None)
        name = f'<a href="{href}">{e(m["name_he"])}</a>' if href else e(m["name_he"])
        pos = m.get("pos_he") or ((x.get("position_he") or x["pos"]) if x else ("" if kind == "in" else last_pos.get(m["name_he"], "")))
        born = (x or {}).get("born") or ""
        age = f'<span data-born="{born}">{age_on(born, BUILT)}</span>' if len(born) == 10 else "–"
        unknown = w.get("unknown_he", "טרם ידוע")
        club = e(m["club_he"]) if m["club_he"] else f'<span class="unknown">{e(unknown)}</span>'
        src = f'<a class="src" href="{TG}{m["source"]}">מקור</a>' if m.get("source") else ""
        # the kind of move, where the admin's list says it; else a loan, or a plain arrival or departure
        kind_he = TX_TYPE.get(m.get("type")) or ("השאלה" if m.get("loan") else ("הגעה" if kind == "in" else "עזיבה"))
        tag_cls = " loan" if m.get("loan") or m.get("type") in ("loan_return", "loan_end") else ""
        fee = f'<span class="tx-fact">תמורת <bdi class="num">{e(m["fee_he"])}</bdi></span>' if m.get("fee_he") else ""
        when = f'<span class="tx-fact">ב־<bdi class="num">{date_he(m["date"])}</bdi></span>' if m.get("date") else ""
        league = f'<small class="tx-league">{e(m["league_he"])}</small>' if m.get("league_he") else ""
        text = f'{m["name_he"]} {m["club_he"] or unknown} {pos}'
        # the contract, where Transfermarkt's squad list has it (only a player who is in the squad now)
        tm = tm_of(m["team"], m["name_he"]) if kind == "in" else {}
        contract = f'<span class="tx-fact">חוזה עד <bdi class="num">{e(tm["contract"])}</bdi></span>' if tm.get("contract") else ""
        who = " · ".join(x for x in (e(pos), f'בן {age}' if age != "–" else "") if x)
        return (f'<li class="tx-row" data-w="{w["id"]}" data-team="{m["team"]}" data-kind="{kind}"{" data-loan" if m.get("loan") else ""} data-text="{e(text)}">'
                f'<span class="tx-arrow" aria-hidden="true">{TX_ARROW[kind]}</span>'
                f'<strong class="tx-name">{name}</strong>'
                f'<span class="tx-club"><small>{TX_FROM.get(m.get("type")) or ("הגיע מ־" if kind == "in" else "עבר ל־")}</small>{club}{league}</span>'
                f'<small class="tx-sub">{who}</small>'
                f'<span class="tx-meta"><span class="tx-tag {kind}{tag_cls}">{e(kind_he)}</span>'
                f'<span class="tx-tag tx-win">{e(w["window_he"])}</span>{fee}{when}{contract}{src}</span></li>')
    teams = list(dict.fromkeys(m["team"] for w in W for m in w["arrivals"] + w["departures"]))
    order = [slug for _, rungs in LADDER for slug, *_ in rungs]
    teams.sort(key=order.index)
    def col(kind, rows_html):
        label, none = ("הגיעו", "אין הגעות") if kind == "in" else ("עזבו", "אין עזיבות")
        return (f'<div class="tx-col" data-col="{kind}"><h3 class="tx-col-head"><span class="tx-arrow" aria-hidden="true">{TX_ARROW[kind]}</span>{label} <span class="num count"></span></h3>'
                f'<ol class="tx-list">{rows_html}</ol><p class="tx-empty" hidden>{none}</p></div>')
    sections = []
    for slug in teams:
        came = "".join(row(m, "in", w) for w in W for m in w["arrivals"] if m["team"] == slug)
        went = "".join(row(m, "out", w) for w in W for m in w["departures"] if m["team"] == slug)
        sections.append(f"""<section class="tx-team" id="tx-{slug}" data-team="{slug}" aria-labelledby="t-{slug}">
  <h2 class="tx-team-head" id="t-{slug}"><a href="{r}teams/{slug}.html">{e(team_name(slug))}</a>
    <button type="button" class="tx-fold" aria-expanded="true" aria-controls="txc-{slug}"><span class="sr-only">כיווץ או הרחבה של {e(team_name(slug))}</span><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3 4.5 6 7.5 9 4.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button></h2>
  <div class="tx-cols" id="txc-{slug}">{col("in", came)}{col("out", went)}</div>
</section>""")
    windows = "".join(f'<option value="{w["id"]}">{e(w["window_he"])} (עונת {e(w["season"])})</option>' for w in W)
    chips = '<label><input type="radio" name="team" value="" checked><span>כל הקבוצות</span></label>' + "".join(
        f'<label><input type="radio" name="team" value="{t}"><span>{e(team_name(t))}</span></label>' for t in teams)
    out = [head("הגעות ועזיבות", f"מי הגיע לקבוצות האקדמיה של בארסה ומי עזב, {W[0]['window_he']}.", r, path="transfers.html"), topbar(r, "transfers")]
    out.append(f"""<main id="main" class="tx"><section class="band navy page-head tx-top"><div class="wrap">
  <h1 class="knit knit-xl">הגעות ועזיבות</h1>
  <p class="lede">מי הצטרף לכל קבוצה באקדמיה ומי עזב אותה, לפי חלון העברות. כל החלונות הקודמים נשמרים כאן: בחרו "כל החלונות" לארכיון המלא.</p>
  <dl class="tx-stats" aria-live="polite">
    <div class="in"><dt>הגעות</dt><dd class="num" id="n-in">0</dd></div>
    <div class="out"><dt>עזיבות</dt><dd class="num" id="n-out">0</dd></div>
    <div><dt>מתוכן בהשאלה</dt><dd class="num" id="n-loan">0</dd></div>
  </dl>
</div></section>
<section class="band yarn tx-board"><div class="wrap">
  <form class="tfilter tx-filter" id="tfilter" role="search" aria-label="סינון הגעות ועזיבות">
    <fieldset class="tx-chips"><legend class="sr-only">קבוצת גיל</legend><div class="tx-chips-row">{chips}</div></fieldset>
    <div class="tx-fields">
      <label>חלון העברות<select name="w">{windows}<option value="">כל החלונות (ארכיון)</option></select></label>
      <label>סוג<select name="kind"><option value="">הכול</option><option value="in">הגעות</option><option value="out">עזיבות</option><option value="loan">השאלות</option></select></label>
      <label class="grow">חיפוש<input type="search" name="q" placeholder="שם שחקן או מועדון" autocomplete="off"></label>
    </div>
  </form>
  {"".join(f'<p class="wnote" data-w="{w["id"]}">{e(w["note_he"])}</p>' for w in W if w.get("note_he"))}
  <p class="tnone" id="tnone" hidden>לא נמצאו העברות שמתאימות לסינון.</p>
  {"".join(sections)}
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "transfers.html").write_text("".join(out), encoding="utf-8")


GRAD = json.loads((ROOT / "data/graduates.json").read_text(encoding="utf-8"))
# the workbook's countries (Hebrew) as the world map names them (England plays in the United Kingdom's shape)
GEO = {"ספרד": "Spain", "איטליה": "Italy", "אנגליה": "United Kingdom", 'ארה"ב': "United States of America", "קטאר": "Qatar",
       "צרפת": "France", "פורטוגל": "Portugal", "יוון": "Greece", "הולנד": "Netherlands", "קרואטיה": "Croatia", "גרמניה": "Germany",
       "טורקיה": "Turkey", "בלגיה": "Belgium", "דנמרק": "Denmark", "יפן": "Japan", "הונגריה": "Hungary", "מקסיקו": "Mexico", "ברזיל": "Brazil"}


def graduates_world(r):
    """The graduates playing outside Barcelona's first team (data/graduates.json): a world map, cards and a list,
    with filters by country, league, position, age and club (site.js draws the map and does the filtering)."""
    gs = sorted(GRAD["graduates"], key=lambda g: (g.get("tier") or 9, g.get("country") or "", g["name_he"]))
    def yrs(g):
        a, b = g.get("masia_from"), g.get("masia_to")
        return f"{a}–{b}" if a and b else str(a or b or "")
    def step(c, league=""):
        to = c.get("to") if isinstance(c.get("to"), int) else ""
        where = ", ".join(e(x) for x in (c.get("country"), league) if x)
        return (f'<li><bdi class="num" dir="ltr">{c.get("from", "")}{"–" + str(to) if to else "–" if c.get("from") else ""}</bdi> <bdi>{e(club_he(c["club"]))}</bdi>'
                f'{" <small>(השאלה)</small>" if c.get("loan") else ""}{f" <small class=\"where\">· {where}</small>" if where else ""}</li>')
    def path(g):
        """The career from Barcelona on; the current club (the last step, when it is the club the graduate plays for) gets its league."""
        steps = from_barca(g["career"])
        last = steps[-1] if steps else None
        cur = last and not isinstance(last.get("to"), int) and club_he(last["club"]) == club_he(g.get("club") or "")
        return "".join(step(c, league_he(g.get("league")) if cur and c is last else "") for c in steps)
    def from_barca(career):
        """The career as the page shows it: from Barcelona on (the clubs before it stay in graduates.json)."""
        k = next((i for i, c in enumerate(career) if re.search(r"barcelona|barça|barca", c["club"], re.I)), 0)
        return career[k:]
    def review(g):
        v = next((v for v in LISTED if v["name"] == g["name_he"]), None)
        return f'<a class="more" href="{r}reviews/{v["slug"]}.html">לסיקור {ARROW}</a>' if v else ""
    def face(g):
        v = next((v for v in LISTED if v["name"] == g["name_he"]), None)
        key = next((k for k in (g["name_he"], v and v["slug"]) if k and PHOTOS.get(k)), None)
        if key:
            return f'<img src="{thumb(r + PHOTOS[key][0]["src"])}" alt="" loading="lazy" decoding="async" width="72" height="72">'
        return f'<b>{e(initials(g["name_he"]))}</b>'
    cards, rows = [], []
    for g in gs:
        club = e(g.get("club_he") or "")
        if g.get("loan") and g.get("parent"):
            club += f' <small class="loan">בהשאלה מ־<bdi>{e(g["parent"])}</bdi></small>'
        attrs = (f'data-country="{e(g.get("country", ""))}" data-geo="{GEO.get(g.get("country"), "")}" data-league="{e(g.get("league", ""))}" '
                 f'data-pos="{e(g.get("pos", ""))}" data-b="{g.get("born", "")}" data-text="{e(" ".join(str(g.get(k, "")) for k in ("name_he", "name_lat", "club_he", "club")))}"')
        where = " · ".join(e(x) for x in (g.get("country"), league_he(g.get("league"))) if x)
        age = f'<span data-born="{g["born"]}">{age_on(g["born"], BUILT)}</span>' if g.get("born") else "–"
        cards.append(f"""<li class="gcard" {attrs}>
  <span class="gface" aria-hidden="true">{face(g)}</span>
  <div class="gbody"><h3>{e(g['name_he'])} <span class="lat-s" lang="en" dir="ltr">{e(g['name_lat'])}</span></h3>
  <p class="gmeta">{e(g.get('pos', ''))}{' · ' + e(g['pos2']) if g.get('pos2') else ''} · בן {age}</p>
  <p class="gclub">{club or 'ללא קבוצה'}</p><p class="gmeta">{where or 'שחקן חופשי'}</p>
  <p class="gmeta">בלה מאסיה: <bdi class="num" dir="ltr">{yrs(g)}</bdi></p>
  {f'<details class="gcareer"><summary>מסלול הקריירה</summary><ol>{path(g)}</ol></details>' if g.get('career') else ''}
  {review(g)}</div>
</li>""")
        rows.append(f'<tr {attrs}><td class="name">{e(g["name_he"])}</td><td class="num" data-l="גיל">{age}</td><td data-l="עמדה">{e(g.get("pos", ""))}</td>'
                    f'<td data-l="מועדון">{club or "ללא קבוצה"}</td><td data-l="מדינה">{e(g.get("country", "")) or "–"}</td><td data-l="ליגה">{e(league_he(g.get("league"))) or "–"}</td>'
                    f'<td class="num" data-l="בלה מאסיה"><bdi dir="ltr">{yrs(g)}</bdi></td></tr>')
    opts = lambda key: "".join(f"<option>{e(v)}</option>" for v in sorted({g.get(key) for g in gs if g.get(key)}))
    return f"""<div class="rib alt" aria-hidden="true"></div>
<section class="band navy gworld" id="world" aria-labelledby="world-title"><div class="wrap">
  <h2 class="knit knit-l" id="world-title">בוגרי לה מאסיה בעולם</h2>
  <div class="gviews" role="group" aria-label="תצוגה">
    <button type="button" data-view="map" aria-pressed="true">מפה</button><button type="button" data-view="cards" aria-pressed="false">כרטיסים</button><button type="button" data-view="list" aria-pressed="false">רשימה</button>
  </div>
  <form class="tfilter" id="gfilter" aria-label="סינון בוגרים">
    <label>מדינה<select name="country"><option value="">כל המדינות</option>{opts('country')}</select></label>
    <label>ליגה<select name="league"><option value="">כל הליגות</option>{"".join(f'<option value="{e(v)}">{e(league_he(v))}</option>' for v in sorted({g["league"] for g in gs if g.get("league")}, key=league_he))}</select></label>
    <label>עמדה<select name="pos"><option value="">כל העמדות</option>{opts('pos')}</select></label>
    <label>גיל<select name="age"><option value="">כל הגילים</option><option value="0-21">עד 21</option><option value="22-25">22–25</option><option value="26-29">26–29</option><option value="30-99">30 ומעלה</option></select></label>
    <label class="grow">מועדון או שם<input type="search" name="q" placeholder="למשל ג'ירונה או Kubo" autocomplete="off"></label>
  </form>
  <p class="gcount" aria-live="polite"><b class="num" id="gn">{len(gs)}</b> בוגרים</p>
  <div class="gmap" id="gmap" data-src="{r}assets/world.json" aria-label="מפת העולם: מדינות עם בוגרי לה מאסיה"></div>
  <ul class="gcards" id="gcards">{"".join(cards)}</ul>
  <table class="grid glist" id="glist" hidden><thead><tr><th>שחקן</th><th>גיל</th><th>עמדה</th><th>מועדון</th><th>מדינה</th><th>ליגה</th><th>בלה מאסיה</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
  <p class="tnone" id="gnone" hidden>לא נמצאו בוגרים שמתאימים לסינון.</p>
  <p class="note">מקור המפה: Natural Earth (נחלת הכלל).</p>
</div></section>"""


# ---------------------------------------------------------------- graduates: the hall of fame and the first team's pitch

def _pic(src, w, h, credit, page):
    return {"s": src, "w": w, "h": h, "c": credit, "p": page}


def hall_of_fame(r):
    """The legends as a museum gallery: one exhibit each, the one in the middle lit. Only what the site holds is shown:
    the years in the first team, the note, and where data/content.json (legends) or graduates.json give them, the position,
    the years at La Masia, the shirt number and honours (fields pos_he, masia, number, honours). A missing fact is left out."""
    leg_review = {v["name"]: v for v in LEGENDS}
    land = {l[0]: l for l in LANDING}
    items = []
    for l in D["legends"]:
        v = next((x for n, x in leg_review.items() if l["name_he"].split()[-1] in n or n.split()[0] in l["name_he"]), None)
        g = next((x for x in GRAD["graduates"] if x["name_lat"] == l["name_lat"]), None)
        pic = None
        own = ROOT / f"assets/legends/{re.sub(r'[^a-z]+', '-', unicodedata.normalize('NFD', l['name_lat']).encode('ascii', 'ignore').decode().lower()).strip('-')}.webp"
        if own.exists():   # the hall's own portrait, sent by the page's admin
            from PIL import Image
            with Image.open(own) as im:
                w, h = im.size
            pic = _pic(f"{r}assets/legends/{own.name}", w, h, SOCIAL, TG.rstrip("/"))
        elif v and v["slug"] in land:   # the landing screen's portrait of the man, cropped for a tall frame
            _, _, artist, lic, page = land[v["slug"]]
            pic = _pic(f"{r}assets/landing/{v['slug']}-man.jpg", 900, 1250, f"{artist}, {lic}" if artist else SOCIAL, page or TG.rstrip("/"))
        elif v and PHOTOS.get(v["slug"]):
            ph = PHOTOS[v["slug"]][0]
            pic = _pic(r + ph["src"], ph["w"], ph["h"], SOCIAL if ph["license"] == "טלגרם" else f'{ph["artist"]}, {ph["license"]}', ph["page"])
        masia = l.get("masia") or (f'{g["masia_from"]}-{g["masia_to"]}' if g and g.get("masia_from") and g.get("masia_to") else "")
        items.append({"n": l["name_he"], "l": l["name_lat"], "y": l["years"], "m": masia, "pos": l.get("pos_he") or (g or {}).get("pos", ""),
                      "num": l.get("number"), "h": [f'{t["comp_he"]}: {t["n"]}' for t in l.get("titles", [])], "t": l.get("titles_total"), "ph": pic,
                      "rev": f"{r}reviews/{v['slug']}.html" if v else ""})
    def exhibit(k, it):
        img = (f'<img src="{it["ph"]["s"]}" width="{it["ph"]["w"]}" height="{it["ph"]["h"]}" alt="{e(it["n"])}" loading="{"eager" if k < 2 else "lazy"}" decoding="async">'
               if it["ph"] else f'<span class="hof-mono" aria-hidden="true">{e(initials(it["n"]))}</span>')
        facts = " · ".join(x for x in (e(it["pos"]), f'בקבוצה הראשונה <bdi class="num">{e(it["y"])}</bdi>') if x)
        return (f'<li class="hof-item" data-k="{k}"><button type="button" class="hof-exhibit" aria-haspopup="dialog" aria-label="{e(it["n"])}, {e(it["y"])}">'
                f'<span class="hof-light" aria-hidden="true"></span><span class="hof-frame">{img}</span>'
                f'<span class="hof-plaque"><strong>{e(it["n"])}</strong><span class="hof-lat" lang="en" dir="ltr">{e(it["l"])}</span>'
                f'<span class="hof-facts">{facts}</span></span></button></li>')
    blob = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    arrow = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    return f"""<section class="band hof" id="hall" aria-labelledby="hof-title">
  <div class="hof-room" aria-hidden="true"></div>
  <div class="wrap hof-head">
    <h2 class="knit hof-title" id="hof-title">היכל התהילה</h2>
  </div>
  <div class="hof-stage">
    <button type="button" class="hof-arrow hof-prev" aria-label="האגדה הקודמת">{arrow("M9 6l6 6-6 6")}</button>
    <ol class="hof-track" tabindex="0" aria-label="היכל התהילה: {len(items)} אגדות">{"".join(exhibit(k, it) for k, it in enumerate(items))}</ol>
    <button type="button" class="hof-arrow hof-next" aria-label="האגדה הבאה">{arrow("M15 6l-6 6 6 6")}</button>
  </div>
  <div class="wrap hof-foot"><div class="hof-progress" aria-hidden="true"><span></span></div><p class="hof-count num" aria-live="polite"><span>1</span> / {len(items)}</p></div>
  <dialog class="hof-dialog" aria-labelledby="hofd-name"><div class="hofd">
    <button type="button" class="hofd-close" aria-label="סגירה"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg></button>
    <figure class="hofd-pic"><img alt=""><figcaption></figcaption></figure>
    <div class="hofd-text"><h3 id="hofd-name"></h3><p class="hofd-lat" lang="en" dir="ltr"></p><dl></dl><p class="hofd-note"></p><ul class="hofd-honours"></ul><p class="hofd-more"></p></div>
  </div></dialog>
  <script type="application/json" class="hof-data">{blob}</script>
</section>"""


# where each detailed position stands on the pitch (x: 0 left to 100 right as the team attacks up the page, y: 0 their goal-line ahead, 100 own)
PITCH_SPOT = {"שוער": (50, 95), "בלם": (50, 85), "מגן שמאלי": (15, 74), "מגן ימני": (85, 74), "קשר אחורי": (50, 63),
              "קשר מרכזי": (50, 46.5), "קשר התקפי": (50, 30), "קשר שמאלי": (16, 42), "קשר ימני": (84, 42),
              "כנף שמאל": (16, 17), "כנף ימין": (84, 17), "חלוץ שני": (50, 22), "חלוץ": (50, 13)}
PITCH_ZONE = {"שוער": "gk", "הגנה": "def", "קשר": "mid", "התקפה": "att"}


def first_team_pitch(r):
    """The academy's graduates in this season's first team, on a pitch at night: each where his position stands,
    with his photo (or this season's shirt), name, number and position; a click opens his details beside the pitch."""
    gft = {g["name_he"]: g for g in D["graduates_first_team"]}
    men = []
    for x in [x for x in PDB if x["team"] == "first-team"]:
        t = tm_of("first-team", x["name_he"])
        pos = t.get("tm_pos") or gft.get(x["name_he"], {}).get("position_he") or x["pos"]
        if pos not in PITCH_SPOT:
            pos = {"הגנה": "בלם", "קשר": "קשר מרכזי", "התקפה": "חלוץ", "שוער": "שוער"}.get(x["pos"], "קשר מרכזי")
        key = player_photo_key(x)
        ph = PHOTOS[key][0] if key else None
        born = x.get("born") or t.get("born") or ""
        g = gft.get(x["name_he"], {})
        men.append({"id": x["id"], "n": x["name_he"], "l": x.get("name_lat") or "", "num": x.get("number"), "pos": pos,
                    "zone": PITCH_ZONE.get(TM_GROUP.get(pos, x["pos"]), "mid"), "spot": PITCH_SPOT[pos],
                    "b": born if len(born) == 10 and x["id"] not in NO_BIRTHDATE else "", "debut": g.get("debut_year"),
                    "nat": t.get("nat", ""), "height": t.get("height", ""), "foot": t.get("foot", ""), "contract": t.get("contract", ""),
                    "joined": t.get("joined", ""), "href": f"{r}players/{x['id']}.html",
                    "ph": ({"s": r + ph["src"], "t": thumb(r + ph["src"]), "w": ph["w"], "h": ph["h"],
                            "c": SOCIAL if ph["license"] == "טלגרם" else f'{ph["artist"]}, {ph["license"]}', "p": ph["page"]} if ph else None)})
    # players who share a spot stand side by side on that line, spread so that no two overlap
    by = {}
    for m in men:
        by.setdefault(m["spot"], []).append(m)
    for (x0, y0), group in by.items():
        k = len(group)
        for i, m in enumerate(sorted(group, key=lambda m: m["num"] or 99)):
            off = (i - (k - 1) / 2) * (28 if k <= 3 else 76 / k)
            m["x"], m["y"] = max(9, min(91, x0 + off)), y0
    # a gentle perspective: the far end of the pitch is a little narrower than the near one
    def proj(x, y):
        w = 0.84 + 0.16 * y / 100
        return round(50 + (x - 50) * w, 2), y
    def fig(m):
        px, py = proj(m["x"], m["y"])
        pic = (f'<img src="{m["ph"]["t"]}" width="240" height="300" alt="" loading="lazy" decoding="async">' if m["ph"]
               else f'<img class="ft-kit" src="{r}assets/kit/front-s.webp?v={KIT_V}" width="260" height="382" alt="" loading="lazy" decoding="async">')
        num = f'<b class="num">{m["num"]}</b>' if m["num"] else ""
        return (f'<li class="ft-man" style="--x:{px}%;--y:{py}%"><button type="button" class="ft-player" data-id="{m["id"]}" data-zone="{m["zone"]}"'
                f' aria-label="{e(m["n"])}, {e(m["pos"])}{", מספר " + str(m["num"]) if m["num"] else ""}">'
                f'<span class="ft-fig">{pic}</span><span class="ft-plate">{num}<strong>{e(m["n"])}</strong><small>{e(m["pos"])}</small></span></button></li>')
    # the pitch's lines, drawn in the same perspective (viewBox 100 x 140)
    def P(x, y):
        a, b = proj(x, y / 1.4)
        return f"{a:.2f} {b * 1.4:.2f}"
    def path(pts, close=False):
        return "M" + " L".join(P(x, y) for x, y in pts) + (" Z" if close else "")
    lines = [path([(4, 4), (96, 4), (96, 136), (4, 136)], True), path([(4, 70), (96, 70)]),
             path([(24, 4), (24, 24), (76, 24), (76, 4)]), path([(38, 4), (38, 11), (62, 11), (62, 4)]),
             path([(24, 136), (24, 116), (76, 116), (76, 136)]), path([(38, 136), (38, 129), (62, 129), (62, 136)])]
    circle = path([(50 + 13 * __import__("math").cos(t / 24 * 6.2832), 70 + 13 * 1.4 * __import__("math").sin(t / 24 * 6.2832) / 1.4) for t in range(25)])
    zones = {"att": (0, 22), "mid": (22, 68), "def": (68, 90), "gk": (90, 100)}
    zone_paths = "".join(f'<path class="zone zone-{z}" d="{path([(0, a * 1.4), (100, a * 1.4), (100, b * 1.4), (0, b * 1.4)], True)}"/>' for z, (a, b) in zones.items())
    blob = json.dumps({m["id"]: {k: v for k, v in m.items() if k not in ("spot", "x", "y")} for m in men}, ensure_ascii=False).replace("</", "<\\/")
    return f"""<section class="band ftp" id="first-team" aria-labelledby="ft-title">
  <div class="wrap">
    <h2 class="knit ftp-title" id="ft-title">בוגרי לה מאסיה בקבוצה הראשונה</h2>
    <div class="ftp-layout">
      <div class="ft-pitch" data-zone="">
        <div class="ft-grass" aria-hidden="true"></div>
        <svg class="ft-lines" viewBox="0 0 100 140" preserveAspectRatio="none" aria-hidden="true">{zone_paths}<g class="lines">{"".join(f'<path d="{d}"/>' for d in lines)}<path d="{circle}"/></g></svg>
        <ul class="ft-men" aria-label="הבוגרים בקבוצה הראשונה">{"".join(fig(m) for m in sorted(men, key=lambda m: m["y"]))}</ul>
      </div>
      <aside class="ft-panel" aria-live="polite" aria-label="פרטי השחקן">
        <p class="ft-hint">בחרו שחקן על המגרש כדי לראות את הפרטים שלו.</p>
      </aside>
    </div>
  </div>
  <script type="application/json" class="ft-data">{blob}</script>
</section>"""


def build_graduates():
    """graduates.html: the hall of fame, the academy's players in the first team today on a pitch, the world map, and Messi on La Masia."""
    r = ""
    q = PICKS["messi_quote"]
    world = graduates_world(r)
    out = [head("בוגרים", "בוגרי לה מאסיה בעולם: מפה, כרטיסים ורשימה של הבוגרים שמשחקים מחוץ לברצלונה, הבוגרים בסגל הבוגרת והאגדות.", r, path="graduates.html"), topbar(r, "graduates")]
    out.append(f"""<main id="main"><h1 class="sr-only">בוגרים ואגדות</h1>
{hall_of_fame(r)}
<div class="rib alt" aria-hidden="true"></div>
{first_team_pitch(r)}
<div class="rib" aria-hidden="true"></div>
{world}
<div class="rib alt" aria-hidden="true"></div>
<section class="band grana"><div class="wrap">
  <blockquote class="quote">{paras(q)}</blockquote>
  <p class="sources"><a href="{TG}{q}">לפוסט בערוץ</a></p>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "graduates.html").write_text("".join(out), encoding="utf-8")


def build_lineup():
    """lineup.html: build your own eleven from the academy's current players (the work is in assets/lineup.js)."""
    r = ""
    players, teams = [], []
    for p in ROSTER:
        if not p["name_he"]:
            continue
        name, _, pics = roster_face(p, r)
        t = team_name(p["team"])
        if t not in teams:
            teams.append(t)
        players.append({"id": p["id"], "n": name, "l": (PDB_ID.get(p["id"]) or {}).get("name_lat") or "", "a": initials(name), "t": t, "ph": {**pics[0], "s": thumb(pics[0]["s"])} if pics else None,
                        "g": {"שוער": "G", "הגנה": "D", "קשר": "M", "התקפה": "A"}.get(p["pos_short"], "")})
    data = json.dumps(players, ensure_ascii=False).replace("</", "<\\/")
    FORMS = {"4-3-3": ["DDDD", "MMM", "AAA"], "4-2-3-1": ["DDDD", "MM", "AMA", "A"], "4-4-2": ["DDDD", "MMMM", "AA"], "4-1-4-1": ["DDDD", "M", "MMMM", "A"],
             "3-4-3": ["DDD", "MMMM", "AAA"], "3-5-2": ["DDD", "MMMMM", "AA"], "5-3-2": ["DDDDD", "MMM", "AA"]}
    XS = {1: [50], 2: [32, 68], 3: [20, 50, 80], 4: [13, 37.5, 62.5, 87], 5: [10, 30, 50, 70, 90]}
    def mini(rows):   # the formation's dots on a little pitch, where lineup.js puts the players
        dots = [(50, 89)] + [(x, 69 - i * 57.5 / (len(rows) - 1) - (abs(x - 50) / 18 if len(row) > 2 else 0)) for i, row in enumerate(rows) for x in XS[len(row)]]
        return ('<svg viewBox="0 0 40 52" aria-hidden="true"><rect x="1" y="1" width="38" height="50" rx="2"/><path d="M1 26h38M13 1v6h14V1M13 51v-6h14v6"/>'
                + "".join(f'<circle cx="{x * .4:.1f}" cy="{y * .52:.1f}" r="2.1"/>' for x, y in dots) + "</svg>")
    forms = "".join(f'<label class="xi-form"><input type="radio" name="formation" value="{f}"{" checked" if f == "4-3-3" else ""}>{mini(rows)}<bdi class="ltr">{f}</bdi></label>'
                    for f, rows in FORMS.items())
    icon = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>'
    tabs = "".join(f'<button type="button" role="tab" class="xi-tab" data-g="{g}" aria-selected="{"true" if not g else "false"}">{n}</button>'
                   for g, n in (("", "הכל"), ("G", "שוערים"), ("D", "הגנה"), ("M", "קישור"), ("A", "התקפה")))
    out = [head("בניית הרכב", "בונים הרכב משחקני כל קבוצות לה מאסיה: מערך, ספסל וקפטן, שמירה במכשיר, ייצוא לתמונה ושיתוף.", r, path="lineup.html"), topbar(r, "lineup")]
    out.append(f"""<main id="main"><section class="band navy lineup xi"><div class="wrap">
  <div class="xi-head">
    <h1 class="xi-title">בניית הרכב</h1>
    <div class="xi-tools" role="toolbar" aria-label="פעולות על ההרכב">
      <button type="button" class="xi-btn" id="store" disabled>{icon("M5 3h11l3 3v15H5zM8 3v6h8V3M8 21v-7h8v7")}<span>שמירה</span></button>
      <span class="xi-saved"><select id="saved" class="xi-sel" aria-label="הרכבים שמורים"></select><button type="button" class="xi-btn xi-ico" id="unsave" hidden aria-label="מחיקת ההרכב מהרשימה">{icon("M5 7h14M10 7V4h4v3M7 7l1 14h8l1-14")}</button></span>
      <button type="button" class="xi-btn" id="clear" disabled>{icon("M4 12a8 8 0 1 0 2.4-5.7M4 4v5h5")}<span>איפוס</span></button>
      <button type="button" class="xi-btn" id="share" disabled>{icon("M8 12l8-5M8 12l8 5M18 7a2 2 0 1 0 0-.1M6 12a2 2 0 1 0 0-.1M18 17a2 2 0 1 0 0-.1")}<span>שיתוף</span></button>
      <button type="button" class="xi-btn xi-main" id="export">{icon("M12 4v11M7 10l5 5 5-5M5 20h14")}<span>ייצוא לתמונה</span></button>
    </div>
  </div>
  <p class="xi-note" id="lnote" aria-live="polite">בוחרים מקום על המגרש או על הספסל, ואז שחקן. גוררים שחקן אל שחקן אחר כדי להחליף ביניהם.</p>
  <div class="xi-board">
    <div class="xi-field">
      <fieldset class="xi-forms"><legend class="sr-only">מערך</legend>{forms}</fieldset>
      <div class="xi-stage">
        <div class="xi-pitch" id="pitch" data-kit="assets/kit/front-s.webp?v={KIT_V}" data-kit-gk="assets/kit/gk-front-s.webp?v={KIT_V}"><svg class="xi-lines" viewBox="0 0 100 130" preserveAspectRatio="none" aria-hidden="true"><path d="M4 4h92v122H4zM4 65h92M24 4v19h52V4M38 4v7h24V4M24 126v-19h52v19M38 126v-7h24v7M41 23a10 10 0 0 0 18 0M41 107a10 10 0 0 1 18 0"/><circle cx="50" cy="65" r="11"/><circle cx="50" cy="65" r=".7" class="dot"/></svg>
        </div>
      </div>
      <div class="xi-benchbar"><h2 class="xi-benchtitle">ספסל</h2><div class="xi-bench" id="bench"></div></div>
    </div>
    <dialog class="xi-pool" id="picker" aria-labelledby="picker-title">
      <div class="xi-poolhead">
        <div class="xi-poolrow"><h2 class="xi-pooltitle" id="picker-title" tabindex="-1">שחקנים</h2><button type="button" class="xi-btn xi-ico" id="picker-close" aria-label="סגירה">{icon("M6 6l12 12M18 6L6 18")}</button></div>
        <div class="xi-poolrow">
          <input type="search" class="xi-q" id="picker-q" placeholder="חיפוש לפי שם" aria-label="חיפוש שחקן לפי שם" autocomplete="off" enterkeyhint="search">
          <select id="picker-team" class="xi-sel" aria-label="קבוצה"><option value="">כל הקבוצות</option>{''.join(f"<option>{e(t)}</option>" for t in teams)}</select>
        </div>
        <div class="xi-tabs" role="tablist" aria-label="עמדה">{tabs}</div>
      </div>
      <ul class="xi-grid" id="picker-list"></ul>
    </dialog>
  </div>
  <div class="xi-menu" id="xi-menu" hidden role="group" aria-label="פעולות על השחקן">
    <button type="button" data-act="swap">החלפה</button><button type="button" data-act="move">הזזה</button><button type="button" data-act="cap" aria-pressed="false">קפטן</button><button type="button" data-act="drop">הסרה</button>
  </div>
  <dialog class="xi-export" id="exporter" aria-labelledby="ex-title">
    <div class="xi-exhead"><h2 class="xi-pooltitle" id="ex-title">ייצוא ההרכב לתמונה</h2><button type="button" class="xi-btn xi-ico" id="ex-close" aria-label="סגירה">{icon("M6 6l12 12M18 6L6 18")}</button></div>
    <div class="xi-exbody">
      <div class="xi-preview"><img id="ex-preview" alt="תצוגה מקדימה של התמונה"></div>
      <div class="xi-exopts">
        <label class="xi-field-l">כותרת<input type="text" id="ex-title-in" class="xi-q" maxlength="40" placeholder="ההרכב שלי"></label>
        <fieldset class="xi-seg"><legend>גודל</legend>
          <label><input type="radio" name="ratio" value="4:5" checked><span><bdi class="ltr">4:5</bdi> פוסט</span></label>
          <label><input type="radio" name="ratio" value="9:16"><span><bdi class="ltr">9:16</bdi> סטורי</span></label>
          <label><input type="radio" name="ratio" value="1:1"><span><bdi class="ltr">1:1</bdi> ריבוע</span></label>
        </fieldset>
        <fieldset class="xi-seg"><legend>עיצוב</legend>
          <label><input type="radio" name="look" value="pitch" checked><span>מגרש</span></label>
          <label><input type="radio" name="look" value="barca"><span>בארסה</span></label>
          <label><input type="radio" name="look" value="plain"><span>מינימלי</span></label>
        </fieldset>
        <label class="xi-check"><input type="checkbox" id="ex-bench" checked><span>להציג את הספסל</span></label>
        <div class="xi-exact"><button type="button" class="xi-btn xi-main" id="ex-download">{icon("M12 4v11M7 10l5 5 5-5M5 20h14")}<span>הורדה</span></button><button type="button" class="xi-btn" id="ex-share">{icon("M8 12l8-5M8 12l8 5M18 7a2 2 0 1 0 0-.1M6 12a2 2 0 1 0 0-.1M18 17a2 2 0 1 0 0-.1")}<span>שיתוף התמונה</span></button></div>
      </div>
    </div>
  </dialog>
</div></section>
</main>
<script type="application/json" id="lineup-data">{data}</script>
<script src="assets/lineup.js?v={ASSET_V}" defer></script>""")
    out.append(footer(r))
    (ROOT / "lineup.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- search

def build_search():
    """assets/search.json: everything the search box can find: players (Hebrew and Latin names), teams, reviews,
    articles and news. Addresses are from the site's root; site.js loads the file the first time someone searches."""
    items, seen = [], set()
    def add(t, k, h, sub, lat=""):
        key = (t, h)
        if key not in seen:
            seen.add(key)
            items.append({"t": t, "k": k, "h": h, "s": sub, "l": lat})
    lat_of = {x["name_he"]: x.get("name_lat") or "" for x in PDB if x["name_he"]}   # the first team's too
    for p in D["players"]:
        add(p["name_he"], "שחקן", f"players/{p['slug']}.html", team_name(p["team"]), p["name_lat"])
    for _, rungs in LADDER:
        for slug, name, lat, age, coach, src in rungs:
            add(name, "קבוצה", f"teams/{slug}.html", f"מאמן: {coach}", lat)
            squad = TEAMS[slug]["squad"] if slug in TEAMS else D.get("squads", {}).get(slug, [])
            for x in squad:
                n = x["name_he"].replace(" (קפטן)", "")
                href = _squad_href({"name_he": n}, "", slug) or f"teams/{slug}.html"
                add(n, "שחקן", href, f"{name} · {x['pos_short']}".strip(" ·"), lat_of.get(n, ""))
    for v in LISTED:
        add(v["name"], "סיקור", f"reviews/{v['slug']}.html", date_he(post(v["id"])["date"]), lat_of.get(v["name"], ""))
    for a in PICKS["articles"]:
        add(a["title"], "כתבה", f"articles/{a['slug']}.html", date_he(post(a["id"])["date"]))
    for n in all_news():
        add(n["title"], "אקטואליה", f"news/{n['id']}.html", f"{n['tag']} · {date_he(post(n['id'])['date'])}")
    for x in D.get("upcoming", []) + all_results():   # games: a result, or a game to come
        if x in D.get("upcoming", []) and x["date"] < BUILT:
            continue
        what = f'{team_name(x["team"])} מול {x["opponent_he"]}' + (f' {x["score"]}' if x.get("score") else "")
        add(what, "משחק", f"teams/{x['team']}.html#games-title", f'{date_he(x["date"])} · {x.get("comp", "")}'.strip(" ·"), RUNGS[x["team"]][2])
    for g in GRAD["graduates"]:
        add(g["name_he"], "בוגר", f"graduates.html?view=cards&q={urllib.parse.quote(g['name_lat'])}#world",
            " · ".join(x for x in (g.get("club_he"), g.get("country")) if x), " · ".join(x for x in (g["name_lat"], g.get("club")) if x))
    for w in D["transfer_windows"]:
        for m in w["arrivals"] + w["departures"]:
            add(m["name_he"], "הגעות ועזיבות", "transfers.html", f"{team_name(m['team'])} · {m['club_he'] or 'טרם ידוע'} · {w['window_he']}")
    (ROOT / "assets/search.json").write_text(json.dumps(items, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(items)


def build_sitemap():
    """sitemap.xml and robots.txt: every page a search engine should know (not the redirect page), dated by the content."""
    day = content_date()
    pages = sorted(f.relative_to(ROOT).as_posix() for f in ROOT.rglob("*.html")
                   if ".git" not in f.parts and "node_modules" not in f.parts and 'name="robots" content="noindex"' not in f.read_text(encoding="utf-8"))
    def loc(pth):
        return SITE_URL + (pth[:-len("index.html")] if pth.endswith("index.html") else pth)
    urls = "".join(f"<url><loc>{e(loc(pth))}</loc><lastmod>{day}</lastmod></url>\n" for pth in pages)
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /data/\n\nSitemap: {SITE_URL}sitemap.xml\n", encoding="utf-8")
    return len(pages)


def serve_webp():
    """On every page, a photo that has a WebP copy (tools/make_webp.py) is served as WebP. Link previews
    (the <meta> tags) keep the JPEG, which every network reads."""
    jpg = re.compile(r'(assets/(?:players|news|articles|landing)/[\w./-]+?)\.jpg')
    sub = lambda m: m.group(1) + ".webp" if (ROOT / (m.group(1) + ".webp")).exists() else m.group(0)
    for f in ROOT.rglob("*.html"):
        if ".git" in f.parts:
            continue
        s = f.read_text(encoding="utf-8")
        parts = re.split(r"(<meta [^>]*>)", s)
        out = "".join(p if p.startswith("<meta ") else jpg.sub(sub, p) for p in parts)
        if out != s:
            f.write_text(out, encoding="utf-8")


def open_outside_links():
    """Every link that leaves the site (the channel, Instagram, photo credits, sharing) opens in a new tab,
    so the reader's place on the site stays open. Done over the finished pages, so every page and every link is covered."""
    tag = re.compile(r'<a (?![^>]*\btarget=)([^>]*\bhref="https?://(?!lamasiaisrael1899\.github\.io)[^"]*"[^>]*)>')
    for f in ROOT.rglob("*.html"):
        if ".git" in f.parts:
            continue
        html = f.read_text(encoding="utf-8")
        new = tag.sub(lambda m: f'<a {m.group(1)} target="_blank" rel="noopener">', html)
        if new != html:
            f.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    build_home()
    build_reviews_index()
    for v in REVIEWS:
        build_review(v)
    for x in PDB:
        build_profile(x)
    for g, rungs in LADDER:
        for t in rungs:
            build_team_page(g, *t)
    build_articles_index()
    build_news_index()
    build_matches()
    build_extras()
    build_teams()
    build_locker_trial()
    build_players_index()
    for a in PICKS["articles"]:
        build_article(a)
    news = all_news()
    for it in news:
        build_news(it)
    build_israeli()
    build_graduates()
    build_transfers()
    build_lineup()
    build_search()
    open_outside_links()
    serve_webp()
    build_sitemap()
    print("built", 7 + 1 + 2 + 4 + len(REVIEWS) + len(PDB) + len(RUNGS) + 1 + len(PICKS["articles"]) + len(news), "pages")
