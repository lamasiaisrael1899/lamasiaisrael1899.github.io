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

הבנייה יוצרת גם את `assets/search.json` (החיפוש באתר) ואת `players/index.html` (טבלת כל השחקנים). תאריך העדכון בתחתית האתר הוא התאריך של התוכן החדש ביותר (פוסט, עדכון, תוצאה, כתבה או צילום נתונים), לא יום הבנייה.

## מאגר השחקנים: `data/players.json`

כל שחקן מופיע פעם אחת, בשורה אחת, עם מזהה קבוע (`id`). שם, קבוצה נוכחית, עמדה, מספר ותאריך לידה נמצאים רק כאן, וכל העמודים (סגלים, חדר ההלבשה, טבלת השחקנים, עמודי השחקנים, בניית ההרכב, ימי ההולדת) נבנים מזה.

| שדה | מה יש בו |
|---|---|
| `id` | מזהה קבוע. לא משנים אותו אחרי שנקבע. |
| `name_he`, `name_lat` | השם בעברית (הכתיב היחיד באתר) ובשפת המקור. |
| `team` | הקבוצה הנוכחית. שחקן שעולה קבוצה: משנים כאן בלבד. |
| `pos`, `position_he` | הקבוצה בחדר ההלבשה (שוער, הגנה, קשר, התקפה) והעמדה המפורטת. |
| `number`, `captain` | מספר חולצה (רק בבוגרים ובאתלטיק) וסימון קפטן. |
| `born`, `born_sources` | תאריך לידה ומקורו. |
| `page` | לשחקן עם עמוד מלא: ה־slug שלו ב־`content.json` (`players`), שם נמצאים הביוגרפיה והעובדות. |

הסדר בקובץ הוא הסדר שבו השחקנים מופיעים בסגל. לשני שחקנים עם אותו שם יש שני מזהים שונים.

## עדכון משחקים ותוצאות מצילום מסך

כשמגיע צילום מסך מ־lapreferente (או אתר דומה), נכנסים ל־`upcoming` ו־`results` רק משחקי כדורגל של קבוצות הגברים שבאתר:

- בלי כדורסל, בלי נשים ובלי פוטסל. משחקי פוטסל מופיעים שם בשם "Barça", או בליגות "Divisió D'Honor", "Nacional", "Prime Futsal", או מול קבוצה עם "F.S." בשם.
- התאמת קטגוריות: Senior "A" = הקבוצה הבוגרת, Senior "B" בסגונדה פדרסיון = בארסה אתלטיק, Juvenil "A" = נוער א', Juvenil "B" = נוער ב', Cadete "A" = קאדטים א', Cadete S15 = קאדטים ב', Infantil "A" = אינפאנטיל א', Infantil S13 = אינפאנטיל ב', Alevín "A" = עד 11 א', Benjamín Sub10 = עד 10 א', Benjamín S9 = עד 9 א'.
- לכל משחק: `date`, `time`, `team`, `opponent_he`, `home` (true/false), `comp`, `source_he` ו־`source_url`. משחק שהתאריך שלו עבר נעלם מדף הבית בבנייה הבאה.
- משחק שלא ברור אם הוא כדורגל, לא נכנס.
- את השעה (`time`) מעתיקים כמו שהיא באתר הספרדי, בשעון ספרד. האתר ממיר אותה לשעון ישראל בעצמו.
- כובשים ומבשלים, כשהם ידועים מהמקור: `scorers_he` ו־`assists_he` (טקסט חופשי, למשל "טונקרה 2, ביסוו"). הם מופיעים בעמוד המשחקים ובעמוד הקבוצה.
- `comp` כותבים כ"תחרות, שלב או מחזור" (למשל "ליגת הכבוד, בית 3, מחזור 14"): החלק שלפני הפסיק הראשון הוא התחרות שלפיה מסננים בעמוד המשחקים.

## איפה האתר חי

האתר עולה דרך GitHub Pages, שמפרסם את התיקייה הזו כמו שהיא. מאחר שהמאגר ציבורי, כל הקבצים כאן גלויים, כולל ההערות לבדיקה שבתוך `content.json` (השדות `verify`). אין בהם שום דבר פרטי.

## Transfermarkt details (data/transfermarkt.json)

Height, strong foot, nationality, contract end, market value and the detailed position in a locker-room player card
come from screenshots of a team's squad page on Transfermarkt that the admin sends. They are copied by hand into
`data/transfermarkt.json` under the team's slug, one entry per row of the screenshot, with `name_he` matched to the
name in the site's squad (null for a player the site's squad of that team does not have). Copy only what the
screenshot shows: an empty field stays empty. Update `as_of` to the date of the screenshot; the card names the source and date.
Nationalities are two-letter codes (`TM_NAT` in build.py gives the Hebrew; add a code there when a new one appears).

## בוגרים בעולם: `data/graduates.json`

הבוגרים שמשחקים מחוץ לקבוצה הראשונה (המפה, הכרטיסים והרשימה בעמוד הבוגרים) נטענים מקובץ ה־Excel של הדף:

```
python tools/import_graduates.py La_Masia_Graduates_Final.xlsx
```

הסקריפט קורא את הגיליונות `Stage10_Master` ו־`Career_History` כמו שהם, ושומר גם את `Pending_Verification` (שדות שהקובץ עצמו מסמן כפתוחים). מדינה חדשה צריכה גם שורה ב־`GEO` שב־`build.py` (השם שלה במפה), ונקודה ב־`PIN` של סקריפט המפה. המפה (`assets/world.json`) נבנתה מ־Natural Earth (נחלת הכלל) דרך החבילה world-atlas.

## תמונות, מפת אתר וקידום

- תמונה חדשה (JPEG) ב־`assets/players`, `assets/news`, `assets/articles` או `assets/landing`: מריצים `python tools/make_webp.py` לפני הבנייה. הוא יוצר עותק WebP (קל בכ־30%) ולתמונות שחקנים גם עותק קטן (`-s.webp`) לרשימות ולכרטיסים. האתר מציג את ה־WebP, ותצוגות הקישור ברשתות (og:image) ממשיכות להשתמש ב־JPEG.
- הבנייה כותבת גם `sitemap.xml` ו־`robots.txt`, ונתונים מובנים (JSON-LD) לכל עמוד: אתר, כתבות, סיקורים, שחקנים (בלי תאריך לידה), קבוצות ושבילי ניווט.
