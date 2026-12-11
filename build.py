"""Build the static La Masia site from data/content.json, data/picks.json and data/posts.json.

Run:  python build.py   (writes index.html, israeli.html, graduates.html, reviews/, players/, teams/, articles/ next to this file)
"""
import json
from html import escape as e
from pathlib import Path

# ---------------------------------------------------------------- data and settings
ROOT = Path(__file__).parent   # the site folder (this file sits in it)
# every piece of content (players, teams, articles, results) comes from this one file
D = json.loads((ROOT / "data/content.json").read_text(encoding="utf-8"))
TG = "https://t.me/la_masiafcb/"   # a source number N links to this channel's post N
TEAMS = {t["slug"]: t for t in D["teams"]}
PLAYERS = {p["slug"]: p for p in D["players"]}
# the order the teams appear in, and the short names used in tight spots (tabs, labels)
TEAM_ORDER = ["first-team", "barca-atletic", "juvenil-a", "juvenil-b"]
EXTRA_TEAM_NAMES = {"infantil-a": "אינפאנטיל א'"}
SHORT_NAMES = {"first-team": "הבוגרת", "barca-atletic": "אתלטיק", "juvenil-a": "נוער א'", "juvenil-b": "נוער ב'"}
SITE = "לה מאסיה"


def team_name(slug):
    """A team's Hebrew name from its slug (its id in content.json)."""
    return TEAMS[slug]["name_he"] if slug in TEAMS else EXTRA_TEAM_NAMES.get(slug, slug)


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


def head(title, desc, r, extra=""):
    """The top of every page: title, description, fonts, styles, and the script that applies the saved colours.
    r is the way back to the site folder from the page ("" or "../"), so links work from any depth."""
    full = f"{title} · {SITE}" if title != SITE else f"{SITE} · האקדמיה של ברצלונה בעברית"
    return f"""<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(desc)}">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#12397a">
<link rel="icon" href="{r}assets/logo/medallion.webp">
<link rel="preload" href="{r}assets/fonts/karantina-700-hebrew.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/site.css">
<script>(()=>{{const d=document.documentElement,m=matchMedia('(prefers-color-scheme: dark)'),c=document.querySelector('meta[name=theme-color]');d.classList.add('js');
window.setTheme=()=>{{let t,k;try{{t=localStorage.getItem('theme');k=window.kitPick||localStorage.getItem('kit');d.dataset.tone=localStorage.getItem('tone')==='blend'?'blend':'sharp'}}catch(e){{}}if(t!=='light'&&t!=='dark')t=m.matches?'dark':'light';d.dataset.theme=t;const K={{third:['#2e1a6b','#1c0f45'],black:['#161512','#0e0d0a'],lace:['#172f34','#0d1d20']}};if(K[k])d.dataset.kit=k;else delete d.dataset.kit;c.content=(K[k]||['#12397a','#0a1d45'])[t==='dark'?1:0]}};setTheme();m.addEventListener('change',setTheme)}})()</script>{extra}
</head>
<body>
<a class="skip" href="#main">דילוג לתוכן</a>
"""


# the menu links: (address, label, section)
NAV = [("index.html#reviews", "סיקורים", "reviews"), ("index.html#articles", "כתבות", "articles"),
       ("players/index.html", "שחקנים", "players"), ("teams/barca-atletic.html", "קבוצות", "teams"),
       ("israeli.html", "הפינה הישראלית", "israeli"), ("graduates.html", "בוגרים", "graduates"),
       ("index.html#about", "אודות", "about")]


