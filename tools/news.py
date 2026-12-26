"""The daily news update: read the channel's new posts, record a decision on each, publish.

Run from site/:
  python tools/news.py fetch                      new posts since the last run -> tools/inbox.json, printed
  python tools/news.py add ID "כותרת" "תגית"      put a post in אקטואליה (its text is copied word for word)
  python tools/news.py skip ID "סיבה"             leave a post out
  python tools/news.py doubt ID "סיבה"            leave it out for now and keep it for the weekly review
  python tools/news.py done                       every post decided -> build, commit, push

The text on the site is never typed by hand: `add` copies it from the channel's public page.
"""
import datetime
import html
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
TOOLS = SITE / "tools"
STATE, INBOX, LOG, DOUBTS = (TOOLS / n for n in ("state.json", "inbox.json", "log.json", "doubts.json"))
POSTS, PICKS = SITE / "data/posts.json", SITE / "data/picks.json"
URL = "https://t.me/s/la_masiafcb"
TAGS = ["קבוצה בוגרת", "אתלטיק", "נוער א'", "נוער ב'", "קדטים", "אינפאנטיל", "נבחרות"]
TITLE_MAX = 28


def load(p, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def clean(text):
    """The same rule as analysis/make_posts.py: drop links, hashtags, handles, "המשך" markers, a closing short question."""
    lines = []
    for ln in text.replace("\r", "").split("\n"):
        s = ln.strip()
        if re.fullmatch(r"(https?://\S+\s*)+", s) or s.startswith("#") or "t.me/" in s or "@la_masia" in s or re.fullmatch(r"המשך\W*", s):
            continue
        lines.append(ln.rstrip())
    paras = [p.strip() for p in re.split(r"\n\s*\n", "\n".join(lines)) if p.strip()]
    if len(paras) > 1 and paras[-1].endswith("?") and len(paras[-1]) < 70:
        paras.pop()
    return paras


def page(before=None):
    """One page of the channel's public view: {id: post}."""
    req = urllib.request.Request(URL + (f"?before={before}" if before else ""), headers={"User-Agent": "Mozilla/5.0"})
    s = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")
    out = {}
    for b in re.split(r'data-post="la_masiafcb/', s)[1:]:
        i = int(b.split('"')[0])
        m = re.search(r'class="tgme_widget_message_text js-message_text"[^>]*>(.*?)</div>', b, re.S)
        t = re.sub(r"<br\s*/?>", "\n", m.group(1)) if m else ""
        t = html.unescape(re.sub(r"<[^>]+>", "", t))
        when = re.search(r'<time datetime="([^"]+)"', b)
        date = datetime.datetime.fromisoformat(when.group(1)).astimezone().date().isoformat() if when else ""
        media = [k for k, c in (("תמונה", "message_photo_wrap"), ("וידאו", "message_video"), ("קובץ", "message_document")) if c in b]
        photos = re.findall(r"tgme_widget_message_photo_wrap[^>]*background-image:url\('([^']+)'\)", b)
        out[i] = {"id": i, "date": date, "text": t.strip(), "media": media, "photos": photos, "reply": "js-message_reply_text" in b,
                  "pin": bool(re.search(r"\bpinned «", t))}
    return out


def fetch():
    # the club's calendars of Barça Atlètic and Juvenil A come in with every refresh
    subprocess.run([sys.executable, "-I", "-X", "utf8", str(Path(__file__).resolve().parent / "fixtures.py")])
    last = load(STATE, {})["last"]
    posts, before = {}, None
    for _ in range(30):
        got = page(before)
        if not got:
            break
        posts.update(got)
        if min(got) <= last + 1:
            break
        before = min(got)
    new = [posts[i] for i in sorted(posts) if i > last]
    save(INBOX, new)
    if not new:
        print("אין פוסטים חדשים מאז", last)
        return
    print(f"{len(new)} פוסטים חדשים (אחרי {last}). חייבים החלטה על כל אחד.\n")
    for p in new:
        print(f"===== #{p['id']}  {p['date']}  מדיה: {', '.join(p['media']) or 'אין'}{'  (תגובה לפוסט קודם)' if p['reply'] else ''}{'  (הודעת נעיצה של טלגרם, לא פוסט)' if p.get('pin') else ''}")
        print(p["text"] or "(אין טקסט)")
        print()
    print("כותרות שכבר באקטואליה (לסגנון ולמניעת כפילות):")
    for n in load(PICKS, {})["news"]:
        print(f"  #{n['id']}  [{n['tag']}]  {n['title']}")


def inbox_post(i):
    for p in load(INBOX, []):
        if p["id"] == i:
            return p
    sys.exit(f"שגיאה: #{i} לא ברשימת הפוסטים החדשים. הרץ fetch קודם, ובחר רק מספר מהרשימה.")


def record(i, kind, note):
    log = load(LOG, [])
    if any(x["id"] == i for x in log):
        sys.exit(f"שגיאה: כבר נרשמה החלטה על #{i}.")
    log.append({"id": i, "kind": kind, "note": note, "on": datetime.date.today().isoformat()})
    save(LOG, log)


def save_photos(p):
    """The post's photos -> assets/news/<id>-<n>.jpg, shown on its page. A post with no photo gets none."""
    folder = SITE / "assets/news"
    folder.mkdir(exist_ok=True)
    for n, url in enumerate(p.get("photos", []), 1):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        (folder / f"{p['id']}-{n}.jpg").write_bytes(urllib.request.urlopen(req, timeout=30).read())


def add(i, title, tag):
    p = inbox_post(i)
    title = title.strip()
    if tag not in TAGS:
        sys.exit(f"שגיאה: התגית חייבת להיות אחת מאלה: {' | '.join(TAGS)}")
    if not title or len(title) > TITLE_MAX:
        sys.exit(f"שגיאה: כותרת באורך 1 עד {TITLE_MAX} תווים (עכשיו {len(title)}).")
    if re.search(r"[A-Za-z!]|\.$", title):
        sys.exit("שגיאה: כותרת בעברית בלבד, בלי סימן קריאה ובלי נקודה בסוף.")
    if p.get("pin"):
        sys.exit("שגיאה: זו הודעת נעיצה של טלגרם, לא פוסט. סמן skip.")
    paras = clean(p["text"])
    if not paras or len(" ".join(paras)) < 60:
        sys.exit("שגיאה: אין בפוסט מספיק טקסט לאקטואליה. סמן אותו skip או doubt.")
    picks = load(PICKS, {})
    if any(n["id"] == i for n in picks["news"]):
        sys.exit(f"שגיאה: #{i} כבר באקטואליה.")
    record(i, "add", f"[{tag}] {title}")
    posts = load(POSTS, {})
    posts[str(i)] = {"date": p["date"], "paras": paras}
    save(POSTS, posts)
    save_photos(p)
    picks["news"] = sorted([{"id": i, "title": title, "tag": tag}, *picks["news"]], key=lambda n: -n["id"])  # every item stays: the home page shows as many as fit
    PICKS.write_text(json.dumps(picks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"נוסף: #{i} [{tag}] {title}")


def note(i, kind, why):
    inbox_post(i)
    if not why.strip():
        sys.exit("שגיאה: חובה לכתוב סיבה.")
    record(i, kind, why.strip())
    if kind == "doubt":
        d = load(DOUBTS, [])
        d.append({"id": i, "why": why.strip(), "on": datetime.date.today().isoformat()})
        save(DOUBTS, d)
    print(f"{'נשמר לבדיקה השבועית' if kind == 'doubt' else 'לא נכנס'}: #{i}")


def done():
    new = load(INBOX, [])
    decided = {x["id"] for x in load(LOG, [])}
    missing = [p["id"] for p in new if p["id"] not in decided]
    if missing:
        sys.exit("שגיאה: אין החלטה על: " + ", ".join(f"#{i}" for i in missing))
    if new:
        save(STATE, {"last": max(p["id"] for p in new)})
    save(INBOX, [])
    run = lambda *c: subprocess.run(c, cwd=SITE, check=True)
    run(sys.executable, "build.py")
    run("git", "add", "-A")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=SITE).returncode == 0:
        print("אין שינוי לפרסם.")
        return
    added = [x for x in load(LOG, []) if x["kind"] == "add" and x["id"] in {p["id"] for p in new}]
    msg = "Daily news update" + (": " + ", ".join(f"#{x['id']}" for x in added) if added else " (no new items)")
    run("git", "commit", "-q", "-m", msg + "\n\nCo-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>")
    run("git", "-c", "core.longpaths=true", "pull", "-q", "--rebase", "origin", "main")
    run("git", "push", "-q", "origin", "HEAD:main")
    print("פורסם.", msg)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    cmds = {"fetch": (fetch, 0), "add": (lambda i, t, g: add(int(i), t, g), 3),
            "skip": (lambda i, w: note(int(i), "skip", w), 2), "doubt": (lambda i, w: note(int(i), "doubt", w), 2),
            "done": (done, 0)}
    if not a or a[0] not in cmds or len(a) - 1 != cmds[a[0]][1]:
        sys.exit(__doc__)
    cmds[a[0]][0](*a[1:])
