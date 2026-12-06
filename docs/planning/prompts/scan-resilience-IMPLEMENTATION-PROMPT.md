# פרומפט פתיחה — מימוש תוכנית "סריקה עמידה לחסימות" (AumRadar)

> העתק את כל מה שמתחת לקו לצ'אט החדש (על אותו repo, `C:\Aum_AntiGravity`).

---

אתה הולך לממש פיצ'ר ל-AumRadar (סורק אישי לשחרורים חדשים בספוטיפיי, משתמש יחיד = בעל הפרויקט). התוכנית **כבר מתוכננת במלואה ועברה 4 סבבי ביקורת + אימות תשתית**. אל תתכנן מחדש — ממש לפי המסמך.

## צעד 0 — קרא ואז פתח ברנץ'
1. **קרא את `docs/planning/archive/scan-resilience-review.md` במלואו** (חלקים 0–8) — זו התוכנית המחייבת, כולל הקוד הקיים verbatim, החלטות, ו-checklist. קרא גם את קבצי המקור למטה.
2. **פתח ברנץ' חדש** לפני כל שינוי קוד: `git checkout -b feat/scan-resilience` מהברנץ' הנוכחי (`fix/rate-limit-and-polling`) — הוא מכיל את מגביל הקצב (AIMD) שהתוכנית מתבססת ומשנה. אמת שהבסיס נכון: `backend/core/engine.py` כרגע עם `START_RPS=4.0, CEIL_RPS=5.0` ולוגיקת טיפוס.
3. אל תעשה commit/push אלא אם אבקש. עבוד על הברנץ' החדש.