def topbar(r, current=None, home=False):
    """The floating menu with the logo, plus the settings panel (shirts, colour mode, light/dark)."""
    items = []
    for href, label, key in NAV:
        cur = ' aria-current="page"' if key == current else ""
        if home and href.startswith("index.html#"):
            href = href[len("index.html"):]
        items.append(f'<li><a href="{r + href}"{cur}>{label}</a></li>')
    brand = f"{r}index.html"   # the logo always leads back to the home page, opening included
    return f"""<header class="band blau top-band float" style="padding-block:0">
  <div class="wrap top">
    <a class="brand" href="{brand}"><img src="{r}assets/logo/full.webp" alt="" width="48" height="50">{SITE}</a>
    <nav aria-label="ניווט ראשי"><ul>{''.join(items)}</ul></nav>
    <button class="gear" type="button" aria-expanded="false" aria-controls="settings" aria-label="הגדרות"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg></button>
    <div class="settings" id="settings" hidden>
      <fieldset class="rack"><legend>איזו חולצה בא לכם שהאתר ילבש?</legend>
        <div class="rail">
          <label class="shirt"><input type="radio" name="kit" value="home"><svg viewBox="0 0 100 124" aria-hidden="true"><g class="cloth"><defs><pattern id="kit-home" width="22" height="10" patternUnits="userSpaceOnUse"><rect width="11" height="10" fill="#1a4fa0"/><rect x="11" width="11" height="10" fill="#8a0c38"/></pattern></defs><path d="M50 15v-4.5a5 5 0 1 0-5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M50 15 17 30h66z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M35 27 18 33 5 54l15 8 6-11v63h48V51l6 11 15-8-13-21-17-6c-4 8-26 8-30 0z" fill="url(#kit-home)"/><path d="M35 27c4 8 26 8 30 0" fill="none" stroke="#e9b949" stroke-width="2.5"/></g></svg><span>בית</span></label>
          <label class="shirt"><input type="radio" name="kit" value="third"><svg viewBox="0 0 100 124" aria-hidden="true"><g class="cloth"><defs><linearGradient id="kit-third" x1="0" y1="0" x2="0" y2="1"><stop offset=".25" stop-color="#0e0b14"/><stop offset="1" stop-color="#5b33c4"/></linearGradient></defs><path d="M50 15v-4.5a5 5 0 1 0-5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M50 15 17 30h66z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M35 27 18 33 5 54l15 8 6-11v63h48V51l6 11 15-8-13-21-17-6c-4 8-26 8-30 0z" fill="url(#kit-third)"/><path d="M35 27c4 8 26 8 30 0M20 33l-6 11M80 33l6 11" fill="none" stroke="#6b45d6" stroke-width="2.5"/><circle cx="50" cy="66" r="9" fill="#e8b779"/></g></svg><span>סגולה</span></label>
          <label class="shirt"><input type="radio" name="kit" value="black"><svg viewBox="0 0 100 124" aria-hidden="true"><g class="cloth"><path d="M50 15v-4.5a5 5 0 1 0-5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M50 15 17 30h66z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><path d="M35 27 18 33 5 54l15 8 6-11v63h48V51l6 11 15-8-13-21-17-6c-4 8-26 8-30 0z" fill="#111110"/><path d="M35 27c4 8 26 8 30 0M18 33l-7 13M82 33l7 13M27 52v61M73 52v61" fill="none" stroke="#d9b45a" stroke-width="1.6"/><circle cx="50" cy="66" r="9" fill="#d9b45a"/></g></svg><span>שחורה</span></label>
          <label class="shirt"><input type="radio" name="kit" value="lace"><svg viewBox="0 0 100 124" aria-hidden="true"><g class="cloth"><defs><clipPath id="kit-lace-body"><path d="M35 27 18 33 5 54l15 8 6-11v63h48V51l6 11 15-8-13-21-17-6c-4 8-26 8-30 0z"/></clipPath><linearGradient id="kit-lace-shade" x1="0" y1="0" x2="0" y2="1"><stop offset=".5" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></linearGradient></defs><path d="M50 15v-4.5a5 5 0 1 0-5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M50 15 17 30h66z" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"/><g clip-path="url(#kit-lace-body)"><image href="{r}assets/lace-art.webp" x="-6" y="20" width="112" height="112" preserveAspectRatio="xMidYMid slice"/><rect width="100" height="124" fill="url(#kit-lace-shade)"/></g><path d="M35 27c4 8 26 8 30 0" fill="none" stroke="#111" stroke-width="4"/><path d="M35 27c4 8 26 8 30 0M7 51l13 7M93 51l-13 7M74 56v56" fill="none" stroke="#e3b07a" stroke-width="2"/></g></svg><span>תחרה</span></label>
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


def footer(r):
    """The bottom of every page: links to the channels, and the unofficial-site note."""
    return f"""<div class="rib" aria-hidden="true"></div>
<footer class="band navy about" id="about">
  <div class="wrap">
    <h2 class="knit knit-l">אודות</h2>
    <div class="links">
      <a href="https://t.me/la_masiafcb">טלגרם: לה מאסיה</a>
      <a href="https://www.instagram.com/lamasia_barcamanil/">אינסטגרם: לה מאסיה</a>
      <a href="https://t.me/barcamaniail">טלגרם: בארסה מאניה</a>
      <a href="https://www.instagram.com/barcamanil/">אינסטגרם: בארסה מאניה</a>
    </div>
    <p class="disclaimer">אתר אוהדים לא רשמי, ללא קשר למועדון ברצלונה. המידע מבוסס על הפוסטים בערוץ, ומעודכן ל-{date_he(D['updated'])}.</p>
  </div>
