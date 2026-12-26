"""The coming games of Barça Atlètic and Juvenil A, from the club's own calendars, into content.json "upcoming".

    python3 -I -X utf8 tools/fixtures.py        (news.py fetch runs it too)

The club's league games are replaced by what the calendar says now, so a new kick-off time or date comes in by itself.
A cup or Youth League game that is already in the list only gets its time once the club sets one: until then its own date
("16 או 17 בינואר") says more than the club's placeholder. Games of other teams are never touched.
Times stay in Spain's time; build.py shows them in Israel's."""
import html, json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data/content.json"
PAGES = {"barca-atletic": "https://www.fcbarcelona.es/es/futbol/barca-atletic/calendario",
         "juvenil-a": "https://www.fcbarcelona.es/es/football/juvenil-a/calendario"}
OURS = {"Barça Atlètic", "FC Barcelona"}
COMPS = {"2183": "סגונדה פדרסיון, בית 2", "6047": "ליגת הכבוד, בית 3", "6023": "גביע המלך לנוער", "15163": "ליגת האלופות לנוער"}
LEAGUES = {"2183", "6047"}
CLUBS = {"Osasuna Promesas": "אוסאסונה ב'", "SD Logroñés": "SD לוגרונייס", "Manresa": "מנרסה", "Peña Sport": "פניה ספורט", "Barbastro": "ברבסטרו",
         "Arnedo": "ארנדו", "Reus FC Reddis": "ראוס", "Espanyol B": "אספניול ב'", "Ebro": "אברו", "Calamocha CF": "קלמוצ'ה", "Terrassa": "טרסה",
         "Olot": "אולוט", "Girona B": "ג'ירונה ב'", "UD Logroñés Promesas": "UD לוגרונייס ב'", "Náxara": "נאחרה", "Tudelano": "טודלאנו", "Utebo": "אוטבו",
         "Huesca": "ווסקה", "Real Betis": "בטיס", "Montecarlo": "מונטקרלו", "Gimnastic Manresa A": "ז'ימנסטיק מנרסה", "Maccabi Tel Aviv": "מכבי תל אביב",
         "Sabadell A": "סבאדל", "Racing Club Zaragoza": "רסינג סראגוסה", "Atlético Monzón": "אתלטיקו מונסון", "Osasuna": "אוסאסונה", "Zaragoza": "סראגוסה",
         "Sant Andreu A": "סנט אנדראו", "Badalona A": "בדלונה", "Oberena": "אוברנה", "Damm A": "דאם", "Girona": "ג'ירונה",
         "Valle de Aranguren": "ואייה דה ארנגורן", "Espanyol": "אספניול"}


def games(page):
    """[(fixture id, competition, date, time or "", home side, away side)] of one calendar page."""
    out = {}
    for row in re.findall(r'<li class="[^"]*fixture-result-list__fixture--generic".*?</li>', page, re.S):
        when = re.search(r'data-time="([^"]*)"\s+data-date="(\d{4}-\d\d-\d\d)"', row)
        comp = re.search(r'<span class="visually-hidden">\s*([\d.]+)\s*</span>', row)
        sides = [html.unescape(re.sub(r"\s+", " ", n)).strip() for n in re.findall(r'fixture-info__name--(?:home|away)">(.*?)</div>', row, re.S)]
        gid = re.search(r'data-fixture-id="(\d+)"', row)
        if when and comp and gid and len(sides) == 2:
            t = when[1] if re.fullmatch(r"\d\d:\d\d", when[1]) else ""
            out[gid[1]] = (gid[1], comp[1].replace(".", ""), when[2], t, *sides)
    return sorted(out.values(), key=lambda g: g[2])


def sync(pages=None):
    """Read the calendars and write what changed; a page that can't be read or looks empty leaves the site's games as they are."""
    C = json.loads(CONTENT.read_text(encoding="utf-8"))
    up, before = C["upcoming"], json.dumps(C["upcoming"], ensure_ascii=False)
    for team, url in PAGES.items():
        try:
            page = (pages or {}).get(team) or urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode("utf-8")
            got = games(page)
        except Exception as err:
            print(f"לוח המשחקים של {team} לא נקרא ({err}); המשחקים באתר נשארו כמו שהם")
            continue
        if not got:
            print(f"לוח המשחקים של {team} ריק; המשחקים באתר נשארו כמו שהם")
            continue
        fresh = []
        for _, comp, date, time, home, away in got:
            at_home = home in OURS
            rival = away if at_home else home
            if rival not in CLUBS or comp not in COMPS:
                print(f"לבדיקה: {team} {date} {home} - {away} (תחרות {comp}): אין שם בעברית, המשחק לא נכנס")
                continue
            old = next((x for x in up if x["team"] == team and x["opponent_he"] == CLUBS[rival] and x["comp"].startswith(COMPS[comp].split(",")[0])
                        and x.get("source_url") != url), None) if comp not in LEAGUES else None
            if old:
                if time:
                    old.update(date=date, time=time); old.pop("date_he", None)
                continue
            fresh.append({"date": date, **({"time": time} if time else {}), "team": team, "opponent_he": CLUBS[rival], "home": at_home,
                          "comp": COMPS[comp], **({} if time else {"note_he": "השעה טרם נקבעה"}), "source_he": "האתר של בארסה", "source_url": url})
        up[:] = [x for x in up if not (x["team"] == team and x.get("source_url") == url)] + fresh
        print(f"{team}: {len(got)} משחקים בלוח של המועדון")
    up.sort(key=lambda x: (x["date"], x.get("time") or "99"))
    if json.dumps(up, ensure_ascii=False) != before:
        CONTENT.write_text(json.dumps(C, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("המשחקים הקרובים עודכנו")
    else:
        print("אין שינוי במשחקים הקרובים")


if __name__ == "__main__":
    sync()
