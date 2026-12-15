# לה מאסיה · האתר

אתר אוהדים בעברית על האקדמיה של ברצלונה. הוא חלק מבארסה מאניה, והוא אתר לא רשמי.

- טלגרם: [@la_masiafcb](https://t.me/la_masiafcb)
- אינסטגרם: [lamasia_barcamanil](https://www.instagram.com/lamasia_barcamanil/)

## איך זה בנוי, במילים פשוטות

כל התוכן של האתר יושב בקובץ אחד: `data/content.json`. שם נמצאים השחקנים, הקבוצות, הכתבות והתוצאות.

הסקריפט `build.py` קורא את הקובץ הזה ובונה ממנו את כל עמודי האתר. אף עמוד לא נכתב ביד.

| קובץ או תיקייה | מה יש בו |
| `data/content.json` | כל התוכן. **כאן מעדכנים.** |
| `build.py` | בונה את העמודים מהתוכן. |
| `index.html` | עמוד הבית. נבנה אוטומטית. |
| `players/`, `teams/`, `articles/` | עמודי השחקנים, הקבוצות והכתבות. נבנים אוטומטית. |
| `assets/site.css` | העיצוב: צבעים, ערכות החולצות, מצב בהיר וכהה, הנפשות. |
| `assets/site.js` | הדברים שזזים: פתיחת הצעיפים, חלון ההגדרות, בחירת חולצה. |
| `assets/intro.js` | הפתיחה עם הלוגו בכניסה לאתר. |
| `assets/logo/`, `assets/fonts/`, `assets/lace-art.webp` | לוגואים, גופנים, וציור התחרה (`lace-art.webp`, ציור מקורי של העמוד). |

## איך מעדכנים את האתר

1. משנים את התוכן ב־`data/content.json`.
2. בונים את העמודים מחדש עם הפקודה:

   ```
   python build.py
   ```

   בסוף מופיעה השורה `built 25 pages`. המספר גדל ככל שמוסיפים עמודים.
3. שולחים ל־GitHub. תוך דקה או שתיים האתר החי מתעדכן לבד.

## נתונים נוספים ב־`content.json`

| שדה | מה יש בו |
|---|---|
| `results` | תוצאות אחרונות של קבוצות האקדמיה (שערי בארסה קודם), עם מספר הפוסט שממנו נלקחו. דף הבית מציג את התוצאה האחרונה של כל קבוצה. |
| `upcoming` | משחקים קרובים, עם מקור. משחק שהתאריך שלו עבר נעלם מדף הבית לבד. |
| `transfer_windows` | הגעות ועזיבות לפי חלון העברות. חלון חדש מוסיפים כאיבר נוסף ברשימה, והוא מופיע לבד בבחירת החלון בדף. שחקן בלי יעד ידוע: `club_he` ריק, והדף כותב "טרם ידוע". |
| `data/seasons.json` | הסגלים של עונות קודמות, כפי שפורסמו בערוץ בתחילת כל עונה, עם מספר הפוסט. מהם נבנים "עונות קודמות" בעמוד הקבוצות ו"המסלול באקדמיה" בעמודי השחקנים. עונה חדשה מוסיפים כמפתח חדש תחת `seasons`. |
| `squads` | הסגלים של הקבוצות הצעירות (מקאדטים ומטה). |

הבנייה יוצרת גם את `assets/search.json` (החיפוש באתר) ואת `players/index.html` (טבלת כל השחקנים). תאריך העדכון בתחתית האתר הוא יום הבנייה.

## עדכון משחקים ותוצאות מצילום מסך

כשמגיע צילום מסך מ־lapreferente (או אתר דומה), נכנסים ל־`upcoming` ו־`results` רק משחקי כדורגל של קבוצות הגברים שבאתר:

- בלי כדורסל, בלי נשים ובלי פוטסל. משחקי פוטסל מופיעים שם בשם "Barça", או בליגות "Divisió D'Honor", "Nacional", "Prime Futsal", או מול קבוצה עם "F.S." בשם.
- התאמת קטגוריות: Senior "A" = הקבוצה הבוגרת, Senior "B" בסגונדה פדרסיון = בארסה אתלטיק, Juvenil "A" = נוער א', Juvenil "B" = נוער ב', Cadete "A" = קאדטים א', Cadete S15 = קאדטים ב', Infantil "A" = אינפאנטיל א', Infantil S13 = אינפאנטיל ב', Alevín "A" = עד 11 א', Benjamín Sub10 = עד 10 א', Benjamín S9 = עד 9 א'.
- לכל משחק: `date`, `time`, `team`, `opponent_he`, `home` (true/false), `comp`, `source_he` ו־`source_url`. משחק שהתאריך שלו עבר נעלם מדף הבית בבנייה הבאה.
- משחק שלא ברור אם הוא כדורגל, לא נכנס.

## איפה האתר חי

האתר עולה דרך GitHub Pages, שמפרסם את התיקייה הזו כמו שהיא. מאחר שהמאגר ציבורי, כל הקבצים כאן גלויים, כולל ההערות לבדיקה שבתוך `content.json` (השדות `verify`). אין בהם שום דבר פרטי.

## Transfermarkt details (data/transfermarkt.json)

Height, strong foot, nationality, contract end, market value and the detailed position in a locker-room player card
come from screenshots of a team's squad page on Transfermarkt that the admin sends. They are copied by hand into
`data/transfermarkt.json` under the team's slug, one entry per row of the screenshot, with `name_he` matched to the
name in the site's squad (null for a player the site's squad of that team does not have). Copy only what the
screenshot shows: an empty field stays empty. Update `as_of` to the date of the screenshot; the card names the source and date.
Nationalities are two-letter codes (`TM_NAT` in build.py gives the Hebrew; add a code there when a new one appears).