</footer>
<div class="fringe" aria-hidden="true"></div>
<script src="{r}assets/site.js" defer></script>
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
    """A player's card in a grid: initials and position, name, team, birth year, status."""
    born = year(p.get("born"))
    caption = [f"<span>{e(team_name(p['team']))}</span>", f"<span>{e(p['position_he'])}</span>"]
    if born:
        caption.append(f'<span class="num">{born}</span>')
    return f"""<li class="plate"><a href="{r}players/{p['slug']}.html">
  <div class="face" aria-hidden="true"><b>{monogram(p)}</b><i>{e(p['pos_short'])}</i></div>
  <h3>{e(p['name_he'])}</h3>
  <p class="caption">{''.join(caption)}</p>
  <p class="caption" style="border:0;padding-top:0;margin-top:2px"><span class="status">{e(p['status_tag'])}</span></p>
</a></li>"""


def result_cls(score):
    """Win, draw or loss for a score, to colour the result."""
    try:
        a, b = (int(x) for x in score.split("-"))
    except (ValueError, AttributeError):
        return "", "?"
    return ("w", "נ") if a > b else (("d", "ת") if a == b else ("l", "ה"))


def results_table(t):
    """A team's recent results as a table."""
    rows = []
    for g in t["recent_results"]:
        cls, letter = result_cls(g["score"])
        where = {True: "בית", False: "חוץ"}.get(g.get("home"), "")
        rows.append(f"<tr><td><time>{date_he(g['date'])}</time></td><td class='name'>{e(g['opponent_he'])}</td>"
                    f"<td><bdi class='ltr score'>{e(g['score'])}</bdi></td><td><span class='res {cls}' aria-label='{letter}'>{letter}</span></td>"
                    f"<td class='hide-s'>{e(g.get('comp') or '')}</td><td class='hide-s'>{where}</td></tr>")
    if not rows:
        return '<p class="meta">אין תוצאות אחרונות בערוץ.</p>'
    return ("<table class='grid'><caption>תוצאות אחרונות</caption><thead><tr><th>תאריך</th><th>יריבה</th>"
            "<th>תוצאה</th><th><span class='sr'>ניצחון, תיקו או הפסד</span></th><th class='hide-s'>מסגרת</th><th class='hide-s'>מגרש</th></tr></thead><tbody>"
            + "".join(rows) + "</tbody></table><p class='meta' style='margin-top:8px'>התוצאה מוצגת עם בארסה ראשונה. נ: ניצחון, ת: תיקו, ה: הפסד.</p>")


# ---------------------------------------------------------------- the channel's own words
# every sentence on the site comes from a post, as written; only the headlines are the site's.
# picks.json says which posts go where; posts.json holds their text (made by analysis/make_posts.py)
PICKS = json.loads((ROOT / "data/picks.json").read_text(encoding="utf-8"))
POSTS = json.loads((ROOT / "data/posts.json").read_text(encoding="utf-8"))
REVIEWS = PICKS["reviews"]
GROUPS = PICKS["review_groups"]
CURRENT = [v for v in REVIEWS if v.get("group") in GROUPS]
FAILED = [v for v in REVIEWS if v.get("group") == PICKS["review_failed"]]
LEGENDS = [v for v in REVIEWS if v.get("legend")]
REVIEW_OF = {v["player"]: v for v in REVIEWS if v.get("player")}
# photos per player (Wikimedia Commons with credit, and the channel's own) and per article (the image it ran with);
# an article about one player also borrows that player's photos
PHOTOS = json.loads((ROOT / "data/photos.json").read_text(encoding="utf-8"))
ARTICLE_PHOTOS = {"marset-gavi": "gavi", "cubarsi-u17": "cubarsi", "campos-debut": "alex-campos",
                  "ebrima-radio": "ebrima-tunkara", "cubillo-ebrima": "ebrima-tunkara",
                  "marset-goren": "orian-goren", "mayans-world-cup": "sergi-mayans"}


