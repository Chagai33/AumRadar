# לפני שמדווחים "סיימתי" — AumRadar

## אם שינית X, עדכן Y
| שינית | עדכן / עשה |
|---|---|
| לוגיקה של סריקה, עצירה או אמנים (`backend/core/scanner.py`, `engine.py`, `scan_job.py`) | אחרי ההעלאה לשרת: עדכן את תמונת ה-Job ‏`aumradar-scan` (הפקודה ב-`docs/ARCHITECTURE.md`) |
| קצב הבקשות לספוטיפיי | נדרשת הכרעה לפני השינוי; עדכן את `.claude/rules/backend.md` |
| נקודת קצה, מסך, Job או קובץ מצב חדש | `docs/ARCHITECTURE.md` (קובץ יסוד: באישור) |
| שם חדש לדבר במוצר | `docs/GLOSSARY.md` (קובץ יסוד: באישור) |
| החלטה של בעל המוצר | `docs/planning/DECISIONS.md`, ואם היא קבועה גם שורה ב-`CLAUDE.md` |
| בקשה שלא נעשתה בתור הזה | `docs/planning/OPEN_ITEMS.md` |
| הגדרות ענן (Scheduler, Job, טריגר) | `docs/ARCHITECTURE.md` + זיכרון `aumradar-deployment` |

## בדיקות בכל סבב, לפני הדיווח
1. צד השרת: `backend/tests` עוברים (סקריפט מסכם, בלי פלט גולמי בשיחה).
2. מסכים: `npx tsc --noEmit` ו-`npm run build` ב-`frontend/` עוברים.
3. אחרי העלאה לשרת: הבנייה ב-SUCCESS, נקודת הקצה שהשתנתה עונה בכתובת של Cloud Run (נתיב מוגן מחזיר 401), גרסת השרת התחלפה, Netlify סיים. רק אז "עלה, אפשר לבדוק".
4. לא מעלים לשרת אם `gs://aumradar/cache/scan_state.json` מראה סריקה רצה.
5. `docs/planning/OPEN_ITEMS.md` נבדק; מה שנסגר מסומן.
6. רשומת הסבב ב-`docs/planning/` מעודכנת: מה התבקש, מה נמצא, מה שונה, מה פתוח.
