# מבנה המערכת — AumRadar

נכתב 06.12.2026 מתוך הקוד (`backend/main.py`, `backend/routers/`, `backend/core/`, `frontend/src/App.tsx`) ומתוך הזיכרון של Claude לגבי הענן. כל מה שמסומן *(זיכרון)* לא נבדק מול הענן היום.

## רכיבים
| רכיב | איפה | תפקיד |
|---|---|---|
| שרת API | `backend/main.py` (FastAPI) על Cloud Run ‏`aumradar`, ‏europe-west1, פרויקט `aummusic` *(זיכרון)* | כל נקודות הקצה תחת `/api`, חוץ מ-auth |
| משימת סריקה | `backend/scan_job.py` על Cloud Run Job ‏`aumradar-scan` *(זיכרון)* | הסריקה השבועית והידנית וחידוש סריקה שנעצרה; `SCAN_MODE` = scheduled / manual / resume / resume_due |
| משימת Bootstrap | `backend/bootstrap_job.py` על Job ‏`aumradar-bootstrap` | בונה את הדירוג הכללי מכל הפלייליסטים ההיסטוריים |
| משימת ספרייה | `backend/library_job.py` | בונה את האינדקס "מה יש לי מכל אמן" (לתצוגה בלבד) |
| מסכים | `frontend/` (React + Vite + Tailwind) על Netlify; `VITE_API_URL` מצביע לשרת | ראה טבלת המסכים |
| אחסון | דלי GCS ‏`aumradar`, תחת `cache/` (`backend/core/storage_manager.py`); מקומית: תיקיית `cache/` | כל המצב נשמר כקובצי JSON |

## מסכים ונקודות קצה
| מסך | נתיב | ראוטר | מנוע |
|---|---|---|---|
| Dashboard (סריקה, היסטוריה, ייצוא לספוטיפיי, אוטומציה) | `/dashboard` | `routers/scan.py` | `core/scanner.py`, `core/engine.py`, `core/automation.py`, `core/job_trigger.py`, `core/state_manager.py` |
| Cleanup (הסרת מעקב, ביטול, הגנה) | `/cleanup` | `routers/cleanup.py` | — |
| Recon (רשימת הפלייליסטים ומה נכלל) | `/recon` | `routers/recon.py` | — |
| Bootstrap | `/bootstrap` | `routers/bootstrap.py` | `core/bootstrap.py`, `core/bootstrap_trigger.py` |
| Health (ציון, כוונון משקלים, שכבה ידנית) | `/health` | `routers/health.py` | `core/health.py`, `core/manual_store.py` |
| Release (כיסוי שבועי, מציפים) | `/release` | `routers/release.py` | `core/release.py` |
| ספרייה (פאנל בתוך Cleanup) | — | `routers/library.py` | `core/library.py`, `core/library_trigger.py` |
| התחברות | `/login` | `routers/auth.py` | spotipy |

## קבצי מצב עיקריים (תחת `cache/`)
`scan_state.json`, `scan_history/`, `scan_job_request.json`, `automation_config.json`, `automation_tokens.json` (לא בגיט), `user_settings.json`, `cleanup_candidates.json`, `cleanup/`, `recon_playlists.json`, `recon_inclusions.json`, `artist_manual.json`, `release/coverage.json`, `health_weights.json`.

## זרימת השבוע
1. Cloud Scheduler ‏`weekly-radar-scan`, שישי 08:00 שעון ישראל, קורא ל-`/api/automation/run`, שמפעיל את Job הסריקה אם האוטומציה דלוקה *(זיכרון)*. ‏`aumradar-auto-resume` כל 30 דקות מחדש סריקה שנחסמה. ‏`aumradar-weekly` מושהה מאז 06.08.2026.
2. הסריקה עוברת על כל האמנים במעקב, בחלון שבת עד שישי, ושומרת נקודת שמירה בכל מנה.
3. בעל המוצר בונה מתוצאות הסריקה את Week#N וסוגר אותו כעבור שבוע (שם עם ❤ = עוד פתוח).
4. `/release` מזווג כל שבוע סגור לסריקה שלו לפי התוכן ומודד מי שחרר ומי נכנס.
5. `/health` מחשב ציונים; אמן אדום עם לפחות `min_releases` (ברירת מחדל 4) שחרורים נמדדים מוצע ב-`/cleanup`.

## העלאה לשרת *(זיכרון)*
- השרת: טריגר Cloud Build ‏`rmgpgab-aumradar-europe-west1-Chagai33-AumRadar--manll` (אזור `global`) בונה ומעלה את השרת אוטומטית בכל דחיפה ל-`main` (מאז 06.12.2026, נמדד; קודם `^fix/rate-limit-and-polling$`). כל דחיפה ל-`main` היא העלאה לשרת. מענף אחר מפעילים ידנית:
  `gcloud builds triggers run rmgpgab-aumradar-europe-west1-Chagai33-AumRadar--manll --branch=<branch> --project=aummusic --region=global`
- ה-Job לא מתעדכן לבד. אחרי כל העלאה שנוגעת בסריקה:
  `IMG=$(gcloud run services describe aumradar --region=europe-west1 --format='value(spec.template.spec.containers[0].image)')`
  `gcloud run jobs update aumradar-scan --image="$IMG" --region=europe-west1 --project=aummusic`
- המסכים: Netlify, האתר `aumradar` בכתובת https://aumradar.netlify.app. ענף הייצור ב-06.12.2026: `feat/artist-health-planning` (נמדד בצילום המסך של בעל המוצר; גם `FRONTEND_URL` של השרת). הכתובת `coool-site-123.netlify.app` ב-`DEPLOY.md` מתה.

## ענפים
- נמדד 06.12.2026: הייצור (השרת, Job הסריקה, Netlify) רץ מ-`feat/artist-health-planning`; טריגר הבנייה האוטומטית מוגדר ל-`^fix/rate-limit-and-polling$`; ענף ברירת המחדל ב-GitHub הוא `main`; הריפו ציבורי.
- סבב 2 (06.12.2026, נמדד): `main` ב-GitHub = `21a0ee7`, זהה ל-`feat/artist-health-planning`; הגרסה הקודמת ב-`main-before-2026-12-06` (`651abd8`); הטריגר על `^main$`. Netlify הועבר ל-`main` על ידי בעל המוצר באותו יום.
- חזרה אחורה: `git push --force-with-lease origin main-before-2026-12-06:main`; הטריגר חזרה ל-`^fix/rate-limit-and-polling$` (`gcloud builds triggers import` עם הענף הישן); Netlify חזרה ל-`feat/artist-health-planning`.