SOCIAL = "מתוך הרשתות החברתיות או לפי סעיף 27א' לחוק זכויות יוצרים"  # credit for the channel's own photos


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
            f'<img width="{p["w"]}" height="{p["h"]}" alt="{e(alt)}" decoding="async">'
            f'<figcaption>צילום: <a href="{p["p"]}">{e(p["a"])}</a><span>{" · " + e(p["l"]) if p["l"] else ""}</span></figcaption></figure>')


def post(i):
    return POSTS[str(i)]


def paras(i, limit=None):
    """A post's paragraphs, line breaks kept."""
    return "".join("<p>" + "<br>".join(e(l) for l in par.split("\n")) + "</p>" for par in post(i)["paras"][:limit])


def opening(i):
    """The first real paragraph of a post (skipping a short line before it)."""
    ps = post(i)["paras"]
    return next((p for p in ps if len(p) >= 80), ps[0])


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
    return f"""<li class="rcard" style="--i:{i % 9}"><a href="{r}reviews/{v['slug']}.html">
  {badge}
  <h3>{e(v['name'])}</h3>
  <p>{e(excerpt(opening(v['id']), 130))}</p>
  <span class="rfoot"><time>{date_he(d['date'])}</time>{ARROW}</span>
</a></li>"""


def alist(items, r):
    """Articles as a list: headline, date, the article's opening words."""
    return "".join(f"""<li style="--i:{n}"><a href="{r}articles/{a['slug']}.html"><h3>{e(a['title'])}</h3><time>{date_he(post(a['id'])['date'])}</time><p>{e(excerpt(opening(a['id']), 150))}</p></a></li>"""
                   for n, a in enumerate(items))


# ---------------------------------------------------------------- home

def build_home():
    """index.html: the opening, the motto, reviews, articles and news, player of the day."""
    r = ""
    out = [head(SITE, "כל מה שקורה באקדמיה של ברצלונה, בעברית: סיקורים, כתבות ואקטואליה מלה מאסיה.", r,
                # the opening's four logo layers are fetched first, so the big logo is ready the moment the page shows
                '\n<link rel="preload" href="assets/logo/shield.webp" as="image" fetchpriority="high">'
                '\n<link rel="preload" href="assets/logo/captain.webp" as="image" fetchpriority="high">'
                '\n<link rel="preload" href="assets/logo/banner.webp" as="image" fetchpriority="high">'
                '\n<link rel="preload" href="assets/logo/medallion.webp" as="image" fetchpriority="high">'
                # arriving from the menu logo's grow animation: known before the first paint, so the big logo shows in that very frame
                '\n<script>try{if(sessionStorage.getItem(\'logo-back\'))document.documentElement.dataset.arrive=\'logo\'}catch(e){}</script>'
                '\n<script src="assets/intro.js" defer></script>')]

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
  </div>
</section>
""")
    out.append(topbar("", home=True))
    # the motto, word by word
    words = " ".join(f'<span style="--i:{n}">{e(w)}</span>' for n, w in enumerate(PICKS["motto"].split()))
    out.append(f"""<main id="main">
<div class="unroll" id="unroll">
  <section class="band grana lead-band motto" aria-labelledby="lead-title">
    <div class="wrap">
      <h1 class="knit knit-xl" id="lead-title">{words}</h1>
    </div>
  </section>
</div>
<div class="rib alt" aria-hidden="true"></div>
""")

    # reviews: the player profiles
    out.append(f"""<section class="band yarn" id="reviews" aria-labelledby="reviews-title">
  <div class="wrap">
    <h2 class="knit knit-l" id="reviews-title">סיקורים</h2>
    <ul class="reviews">{''.join(rcard(v, r, i) for i, v in enumerate(CURRENT[:9]))}</ul>
    <p class="all"><a href="reviews/index.html">לכל הסיקורים {ARROW}</a></p>
  </div>
</section>
<div class="rib" aria-hidden="true"></div>
""")

    # articles and news
    news = []
    for n, it in enumerate(PICKS["news"]):
        d = post(it["id"])
        tag_cls = "tag grana" if it["tag"] in ("קבוצה בוגרת", "נבחרות") else "tag"
        news.append(f"""<li style="--i:{n}"><a href="{TG}{it['id']}">
  <p class="meta"><span class="{tag_cls}">{e(it['tag'])}</span><time>{date_he(d['date'])}</time></p>
  <h4>{e(it['title'])}</h4>
  <p>{e(excerpt(d['paras'][0], 200))}</p>