## כללי ברזל (הדרישות של המשתמש)
1. **אף פעם לא לאבד שירים שנסרקו.** (הכאב: סריקה מתה ב-99.5% ואיבדה 694 שירים.)
2. **המשכה אופציונלית** מהנקודה המדויקת — המשתמש בוחר "המשך" או "סריקה חדשה". רשימת אמנים **קפואה** (אפשרות א': אמנים חדשים שנוספו בזמן ההמתנה נכנסים רק לסריקה הבאה).
3. **האטה מספקת** כדי לא להיחסם (2 rps + נשימות + jitter), בלי להגזים.
4. **כל סריקה (ידנית + מתוזמנת) רצה כ-Cloud Run Job** שרץ עד הסוף — שורדת בלי קשר לדפדפן (המתוזמנת ללא דפדפן כלל).
5. **בהמשכה: בלי כפילויות ובלי דילוגים.**

## קנה מידה — אל תעשה over-engineering
משתמש יחיד, פעם בשבוע. **בלי** message queues, DB, distributed locks, `if-generation-match`, adaptive backoff מורכב, multi-tenant. פשוט ועמיד מנצח. (המסמך מפרט בדיוק מה כבר נפסל כ-over-engineering — חלק 8.3.)

## סדר מימוש — בפאזות, ואמת כל אחת לפני הבאה
**פאזה 1 — רשת הביטחון (הכי חשוב, הכי קרוב לכאב):**
- פיצול אחסון: `scan_artists_snapshot.json` (נכתב פעם אחת) + `scan_checkpoint.json` (נכתב אחרי כל קבוצה). **לעולם לא לכתוב את רשימת האמנים (3MB) בכל קבוצה** — ראה חלק 1.3/3.1.
- שמירה לפני יציאה בחסימה (במקום ה-`return` שמוחק הכל — `scanner.py`).
- **תיקון באג #2 (אובדן שקט):** `retries=0` ב-`auth.py` גורם לכל 5xx/ניתוק-רשת להיזרק מיד, וה-except blocks ב-`engine.py:216-221` ו-`249-254` עושים `break`/דילוג שקט. הוסף retry (3 ניסיונות, backoff) ל-5xx/רשת ב-`safe_api_call`; אם מוצה — **עצירה מבוקרת** לאותו מסלול resumable, **לא** דילוג. ⚠️ ה-except blocks האלה מפרסמים כרגע **רק** `CRITICAL_RATE_LIMIT` — חובה שיפרסמו גם את החריגה החדשה, אחרת 5xx עדיין ידלג.

**פאזה 2 — המשכה (Resume):**
- טעינת snapshot קפוא, `resume_scan` שממשיך מ-`next_index`, דדופ לפי `uri` (גם ברמת ה-`extend`, לא רק סט התחלתי).
- `next_index=i` בחסימה (הקבוצה שנקטעה רצה מחדש; הדדופ מונע כפילות).
- endpoints: `/api/checkpoint`, `/api/resume`; `/api/results` יחזיר תוצאות מ-checkpoint כשמושהה (ייצוא חלקי).
- סטטוסים נפרדים: `interrupted_error` (רשת) מול `blocked_resumable` (חסימת קצב) — הודעות שונות, אותו resume.
- `auto_export_name` נשמר ב-checkpoint (פרמטר נפרד מ-`settings`!).
- frontend: באנר עם "המשך"/"סריקה חדשה" (`Dashboard.tsx`), בלי המשכה אוטומטית.

**פאזה 3 — האטה (`engine.py`):**
- `START_RPS=2.0`, `CEIL_RPS=2.0` (בלי טיפוס), נשימות (~25s כל ~500 בקשות), jitter ב-`_pace`, ודגל גלובלי `_CRITICAL_ABORT` ש-`safe_api_call` בודק לפני הרשת.

**פאזה 4 — מודל Job:**
- entrypoint ל-Job (מריץ `scan_process` ב-`asyncio.run` ויוצא).
- לוגיקת lifecycle ב-entrypoint: מתוזמן=סריקה חדשה (לארכב checkpoint נטוש), resume=המשך, checkpoint `in_progress` עם heartbeat ישן >5 דק'=נטוש.
- **טוקן משתמש דינמי** (מרענן על 401) — `get_headless_client` כרגע בונה טוקן סטטי; בריצה >60 דק' הוא פג ומפיל את ה-auto-export. חובה provider שמרענן.
- הגנת מקביליות דו-שכבתית: API מחזיר `409` אם heartbeat טרי; ה-entrypoint מבטל את עצמו אם יש סריקה פעילה.
- `timeout` קשיח ~6s לקריאות GCS ב-`storage_manager.py` (סגירה נקייה בחלון ה-10s של SIGTERM→SIGKILL).
- חיווט `/api/start`+`/api/resume` להפעיל Job (Jobs API), לא `background_tasks.add_task`.
- הגדרת ה-Job: `gcloud run jobs create aumradar-scan --image=... --task-timeout=7200s --max-retries=0 ...` + Cloud Scheduler שבועי (שישי בבוקר, שעון ישראל).

## אימות
אחרי כל פאזה — **הרץ ואמת בפועל**, לא רק typecheck: הזרק חסימה/5xx באמצע סריקה → ודא שה-checkpoint נשמר → המשך → ודא בלי כפילויות/דילוגים. השתמש ב-skill `verify` / הרץ את האפליקציה.

## סמכות ופעולות ענן
כתוב את כל הקוד וההגדרות בחופשיות. אבל **פעולות תשתית ופריסה בפועל** (יצירת ה-Cloud Run Job, Cloud Scheduler, deploy לפרויקט `aummusic` / region `europe-west1`) — **הצג את הפקודות המדויקות ובקש אישור לפני הרצה**. אל תיצור/תשנה משאבי ענן או תפרוס בלי אישור מפורש.

## קבצים
`backend/core/engine.py`, `backend/core/scanner.py`, `backend/routers/scan.py`, `backend/routers/auth.py`, `backend/core/automation.py`, `backend/core/storage_manager.py`, `backend/main.py`, `frontend/src/pages/Dashboard.tsx`, `Dockerfile`. התעלם מ-`backend/core/state_manager.py` (קוד מת). התוכנית המלאה: `docs/planning/archive/scan-resilience-review.md`.

התחל: קרא את המסמך, פתח את הברנץ', ואז הצג לי תוכנית מימוש קצרה לפאזה 1 לפני שאתה כותב קוד.