</a></li>""")
    out.append(f"""<section class="band grana" id="articles" aria-labelledby="articles-title">
  <div class="wrap">
    <h2 class="knit knit-l" id="articles-title">כתבות ואקטואליה</h2>
    <div class="press">
      <div><h3 class="knit knit-m">כתבות</h3><ul class="article-list">{alist(PICKS['articles'], r)}</ul></div>
      <div class="newsbox"><h3 class="knit knit-m">אקטואליה</h3><ul class="news">{''.join(news)}</ul></div>
    </div>
  </div>
</section>
<div class="rib alt" aria-hidden="true"></div>
""")

    # player of the day: one review a day, the same for everyone that day
    pool = []
    for v in CURRENT:
        p = PLAYERS.get(v.get("player"))
        meta = f"{team_name(p['team'])} · {p['position_he']}" if p else date_he(post(v["id"])["date"])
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

def build_reviews_index():
    """reviews/index.html: every review, then the legends."""
    r = "../"
    out = [head("סיקורים", "סיקורי שחקנים של לה מאסיה: מאיפה הגיעו ואיך צמחו באקדמיה.", r), topbar(r, "reviews")]
    out.append(f"""<main id="main"><section class="band navy page-head"><div class="wrap">
  <h1 class="knit knit-xl">סיקורים</h1>
</div></section>
<div class="rib" aria-hidden="true"></div>
<section class="band yarn" aria-labelledby="cur-title"><div class="wrap">
  <h2 class="knit knit-m" id="cur-title">שחקני האקדמיה</h2>
  {''.join(f'<h3 class="knit knit-s rgroup">{e(g)}</h3><ul class="reviews">' + ''.join(rcard(v, r, i) for i, v in enumerate(x for x in CURRENT if x["group"] == g)) + '</ul>' for g in GROUPS)}
</div></section>
<div class="rib" aria-hidden="true"></div>
<section class="band yarn" aria-labelledby="fail-title"><div class="wrap">
  <h2 class="knit knit-m" id="fail-title">{e(PICKS["review_failed"])}</h2>
  <ul class="reviews">{''.join(rcard(v, r, i) for i, v in enumerate(FAILED))}</ul>
</div></section>
<div class="rib alt" aria-hidden="true"></div>
<section class="band yarn2" aria-labelledby="leg-title"><div class="wrap">
  <h2 class="knit knit-m" id="leg-title">אגדות</h2>
  <ul class="reviews">{''.join(rcard(v, r, i) for i, v in enumerate(LEGENDS))}</ul>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "reviews").mkdir(exist_ok=True)
    (ROOT / "reviews/index.html").write_text("".join(out), encoding="utf-8")


def build_review(v):
    """reviews/<slug>.html: one review, as posted."""
    r = "../"
    d = post(v["id"])
    p = PLAYERS.get(v.get("player"))
    cap = ""
    if p:
        cap = (f'<p class="caption" style="max-width:60ch;margin-top:18px;font-size:1rem"><span>{e(team_name(p["team"]))}</span>'
               f'<span>{e(p["position_he"])}</span><span><a href="{r}players/{p["slug"]}.html">לעמוד השחקן</a></span></p>')
    group = LEGENDS if v.get("legend") else FAILED if v in FAILED else CURRENT
    k = group.index(v)
    more = [group[(k + j) % len(group)] for j in range(1, 4) if len(group) > j]
    out = [head(v["name"], f"סיקור: {v['name']}. {excerpt(opening(v['id']), 110)}", r, '\n<meta property="og:type" content="article">'),
           topbar(r, "reviews")]
    out.append(f"""<main id="main">
<article>
<header class="band grana page-head">
  <div class="wrap">
    <p class="crumbs"><a href="{r}reviews/index.html">סיקורים</a> / <time>{date_he(d['date'])}</time></p>
    <h1 class="knit knit-xl">{e(v['name'])}</h1>{cap}
  </div>
</header>
<div class="rib alt" aria-hidden="true"></div>
<div class="band yarn">
  <div class="wrap prose">{photo(v['slug'], r, v['name'])}{''.join(paras(i) for i in [v['id'], *v.get('parts', [])])}{tg_link(v['id'])}</div>
</div>
</article>
<div class="rib" aria-hidden="true"></div>
<section class="band navy" aria-labelledby="more-title"><div class="wrap">
  <h2 class="knit knit-m" id="more-title">עוד סיקורים</h2>
  <ul class="reviews">{''.join(rcard(m, r, i) for i, m in enumerate(more))}</ul>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / f"reviews/{v['slug']}.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- players

def build_players_index():
    """players/index.html: every player, grouped by team."""
    r = "../"
    out = [head("שחקנים", "כל שחקני לה מאסיה שהערוץ עוקב אחריהם: בארסה אתלטיק, נוער א' ומעבר.", r), topbar(r, "players")]
    out.append("""<main id="main"><section class="band navy page-head"><div class="wrap">
  <h1 class="knit knit-xl">שחקנים</h1>
</div></section>""")
    groups = [s for s in TEAM_ORDER if any(p["team"] == s for p in D["players"])]
    groups += sorted({p["team"] for p in D["players"]} - set(TEAM_ORDER))
    for i, slug in enumerate(groups):
        ps = [p for p in D["players"] if p["team"] == slug]
        out.append(f"""<div class="rib{' alt' if i % 2 else ''}" aria-hidden="true"></div>
<section class="band {'yarn' if i % 2 == 0 else 'yarn2'}" aria-labelledby="g-{slug}">
  <div class="wrap">
    <h2 class="knit knit-m" id="g-{slug}">{e(team_name(slug))} <span class="meta num">({len(ps)})</span></h2>
    <ul class="plates" style="margin-top:20px">{''.join(plate(p, r) for p in ps)}</ul>
  </div>
</section>""")
    out.append("</main>")
    out.append(footer(r))
    (ROOT / "players").mkdir(exist_ok=True)
    (ROOT / "players/index.html").write_text("".join(out), encoding="utf-8")


def build_player(p):
    """players/<slug>.html: one player's page: the data, then the channel's words about them."""
    r = "../"
    band = "grana" if p["slug"] in ("orian-goren", "omri-weiss-sharabi") else "blau"
    team_link = (f'<a href="{r}teams/{p["team"]}.html">{e(team_name(p["team"]))}</a>' if p["team"] in TEAMS
                 else e(team_name(p["team"])))
    cap = [team_link, e(p["position_he"])]
    if p.get("born") and p["slug"] != "omri-weiss-sharabi":
        cap.append(f'<span class="num">{"נולד " + date_he(p["born"])}</span>')
    if p.get("nationality_he"):
        cap.append(e(p["nationality_he"]))
    v = REVIEW_OF.get(p["slug"])
    if v:   # the opening of their review, and the way to the rest
        story = (f'<h2 class="knit knit-m">מתוך הסיקור</h2>{paras(v["id"], 2)}'
                 f'<p class="all"><a href="{r}reviews/{v["slug"]}.html">לסיקור המלא {ARROW}</a></p>')
    else:
        i = PICKS["player_posts"][p["slug"]]
        story = f'<h2 class="knit knit-m">מהערוץ</h2>{paras(i)}{tg_link(i)}'
    mates = [m for m in D["players"] if m["team"] == p["team"] and m["slug"] != p["slug"]][:4]
    out = [head(p["name_he"], f"{p['name_he']} ({p['name_lat']}), {p['position_he']} ב{team_name(p['team'])}.", r),
           topbar(r, "players")]
    out.append(f"""<main id="main">
<section class="band {band} page-head">
  <div class="wrap">
    <p class="crumbs"><a href="{r}players/index.html">שחקנים</a> / {e(team_name(p['team']))}</p>
    <h1 class="knit knit-xl">{e(p['name_he'])}</h1>
    <p class="lat" lang="en" dir="ltr" style="text-align:right">{e(p['name_lat'])}</p>
    <p class="caption" style="max-width:60ch;margin-top:18px;font-size:1rem">{''.join(f'<span>{c}</span>' for c in cap)}</p>
    <p style="margin-top:14px"><span class="tag" style="background:var(--gold);color:var(--navy)">{e(p['status_tag'])}</span></p>
  </div>
</section>
<div class="rib" aria-hidden="true"></div>
<section class="band yarn">
  <div class="wrap prose">{photo(p['slug'], r, p['name_he'])}{story}</div>
</section>
""")
    if mates:
        out.append(f"""<div class="rib alt" aria-hidden="true"></div>
<section class="band yarn2"><div class="wrap">
  <h2 class="knit knit-m">עוד מ{e(team_name(p['team']))}</h2>
  <ul class="plates" style="margin-top:20px">{''.join(plate(m, r) for m in mates)}</ul>
</div></section>""")
    out.append("</main>")
    out.append(footer(r))
    (ROOT / f"players/{p['slug']}.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- teams

def build_team(t):
    """teams/<slug>.html: one team's page: squad, results, the channel's latest word on them."""
    r = "../"
    switch = "".join(f'<li><a href="{s}.html"{" aria-current=\"page\"" if s == t["slug"] else ""}>{SHORT_NAMES[s]}</a></li>'
                     for s in TEAM_ORDER)
    if t["squad"]:
        rows = "".join(f"<tr><td class='num'>{s.get('number') or ''}</td><td class='name'>{_squad_name(s, r)}</td><td>{e(s['pos_short'])}</td></tr>"
                       for s in t["squad"])
        squad = f"<table class='grid'><caption>סגל</caption><thead><tr><th>מס'</th><th>שחקן</th><th>עמדה</th></tr></thead><tbody>{rows}</tbody></table>"
    else:
        squad = "<h2 class='knit knit-m'>סגל</h2><p class='meta'>הסגל עוד לא פורסם בערוץ.</p>"
    ps = [p for p in D["players"] if p["team"] == t["slug"]]
    tp = PICKS["team_posts"].get(t["slug"])
    word = f'<div class="prose">{paras(tp, 1)}{tg_link(tp)}</div>' if tp else "<div></div>"
    out = [head(t["name_he"], f"{t['name_he']} ({t['name_lat']}): מאמן, מסגרת, תוצאות אחרונות וסגל.", r), topbar(r, "teams")]
    out.append(f"""<main id="main">
<section class="band navy page-head">
  <div class="wrap">
    <h1 class="knit knit-xl">{e(t['name_he'])}</h1>
    <p class="lat" lang="en" dir="ltr" style="text-align:right">{e(t['name_lat'])}</p>
    <nav aria-label="קבוצות האקדמיה"><ul class="switch">{switch}</ul></nav>
  </div>
</section>
<div class="rib" aria-hidden="true"></div>
<section class="band blau">
  <div class="wrap split">
    {word}
    <h2 class="sr">פרטי הקבוצה</h2>
    <ul class="items">
      <li><h3>מאמן</h3><p>{e(t['coach_he'])}</p></li>
      <li><h3>מסגרת</h3><p>{e(t['competition_he'])}</p></li>
    </ul>
  </div>
</section>
<div class="rib alt" aria-hidden="true"></div>
<section class="band yarn">
  <div class="wrap split">
    <div>{results_table(t)}</div>
    <div>{squad}</div>
  </div>
</section>
""")
    if ps:
        out.append(f"""<div class="rib" aria-hidden="true"></div>
<section class="band yarn2"><div class="wrap">
  <h2 class="knit knit-m">השחקנים שאנחנו עוקבים אחריהם</h2>
  <ul class="plates" style="margin-top:20px">{''.join(plate(p, r) for p in ps)}</ul>
</div></section>""")
    out.append("</main>")
    out.append(footer(r))
    (ROOT / "teams").mkdir(exist_ok=True)
    (ROOT / f"teams/{t['slug']}.html").write_text("".join(out), encoding="utf-8")


def _squad_name(s, r):
    """A squad member's name, linked to their page when they have one."""
    match = next((p for p in D["players"] if p["name_he"] == s["name_he"]), None)
    return f'<a href="{r}players/{match["slug"]}.html">{e(s["name_he"])}</a>' if match else e(s["name_he"])


# ---------------------------------------------------------------- articles

def build_article(a):
    """articles/<slug>.html: one article, as posted."""
    r = "../"
    d = post(a["id"])
    others = [o for o in PICKS["articles"] if o["slug"] != a["slug"]][:5]
    out = [head(a["title"], excerpt(opening(a["id"]), 150), r, '\n<meta property="og:type" content="article">'), topbar(r, "articles")]
    out.append(f"""<main id="main">
<article>
<header class="band grana page-head">
  <div class="wrap">
    <p class="crumbs"><a href="{r}index.html#articles">כתבות</a> / <time>{date_he(d['date'])}</time></p>
    <h1 class="knit knit-xl" style="max-width:18ch">{e(a['title'])}</h1>
  </div>
</header>
<div class="rib alt" aria-hidden="true"></div>
<div class="band yarn">
  <div class="wrap prose">{photo(a['slug'], r, a['title'], ARTICLE_PHOTOS.get(a['slug'], ''))}{paras(a['id'])}{tg_link(a['id'])}</div>
</div>
</article>
<div class="rib" aria-hidden="true"></div>
<section class="band navy" aria-labelledby="more-title"><div class="wrap">
  <h2 class="knit knit-m" id="more-title">עוד כתבות</h2>
  <ul class="article-list">{alist(others, r)}</ul>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "articles").mkdir(exist_ok=True)
    (ROOT / f"articles/{a['slug']}.html").write_text("".join(out), encoding="utf-8")


# ---------------------------------------------------------------- Israeli corner, graduates

def build_israeli():
    """israeli.html: the Israeli players and the channel's posts about them."""
    r = ""
    isr = [PLAYERS[s] for s in D["israeli_corner"]["players"]]
    items = "".join(f"""<li><p class="meta"><time>{date_he(post(i['id'])['date'])}</time></p><h3>{e(i['title'])}</h3>
  <div class="prose">{paras(i['id'])}</div><p class="sources"><a href="{TG}{i['id']}">לפוסט בערוץ</a></p></li>"""
                    for i in PICKS["israeli"])
    out = [head("הפינה הישראלית", "הישראלים של לה מאסיה: אוריין גורן ועומרי וייס שרעבי.", r), topbar(r, "israeli")]
    out.append(f"""<main id="main"><section class="band blau page-head"><div class="wrap">
  <h1 class="knit knit-xl">הפינה הישראלית</h1>
</div></section>
<div class="rib" aria-hidden="true"></div>
<section class="band yarn"><div class="wrap split">
  <div><h2 class="knit knit-m">השחקנים</h2><ul class="plates" style="grid-template-columns:repeat(auto-fill, minmax(200px, 1fr));margin-top:20px">{''.join(plate(p, r) for p in isr)}</ul></div>
  <div><h2 class="knit knit-m">מהערוץ</h2><ul class="items">{items}</ul></div>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "israeli.html").write_text("".join(out), encoding="utf-8")


def build_graduates():
    """graduates.html: the academy's players in the first team today, the legends, and Messi on La Masia."""
    r = ""
    grads = "".join(f"<tr><td class='name'>{e(g['name_he'])}</td><td>{e(g['position_he'])}</td><td class='num'>{g['debut_year'] or ''}</td></tr>"
                    for g in D["graduates_first_team"])
    leg_review = {v["name"]: v for v in LEGENDS}
    def leg_name(l):
        v = next((x for n, x in leg_review.items() if l["name_he"].split()[-1] in n or n.split()[0] in l["name_he"]), None)
        return f'<a href="reviews/{v["slug"]}.html">{e(l["name_he"])}</a>' if v else e(l["name_he"])
    legends = "".join(f"<tr><td class='name'>{leg_name(l)}</td><td class='num'><bdi class='ltr'>{e(l['years'])}</bdi></td></tr>"
                      for l in D["legends"])
    q = PICKS["messi_quote"]
    out = [head("בוגרים", "בוגרי לה מאסיה בסגל הבוגרת של ברצלונה, והאגדות שיצאו מהאקדמיה.", r), topbar(r, "graduates")]
    out.append(f"""<main id="main"><section class="band navy page-head"><div class="wrap">
  <h1 class="knit knit-xl">בוגרים ואגדות</h1>
</div></section>
<div class="rib" aria-hidden="true"></div>
<section class="band yarn"><div class="wrap split">
  <table class="grid"><caption>בסגל הבוגרת היום</caption>
    <thead><tr><th>שחקן</th><th>עמדה</th><th>בכורה</th></tr></thead><tbody>{grads}</tbody></table>
  <table class="grid"><caption>אגדות</caption>
    <thead><tr><th>שחקן</th><th>שנים</th></tr></thead><tbody>{legends}</tbody></table>
</div></section>
<div class="rib alt" aria-hidden="true"></div>
<section class="band grana"><div class="wrap">
  <blockquote class="quote">{paras(q)}</blockquote>
  <p class="sources"><a href="{TG}{q}">לפוסט בערוץ</a></p>
</div></section>
</main>""")
    out.append(footer(r))
    (ROOT / "graduates.html").write_text("".join(out), encoding="utf-8")


if __name__ == "__main__":
    build_home()
    build_reviews_index()
    for v in REVIEWS:
        build_review(v)
    build_players_index()
    for p in D["players"]:
        build_player(p)
    for t in D["teams"]:
        build_team(t)
    for a in PICKS["articles"]:
        build_article(a)
    build_israeli()
    build_graduates()
    print("built", 4 + 1 + len(REVIEWS) + 1 + len(D["players"]) + len(D["teams"]) + len(PICKS["articles"]), "pages")
