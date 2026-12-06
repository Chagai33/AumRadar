# מסמך אימות מלא — AumRadar: אירוע החסימה, הקוד הקיים, והתוכנית

> נכתב: 2026-07-18 · עודכן דרך 4 סבבי ביקורת + אימות תשתית (ראה חלקים 5–8).
> מטרה: מסמך רקע לביקורת חיצונית על תוכנית "סריקה עמידה לחסימות".
> כל עובדה מסומנת ✅ (אומת דרך gcloud/GCS/קריאת קוד) או ⚠️ (הסקה / לא אומת).

---

## חלק 0 — סביבה (✅ מאומת דרך gcloud)
- **פרויקט:** `aummusic` · **שירות Cloud Run:** `aumradar` · **אזור:** `europe-west1`
- **URL:** `https://aumradar-838002431698.europe-west1.run.app`
- **Bucket (GCS):** `aumradar` · קבצי מצב תחת `gs://aumradar/cache/`
- **קבצים בענן:** `artists_cache.json`, `scan_state.json`, `scan_results.json`, `automation_config.json`, `automation_tokens.json`, `scan_history/`
- **הגדרות ריצה:** `timeoutSeconds=300` (5 דק' לבקשה), `cpu-throttling=false` (CPU תמיד מוקצה), CPU=1, RAM=512Mi, concurrency=80, maxScale=20, minScale=0.

---

## חלק 1 — עובדות מהלוגים

### 1.1 הסריקה שנחסמה — 17/07/2026 (✅ מאומת, זמנים ב-UTC)
| שעה (UTC) | אירוע |
|---|---|
| 06:56:54–06:58:21 | טעינת רשימת עוקבים: "Fetched 50/100/…/4528 artists so far..." |
| 06:58:22 | `DEBUG: Starting scan loop for 4523 artists` |
| 06:58:51 | `📈 stepping up 4.00→4.25 rps` |
| 06:59:43 | `4.25→4.50` |
| 07:00:32 | `4.50→4.75` |
| 07:01:18 | `4.75→5.00` (מכאן ננעל על **5 בקשות/שנייה**) |
| 07:01–07:17 | **אפס** אירועי "pausing all requests" (אפס 429 קצרים) לאורך ~16 דק' |
| 07:17:31–32 | פרץ של **6** שגיאות `429 Too many requests` על `GET /v1/artists/{id}/albums` בתוך ~1 שנייה |
| 07:17:32.954 | `Batch Error: CRITICAL_RATE_LIMIT:85251` + `⛔ CRITICAL ERROR: CRITICAL_RATE_LIMIT:85251` |
| 07:17:33.061 | `Scan aborted due to Spotify rate limit.` + `DEBUG: scan_process cleanup (finally block).` |

**פירוש 85251:** לפחות אחת מ-6 הבקשות החזירה `Retry-After: 85250` שניות (≈23ש' 40דק'). הקוד מחשב `85250+1=85251` ומסווג כל 429 עם Retry-After > 60 שנ' כ"חסימה קשה".

**מצב בזמן העצירה** (מתוך `scan_state.json`, ✅ נקרא מ-GCS):
```json
{ "progress": 4500, "total": 4523, "current_artist": "Processing batch 4500-4520",
  "results_count": 694, "is_running": false, "status": "idle", "retry_after": 15 }
```
- נעצר ב-**4500 מתוך 4523** (~99.5%), עם **694 שירים** בזיכרון.
- ⚠️ `status=idle` (ולא `error`) כי `_load_state()` מאפס שדות-שגיאה בכל אתחול. `retry_after:15` נראה שארית ישנה — לא יוחס לאירוע.

**הוכחת אובדן הנתונים** (✅ שתי עדויות בלתי-תלויות):
1. `scan_results.json` מכיל כרגע **11 טראקים**, נוצר **2026-07-12T15:56:11Z** — עדיין מ-12/07, לא 694 מ-17/07.
2. הסריקה של 17/07 **לא נמצאת** בהיסטוריה (החדשה ביותר שם 12/07).
→ ה-694 נזרקו. תואם את הקוד: בחסימה קריטית יש `return` **לפני** השמירה.

### 1.2 סריקות קודמות (✅ מאומת מהיסטוריה — 6 רשומות)
| נוצר | טווח | טראקים | הושלם |
|---|---|---|---|
| 2026-07-12 15:56 | 07-12→07-18 | 11 | ✅ |
| **2026-07-03 04:16** | **06-28→08-03** | **566** | ✅ (הסריקה המלאה ה"נקייה") |
| 2026-06-18 11:43 | 06-13→06-13 | 12 | ✅ |
| 2026-06-12 05:11 | 06-07→06-13 | 642 | ✅ |
| 2026-06-10 17:58 | 06-10 (חלקי) | 0 | ✅ |
| 2026-06-09 15:44 | 06-09 (חלקי) | 0 | ✅ |

**על 03/07 (הבסיס ל"4 rps נקי"):**
- ⚠️ הקוד באותו יום היה ישן ושונה (Python 3.10, פלט gunicorn, בלי הודעות "stepping up"/"pausing"). לא ניתן לקרוא את הקצב ישירות מהלוגים.
- ⚠️ הסקה מהמשך: פעילות אחרונה ~04:05, סיום 04:16 → ~25 דק' → **~3 בקשות/שנייה בפועל**. ההערה בקוד טוענת 4. אפס 429 נמצאו (אך המחרוזות שונות → לא אישור מלא).

### 1.3 גדלים (✅ מאומת מ-GCS — רלוונטי לתכנון ה-checkpoint)
- **רשימת האמנים המלאה** (`artists_cache.json`): **3.03 MB** = 4,528 אמנים, ~701 בייט לאמן. מפתחות לכל אובייקט: `external_urls, followers, genres, href, id, images, name, popularity, type, uri`.
- **תוצאות**: `scan_results.json` = 11 טראקים = 31,780 בייט → **~2.9 KB לטראק** → 694 טראקים ≈ **~2 MB**.
- מסקנה מספרית: שמירת רשימת האמנים המלאה בכל קבוצה (226 קבוצות) = ~3MB × 226 ≈ **~680 MB** של העלאות מיותרות של מידע שלא משתנה. לכן חובה לפצל סטטי (רשימה) מדינמי (תוצאות) — ראה חלק 3.

---

## חלק 2 — הקוד הקיים (verbatim, לפי סדר הריצה)

**סדר ריצה של סריקה ידנית:** frontend `handleStartScan` → `POST /api/start` → הראוטר מוסיף משימת רקע → `scanner.scan_process` → לולאת קבוצות → `process_artist` → engine → `safe_api_call` (מגביל קצב) → GCS. ה-frontend דוגם `GET /api/status` כל 2 שנ'.

### 2.1 ראוטר — `backend/routers/scan.py` (prefix `/api`)
הסריקה רצה כ-**FastAPI BackgroundTask** — הבקשה חוזרת מיד, העיבוד ממשיך ברקע:
```python
@router.post("/start")
async def start_scan(settings: ScanSettings, background_tasks: BackgroundTasks, sp=Depends(get_spotify_client)):
    engine_settings = settings.dict()
    if scanner.get_status()["is_running"]:
        return {"status": "error", "message": "Scan already running"}
    app_sp = get_app_client()
    background_tasks.add_task(scanner.scan_process, sp, engine_settings, app_sp)  # ← רקע, בלי auto_export_name
    return {"status": "started", "settings": engine_settings}

@router.get("/status")
def get_scan_status(): return scanner.get_status()
@router.get("/results")
def get_scan_results(): return scanner.get_results()
@router.post("/stop")
def stop_scan(): scanner.stop_scan(); return {"status": "stopping"}
@router.post("/dismiss-error")
def dismiss_error(): scanner.dismiss_error(); return {"status": "ok"}
```
נתיב האוטומציה (`/api/automation/run`) הוא היחיד שמעביר `auto_export_name` (`"Weekly Radar {start} – {end}"`) — כפרמטר **נפרד**, לא בתוך `settings`. (חשוב ל-resume — ראה חלק 5.)

### 2.2 שני טוקנים — `backend/routers/auth.py`
`get_app_client()` (טוקן-אפליקציה, לסריקה) ו-`get_spotify_client()` (טוקן-משתמש). בשניהם **429 הוצא במכוון מ-retry** כדי לשמר את `Retry-After`:
```python
return spotipy.Spotify(
    client_credentials_manager=client_credentials_manager,
    requests_timeout=20, retries=0, status_retries=0,
    status_forcelist=(500, 502, 503, 504))  # 429 לא כאן → נזרק עם Retry-After
```

### 2.3 מגביל הקצב הגלובלי — `backend/core/engine.py` (הליבה, verbatim)
```python
START_RPS = 4.0          # proven clean on the 2026-07-03 full scan
MIN_RPS = 1.0
CEIL_RPS = 5.0
INCREASE_STEP = 0.25
INCREASE_AFTER = 200     # consecutive successes before stepping the rate up

_pace_lock = threading.Lock()
_state_lock = threading.Lock()
_current_rps = START_RPS
_last_call_ts = 0.0
_blocked_until = 0.0
_success_streak = 0

def _pace():
    global _last_call_ts
    with _pace_lock:
        while True:
            with _state_lock:
                now = time.monotonic()
                wait = max(_blocked_until - now, _last_call_ts + (1.0 / _current_rps) - now)
                if wait <= 0:
                    _last_call_ts = now; return
            time.sleep(min(wait, 1.0))

def safe_api_call(func, *args, **kwargs):
    global _current_rps, _blocked_until, _success_streak
    while True:
        _pace()
        try:
            result = func(*args, **kwargs)
        except SpotifyException as e:
            if e.http_status != 429: raise
            hdr = e.headers.get('Retry-After') if e.headers else None
            retry_after = (int(hdr) + 1) if hdr else 6
            if retry_after > 60:
                raise Exception(f"CRITICAL_RATE_LIMIT:{retry_after}")   # ← חסימה קשה
            target = time.monotonic() + retry_after
            with _state_lock:
                _success_streak = 0
                new_episode = time.monotonic() >= _blocked_until
                _blocked_until = max(_blocked_until, target)
                if new_episode:
                    _current_rps = max(MIN_RPS, _current_rps / 2)       # 429 קצר → חצי קצב
            continue
        else:
            with _state_lock:
                _success_streak += 1
                if _success_streak >= INCREASE_AFTER and _current_rps < CEIL_RPS:
                    _success_streak = 0
                    _current_rps = min(CEIL_RPS, _current_rps + INCREASE_STEP)  # ← הטיפוס ל-5
            return result
```
**המנגנון שהפיל אותנו:** אחרי 200 הצלחות ברצף הקצב עולה ב-0.25 עד תקרה 5. בסריקה גדולה בלי 429 קצרים ננעל על 5 → צבר חסימה קשה.

### 2.4 עיבוד אמן בודד — `backend/core/engine.py`
`process_artist` → `get_new_releases` → `get_artist_albums` (עימוד + קיטוע מוקדם) + `get_tracks_for_albums_in_batch` (אצווה של 20). כולם עוטפים כל קריאה ב-`safe_api_call` ומעבירים `CRITICAL_RATE_LIMIT` הלאה:
```python
except Exception as e:
    if "CRITICAL_RATE_LIMIT" in str(e):
        raise e   # מגיע עד scanner
    log_message(f"Error fetching albums for artist {artist_id}: {e}")
    break
```
**✅ עובדה קריטית ל-resume:** `process_artist` משתמש **רק ב-`artist['id']`**. הגישה היחידה ל-`artist['name']` (שורה `engine.py:293`) **מסומנת כהערה** (`# log_message(f"Processing artist: {artist['name']}")`). כלומר שחזור אמן כ-`{"id": aid}` בלבד **לא יקריס** את `process_artist` בקוד הנוכחי. (למרות זאת נבחר לשמור אובייקטים מלאים — ראה חלק 5, חוסן לעתיד.)

### 2.5 לולאת הסריקה — `backend/core/scanner.py` (הליבה, verbatim מקוצר)
קבוצות של 20, 5 threads, שמירת מצב אחרי כל קבוצה:
```python
chunk_size = 20
for i in range(0, len(artists), chunk_size):
    if not self.state["is_running"]: break
    chunk = artists[i:i + chunk_size]
    tasks = [loop.run_in_executor(executor, process_artist, work_sp, artist, [], [],
                                  start_date, end_date, filter_config) for artist in chunk]
    batch_results = await asyncio.gather(*tasks, return_exceptions=True)
    for res in batch_results:
        if isinstance(res, Exception):
            err_msg = str(res); print(f"Batch Error: {err_msg}")
            if "CRITICAL_RATE_LIMIT" in err_msg:
                self.log(f"⛔ CRITICAL ERROR: {err_msg}")
                critical_seconds = int(err_msg.split("CRITICAL_RATE_LIMIT:")[1].split()[0])
                critical_error = True; break
            continue
        if not res: continue
        kept, excluded = res
        if kept: results_buffer.extend(kept)
    if critical_error:
        msg, blocked_until = self._format_rate_limit_msg(critical_seconds)
        self.state["is_running"] = False; self.state["status"] = "error"
        self.state["error"] = msg
        if blocked_until: self.state["blocked_until"] = blocked_until
        self.state["results_count"] = len(results_buffer)
        self._save_state(); break
    self.state["progress"] += len(chunk)
    self.state["results_count"] = len(results_buffer)
    self._save_state()
    await asyncio.sleep(0.5)

# ── הבאג המרכזי: יציאה שמוחקת את הכל ──
if critical_error:
    self.log("Scan aborted due to Spotify rate limit.")
    return   # ← results_buffer (694 שירים) לא נשמר, לא נכנס להיסטוריה, לא מיוצא

# מסלול הצלחה בלבד:
storage.save_json(RESULTS_FILE, results_buffer)
self._save_to_history(results_buffer, settings)
# ... auto-export (משתמש ב-auto_export_name המקומי) ... status = "completed"
```
**חשוב:** המצב (progress/results_count) נשמר אחרי כל קבוצה — אבל **התוכן** (`results_buffer`) קיים רק בזיכרון ונכתב פעם אחת, בסוף, במסלול ההצלחה.

### 2.6 מצב/היסטוריה — `backend/core/scanner.py`
- `get_status()` קורא `scan_state.json` מ-GCS. בדיקת heartbeat: סריקה "רצה" בלי עדכון 120 שנ' → שגיאה "server restarted".
- `_load_state()` מאפס בכל אתחול: `is_running=False`, `status="idle"`, מוחק `error`/`rate_limit_until`.
- `_save_to_history()` שומר לקובץ נפרד + אינדקס (מקס' 50, סבב).

### 2.7 אחסון — `backend/core/storage_manager.py`
עוטף GCS/מקומי. חתימות: `save_json(filename, data)`, `load_json(filename, default=None)`, `exists(filename)`, `get_metadata(filename)`, `delete_file(filename)`. שם הקובץ = שם ה-blob (`cache/scan_state.json`).

### 2.8 frontend — `frontend/src/pages/Dashboard.tsx` (1598 שורות; נקראו 1–1166; השאר מודאלים)
- **Polling:** רק ב-`is_running`, כל **2000ms**, קורא `/api/status`; ב-`completed`/גידול `results_count` → מושך `/api/results`.
- **באנרים לפי `status`:** `rate_limited` (כתום "auto-resume"), `completed` (ירוק), `error` (אדום "Scan Failed" + dismiss → `/api/dismiss-error`).
- **התחלה:** `handleStartScan` → `POST /api/start`. **עצירה:** `POST /api/stop`.
- ⚠️ שורות 1167–1598 (מודאלים: היסטוריה/בורר אמנים/אוטומציה) לא נקראו — התוכנית לא נוגעת בהם.

### 2.9 קוד מת (✅ מאומת)
`backend/core/state_manager.py` (`ScanManager`, מתודות `pass`) **לא מיובא בשום מקום**. הקוד החי הוא `scanner.py` בלבד.

---

## חלק 3 — התוכנית + דוגמאות יישום (קוד מוצע, ❗עדיין לא נכתב · עודכן אחרי ביקורת #1)

### דרישות המשתמש (סוכמו בשיחה)
1. אף פעם לא לאבד תוצאות חלקיות.
2. המשכה **אופציונלית** מהנקודה המדויקת (המשתמש בוחר: המשך / סריקה חדשה).
3. **אפשרות א':** ההמשכה עובדת על הרשימה **הקפואה** של האמנים שהסריקה התחילה איתם; אמנים שנוספו בינתיים ייכנסו רק לסריקה הבאה.
4. האטה מספקת כדי להימנע מחסימה, בלי להגזים — יעד **~2 בקשות/שנייה, ~45 דק'**.
5. בהמשכה: בלי כפילויות ובלי דילוגים.

### 3.1 חלק 1 — לא לאבד שירים (עם פיצול סטטי/דינמי)
**שני קבצים** (במקום אחד — ראה חלק 1.3 ו-5, כי הרשימה 3MB לא יכולה להיכתב 226 פעם):
- `gs://aumradar/cache/scan_artists_snapshot.json` — הרשימה **הקפואה** של אובייקטי האמנים המסוננים. נכתב **פעם אחת** בתחילת הסריקה.
- `gs://aumradar/cache/scan_checkpoint.json` — הדינמי בלבד. נכתב **אחרי כל קבוצה**.

```python
SNAPSHOT_FILE   = "cache/scan_artists_snapshot.json"
CHECKPOINT_FILE = "cache/scan_checkpoint.json"

# פעם אחת, בתחילת הלולאה (אחרי סינון exclude/selection):
storage.save_json(SNAPSHOT_FILE, artists)   # הרשימה הקפואה המלאה

def _save_checkpoint(self, next_index, total, results_buffer, settings,
                     auto_export_name, status, blocked_until=0):
    storage.save_json(CHECKPOINT_FILE, {
        "status": status,                 # "in_progress" | "blocked_resumable" | "interrupted" | "interrupted_error"
        "next_index": next_index,
        "total": total,
        "results": results_buffer,        # ~2MB לכל היותר
        "settings": settings,
        "auto_export_name": auto_export_name,   # ← הפער ששנינו פספסנו (חלק 5)
        "blocked_until": blocked_until,
        "heartbeat": time.time(),
    })

# אחרי כל קבוצה מוצלחת:
self._save_checkpoint(i + chunk_size, len(artists), results_buffer, settings, auto_export_name, "in_progress")

# בענף החסימה — קודם שומרים, ואז יוצאים:
if critical_error:
    self._save_checkpoint(i, len(artists), results_buffer, settings, auto_export_name,
                          "blocked_resumable", blocked_until=time.time() + critical_seconds)
    self.state["status"] = "blocked_resumable"
    self._save_state()
    return
```
> `next_index=i` (ולא `i+chunk_size`) בענף החסימה — הקבוצה שנקטעה תרוץ מחדש בהמשכה (הדדופ מנקה כפילויות).

### 3.2 חלק 2 — Resume אופציונלי (בלי כפילויות + זיהוי מוות שקט)
**Endpoints חדשים ב-`scan.py`:**
```python
@router.get("/checkpoint")
def get_checkpoint(): return scanner.get_checkpoint_info()   # קיים? כמה הושלם? כמה שירים? חסום/מופרע?

@router.post("/resume")
async def resume_scan(background_tasks: BackgroundTasks, sp=Depends(get_spotify_client)):
    if scanner.get_status()["is_running"]:
        return {"status": "error", "message": "Scan already running"}
    background_tasks.add_task(scanner.resume_scan, sp, get_app_client())
    return {"status": "resumed"}
```
> ⚠️ **תיאום עם 3.4:** ה-endpoints למעלה משתמשים ב-`background_tasks.add_task` — זה מ**לפני** המעבר למודל ה-Job. במודל הסופי (3.4) `/api/start` ו-`/api/resume` **מפעילים Cloud Run Job** (דרך Jobs API), לא BackgroundTask. הלוגיקה של `scan_process`/`resume_scan` זהה; רק מנגנון ההפעלה משתנה.

**הגיון ההמשכה ב-`scanner.py`:**
```python
async def resume_scan(self, sp, app_sp=None):
    cp = storage.load_json(CHECKPOINT_FILE)
    artists = storage.load_json(SNAPSHOT_FILE)          # הרשימה הקפואה המלאה (אובייקטים)
    if not cp or not artists: return
    results_buffer = cp["results"]
    seen = {t["uri"] for t in results_buffer}           # מניעת כפילויות לפי uri
    auto_export_name = cp.get("auto_export_name")       # נשמר → auto-export עובד גם ב-resume
    start_index = cp["next_index"]
    # אותה לולאה בדיוק, אבל: for i in range(start_index, len(artists), chunk_size)
    # ב-extend: kept = [t for t in kept if t["uri"] not in seen]; seen |= {t["uri"] for t in kept}
    # בסיום מלא בלבד: save_json(RESULTS_FILE) + _save_to_history + auto-export(auto_export_name) פעם אחת,
    #                 ואז delete_file(CHECKPOINT_FILE) + delete_file(SNAPSHOT_FILE)
```
**זיהוי מוות שקט (🟡 מהביקורת):** ב-`get_status()` — אם קיים `scan_checkpoint.json` בסטטוס `in_progress` אבל אין סריקה רצה (`heartbeat` ישן > 120 שנ'), לסמן אותו `interrupted` ולהציע Resume. כך גם instance שנהרג באמצע (למשל אחרי סגירת לשונית) ניתן להמשכה — לא רק חסימה מפורשת. ⚠️ **עודכן (סבב 3):** במודל ה-Job הזיהוי הסמכותי חי ב-**entrypoint של ה-Job** (חלק 3.4); `get_status()` משמש רק לתצוגת ה-UI.

**ה-frontend** — באנר על בסיס `/api/checkpoint`, בלי המשכה אוטומטית:
```tsx
// "נעצרה ב-4500/4523 · 694 שירים שמורים · מתפנה בעוד ~23ש'"   (או "הופרעה" למוות שקט)
<button onClick={() => axios.post('/api/resume')}>המשך</button>
<button onClick={startNewScan}>סריקה חדשה</button>  // מוחק checkpoint+snapshot ומריץ /api/start
```

### 3.3 חלק 3 — האטה ל-~2 rps + "נשימות" + jitter
```python
START_RPS = 2.0     # במקום 4.0
CEIL_RPS  = 2.0     # במקום 5.0 → אין טיפוס אוטומטי
BREATHE_EVERY_N = 500
BREATHE_SECONDS = 25
# ב-safe_api_call: מונה בקשות; כל N → _blocked_until = max(_blocked_until, monotonic()+BREATHE_SECONDS)

# jitter (🟡 מהביקורת) — ב-_pace, במקום שינה מדויקת:
import random
time.sleep(min(wait + random.uniform(0.1, 0.4), 1.0))
```
חישוב: ~5,000 בקשות ÷ 2 = ~2,500 שנ' ≈ ~42 דק' + נשימות/jitter ≈ **~45 דק'**. מספרים מדויקים יכוילו אחרי הרצה נקייה.

### 3.4 מודל הריצה — כל סריקה רצה כ-Cloud Run Job (עדכון מהותי, 2026-07-19)
**דרישה שהובהרה:** הדפדפן לא בהכרח נשאר פתוח — **גם בסריקה ידנית**. הסריקה חייבת להסתיים בצד השרת עד הסוף, ללא תלות בדפדפן, בשני הנתיבים.

**המשמעות:** אי אפשר להריץ סריקה כ-FastAPI BackgroundTask (תלוי ב-polling כדי לשרוד; `min-instances=1` נפסל בעלות). לכן — **כל סריקה, ידנית ומתוזמנת, רצה כ-Cloud Run Job אחד** שרץ עד הסוף.
- **Job יחיד** (`aumradar-scan`) שמריץ את `scan_process` עד סיום וכותב מצב/תוצאות/checkpoint ל-GCS.
- **טריגר ידני:** `/api/start` כותב settings ל-GCS + מפעיל את ה-Job דרך Jobs API, ומחזיר מיד.
- **טריגר מתוזמן:** Cloud Scheduler מפעיל את אותו Job שבועית.
- **המשכה:** `/api/resume` מפעיל את ה-Job במצב resume.
- **ה-frontend הופך לצופה בלבד:** דוגם `/api/status` (קורא GCS). סגירת הדפדפן לא משפיעה על הסריקה.
- **אימות ב-Job (הדלס):** ה-Job צריך את טוקן המשתמש (קריאת אמנים במעקב + יצירת פלייליסט). קיים כבר: `automation_tokens.json` שומר refresh token (נשמר ב-callback ההתחברות, `auth.py`). ה-Job הידני ישתמש באותו טוקן שמור — בלי flow התחברות חדש.
- **השלכה על היקף:** צריך entrypoint ל-Job (סקריפט שמריץ `scan_process` ב-`asyncio.run` ויוצא), הגדרת Job בתמונת ה-Docker הקיימת, וחיווט `/api/start`+`/api/resume`+Scheduler ל-Jobs API. הלוגיקה של הסריקה (חלקים 1–3) נשארת זהה.
- ⚠️ **gotcha (ביקורת #3):** ברירת המחדל של Cloud Run Job task-timeout = **10 דקות** (600 שנ'). חובה `--task-timeout=7200s` (שעתיים), אחרת ה-Job נהרג לפני סיום ~45 דק'. בנוסף `--max-retries=0` — שאם ה-Job נכשל, Cloud Run לא יריץ אותו מחדש מאפס לבד (דורס נתונים; אנחנו שולטים ב-resume ידנית). *(מספרים אלה מאומתים מול תיעוד רשמי — ראה חלק 7.4.)*
  ```bash
  gcloud run jobs create aumradar-scan --image=... --task-timeout=7200s --max-retries=0 ...
  ```
- **החלטת lifecycle ב-entrypoint (ביקורת #3, ממצא #3):** בתחילת כל Job — טריגר מתוזמן = **סריקה חדשה** (לארכב/לדרוס checkpoint נטוש); `/api/resume` = **resume**; checkpoint `in_progress` עם heartbeat ישן (>5 דק') = נטוש → לא להמשיך בטעות.
- **הגנת מקביליות דו-שכבתית (Gemini follow-up):** (1) `/api/start`+`/api/resume` מחזירים `409` אם `is_running==True` ו-heartbeat טרי (<2 דק') — לא מפעילים Job. (2) **entrypoint של ה-Job** קורא `scan_state.json` בהתחלה; אם יש סריקה פעילה עם heartbeat חי מ-instance אחר → מבטל את עצמו נקי (`exit 0` + לוג). השכבה השנייה היא הנעילה האמיתית. *(מרוץ שאריתי זעיר נשאר — מקובל בסקייל של משתמש יחיד.)*

---

## חלק 4 — סיכונים ופערים (יושרה)
1. ~~**מגבלת Cloud Run / הישרדות משימת רקע**~~ — **התייתר (superseded) ע"י מודל ה-Job (חלק 3.4).** הניתוח המקורי היה נכון: משימת רקע ב-Service אינה מובטחת (אין מספר קבוע להשמדה — ה"~15 דק'" היה הערכה לא-מאומתת; ה-polling הוא שהחזיק את ה-instance חי). מאחר שכל סריקה עכשיו רצה כ-Cloud Run Job שרץ עד הסוף — הסיכון הזה כבר לא קיים בשני הנתיבים.
2. ✅ **גודל ה-checkpoint — נפתר:** הפיצול (snapshot פעם אחת + checkpoint דינמי) מוריד את הכתיבה הקבועה מ-~3MB ל-~2MB לכל היותר, בלי לשכפל את רשימת האמנים. כתיבה כל קבוצה נשארת (זולה).
3. ⚠️ **לא אומת:** טווח/הגדרות מדויק של 17/07; קצב מדויק של 03/07 (הוסק); שורות 1167–1598 ב-Dashboard.
4. ✅ **הוכרע (ביקורת #3):** **כן** — `/api/results` יחזיר תוצאות חלקיות מתוך ה-checkpoint כשהסטטוס `blocked_resumable`/`interrupted` (מאפשר גם ייצוא חלקי). ראה חלק 7, ממצא #5.
5. ✅ **הוכרע (2026-07-18):** הסריקה המתוזמנת רצה **ללא דפדפן פתוח** (שגר-ושכח). מכאן: רשת ה-checkpoint+resume הידנית **אינה מספיקה** לנתיב המתוזמן — הסריקה חייבת להסתיים לבד. נדרש שינוי תשתית.
   - ✅ מהקוד: `automation.py` כבר מתוכנן ל-trigger חיצוני (`get_headless_client()` מ-refresh token; `should_run_now()` "trusts the trigger"). ה*התחלה* ללא דפדפן קיימת.
   - ⚠️ לא אומת אם קיים Cloud Scheduler job בפועל (שגיאת רשת בבדיקה — לאשר בהמשך).
   - ✅ **הוכרע (2026-07-18): נבחר (ב) — Cloud Run Job + Cloud Scheduler.** (א) `min-instances=1` נפסל בגלל עלות instance תמיד-דלוק.
   - **למה Job עדיף מעבר לעלות:** Job רץ **עד הסוף** (timeout מוגדר, נגיד ~שעתיים) ולא נהרג באמצע — אין לו תלות ב"בקשות פעילות". לכן **בעיית קריסת ה-instance נעלמת לחלוטין בנתיב המתוזמן**.
   - נפסלה חלופת "בקשה סינכרונית ארוכה" — ל-Cloud Scheduler יש deadline של ~30 דק', לא אמין ל-45 דק'.
   - **תשובה ל"מאיזו דקה יש חשש לקריסה":** אין מספר מובטח ל-Service background task (גוגל לא מבטיחה — לכן קיימים Jobs). בעיצוב שלנו הדקה לא מגבילה: **מתוזמן (Job)** = אין חלון קריסה; **ידני (Service)** = ה-polling כל 2 שנ' מחזיק את ה-instance חי לאורך כל הסריקה, וסיכון מתחיל רק אם סוגרים לשונית — שם רשת ה-checkpoint תופסת.

---

## חלק 5 — סבב ביקורת חיצונית #1 + ההערכה שלי (2026-07-18)

מבקר חיצוני (staff-level) עבר על התוכנית. להלן ממצאיו, **וההערכה שלי אחרי אימות מול הקוד האמיתי** — לא קבלה עיוורת.

### 5.1 מה שהתקבל מהמבקר ✅
- **🟠 אובדן חלקי בתוך batch שקרס — צדק, ומרפא את עצמו.** ✅ אומת: `asyncio.gather` מחכה לכל ה-20; ה-`break` מדלג על תוצאות שאחרי החריגה; אבל `next_index=i` מריץ את הקבוצה מחדש והדדופ תופס. גם בלי-כפילות וגם בלי-דילוג מתקיימים. אין מה לתקן.
- **🟡 הישרדות ב-Cloud Run תלויה ב-polling — צדק וחשוב.** אומץ: סטטוס `interrupted` + זיהוי heartbeat מת (חלק 3.2).
- **דגלי over-engineering — צדק.** לא פותרים את מרוץ ה-`is_running` (משתמש יחיד), ולא מקמצים בכתיבות. סוגר את ההחלטה הפתוחה: **checkpoint אחרי כל קבוצה**.
- **Jitter — אומץ כפוליש זול** (חלק 3.3).
- **GO — מוסכם**, אחרי ה-deltas.

### 5.2 איפה המבקר טעה ❌ (עם הוכחה)
- **הממצא ה"חמור" (🔴 קריסה על `artist['name']`) — false positive בקוד הנוכחי.** ✅ אומת ב-`engine.py:293`: השורה היחידה שניגשת ל-`artist['name']` **מסומנת כהערה**. `process_artist` משתמש רק ב-`artist['id']`. שחזור כ-`{"id": aid}` **לא יקריס** כלום היום. (אימצנו בכל זאת שמירת אובייקטים מלאים כביטוח לעתיד — לא בגלל קריסה קיימת.)
- **הטעות העובדתית: "כמה עשרות KB" — שגוי.** ✅ אומת מ-GCS: רשימת האמנים = **3.03 MB** (4,528 אמנים). יישום ההצעה כלשונה (אובייקטים מלאים בתוך checkpoint שנכתב כל קבוצה) = **~680 MB** העלאות מיותרות. **התיקון:** פיצול סטטי/דינמי (חלק 3.1).

### 5.3 מה ששנינו פספסנו 🔍
- **`auto_export_name` הוא פרמטר נפרד — לא בתוך `settings`.** ✅ אומת: `scan_process(self, sp, settings, app_sp=None, auto_export_name=None)`; רק נתיב האוטומציה מגדיר אותו. לכן אם **סריקה מתוזמנת** נחסמת וממשיכים אותה — שם הפלייליסט אבד ולא יהיה auto-export. **תיקון:** לשמור `auto_export_name` ב-checkpoint (חלק 3.1–3.2).

### 5.4 עדכוני התוכנית (deltas) — כבר משוקללים בחלק 3
1. פיצול לשני קבצים: snapshot אמנים (פעם אחת) + checkpoint דינמי (כל קבוצה).
2. הוספת `auto_export_name` ל-checkpoint.
3. סטטוס שלישי `interrupted` + זיהוי heartbeat מת → המשכה גם במוות שקט.
4. Jitter ב-`_pace`.
5. נשאר: כתיבה כל קבוצה, בלי locks למרוץ, האטה ל-2 rps + נשימות.

**סטטוס: GO** (אחרי ה-deltas) — ראה חלק 6 לתוצאת סבב ביקורת #2.

---

## חלק 6 — סבב ביקורת חיצונית #2 + ההערכה שלי (2026-07-18)

מבקר שני החזיר **NO-GO** על בסיס ממצא "קריטי ודאי". אימתתי אותו מול הקוד ומול הלוגים — **הוא שגוי**, וה-NO-GO אינו מוצדק.

### 6.1 הפרכת הממצא ה"קריטי" (🔴 נעילת threads ל-24 שעות) — ❌ שגוי
טענת המבקר: "`_blocked_until` מתעדכן ל-+24 שעות וה-threads ישנים 24 שעות בתוך ה-executor."

**הפרכה (✅ מאומת בקוד `engine.py`):**
- בחסימה **ארוכה** הקוד עושה `raise Exception(f"CRITICAL_RATE_LIMIT:{retry_after}")` בשורות 70–71 — **לפני** הכתיבה ל-`_blocked_until` (שורה 80). הערך 85251 נוסע **רק כמחרוזת השגיאה**, לא נכנס למצב הקצב.
- השורה `_blocked_until = max(_blocked_until, target)` רצה **רק** ל-429 **קצר** (`retry_after ≤ 60`), כלומר `_blocked_until` לעולם לא גדול מ-~now+61 שנ'. **אין שינה של 24 שעות** — לכל היותר ~61 שנ', ורק ב-429 קצר.
- `asyncio.gather(return_exceptions=True)` (`scanner.py:288`) **מחכה שכל ה-20 tasks יסתיימו** לפני שהחריגה מטופלת. עד שהסקאנר רואה את `CRITICAL_RATE_LIMIT`, אין threads "רצים" שאפשר לתקוע.

**הוכחה אמפירית (לוגים 17/07):** CRITICAL ב-`07:17:32.954` → `Scan aborted` + `cleanup (finally block)` ב-`07:17:33.061` — **107ms** אחרי. השרת המשיך להחזיר `GET 200` מיד (`07:17:33.992`, `07:17:34.359`). אילו ה-threads היו נתקעים 24 שעות, ה-`cleanup` לא היה רץ 100ms אחרי, וה-instance היה קופא. **הוא לא נתקע — זה מה שקרה בפועל.**

→ ה"תיקון" שהוצע (`raise ב-_pace אם blocked>60`) הוא **no-op** — פותר בעיה שלא קיימת. **גרגר האמת היחיד:** thread בודד יכול לחכות עד ~61 שנ' ב-429 קצר. תקין ומכוון, לא באג.

### 6.2 מה שהתקבל מהמבקר ✅
- **🟠 מצב מתוזמן / "שגר ושכח" — נקודה אמיתית וחשובה.** לזרימה ידנית (דפדפן פתוח) הכל בסדר. לאופציה המתוזמנת **בלי** דפדפן פתוח — לא בטוח ש-Cloud Run ישאיר instance חי ל-45 דק'. רשת הביטחון (`interrupted` + checkpoint) הופכת זאת לניתן-להמשכה ידנית; סיום אוטומטי מלא ידרוש `min-instances=1` או Cloud Scheduler/Tasks. → החלטה פתוחה (חלק 4, פריט 5).
- **🟡 מרוץ `is_running` — תיקון זול מאומץ:** להשבית את כפתור ההתחלה מיד ב-`onClick` ב-frontend + להחזיר `409` ב-backend כשכבר רץ. בלי locks. (כפילות React Strict Mode היא dev-only, לא בפרודקשן.)
- **דדופ ברמת `extend` — כבר בתוכנית** (חלק 3.2). **Jitter — כבר בתוכנית** (חלק 3.3; הערה: `_pace_lock` כבר מסדר את ה-threads בתור אחד-אחד, אז אין "עדר" אמיתי, אבל jitter עדיין מועיל כדי לא לירות בקצב סדיר מדי).

### 6.3 סטטוס מתוקן אחרי סבב #2
**GO.** ה-NO-GO נשען על קריאה שגויה של קוד ה-pacing, שהופרכה בקוד ובלוגים. נותרה **החלטה אחת פתוחה** למשתמש: התנהגות המצב המתוזמן (חלק 4, פריט 5). כל שאר הממצאים הם או כבר-בתוכנית, או תוספות זולות שאומצו (חלק 6.2).

---

## חלק 7 — סבב ביקורת חיצונית #3 (Gemini) + ההערכה שלי (2026-07-19)

בניגוד לסבב #2, כאן **כל 5 הממצאים אמיתיים** (אומתו מול הקוד). מאושרים במלואם, עם דיוקי היקף.

### 7.1 ממצאים מאושרים
- **🔴 #2 — אובדן שקט על 5xx/רשת (באג *קיים היום*, לא קשור ל-Job).** ✅ `auth.py:34-38` — `retries=0, status_retries=0`. כל 500/502/503/504/ניתוק נזרק מיד → `engine.py:216-221` ו-`249-254` עושים `log + break/continue`, האמן נספר "הושלם" אבל אלבומים אבדו בשקט. מפר דרישה #1. **תיקון:** retry עם backoff ל-5xx/רשת בתוך `safe_api_call`; אם הכל נכשל — לא לדלג בשקט (לעצור/לסמן).
- **🔴 #1 — פקיעת טוקן משתמש בריצה >60 דק' (עם תנאי).** ✅ `app_sp` (`SpotifyClientCredentials`) מתרענן אוטומטית — בטוח. רק **טוקן המשתמש** (`get_headless_client`, `Spotify(auth=access_token)` סטטי) בעייתי, ובשימוש רק בהתחלה (שליפת אמנים) ובסוף (auto-export). מתפוצץ רק אם ריצה בודדת > ~60 דק', בעיקר ב-auto-export המתוזמן. **תיקון:** לרענן טוקן משתמש לפני auto-export / auth_manager דינמי.
- **🟠 #3 — "זומבי מתוזמן".** ✅ זיהוי `interrupted` חי ב-`get_status()` שנקרא רק מה-frontend; בנתיב המתוזמן בלי דפדפן הוא לא רץ. **תיקון:** החלטת lifecycle ב-**entrypoint של ה-Job** (חלק 3.4): מתוזמן=חדש (ארכוב נטוש), resume=המשך, heartbeat ישן>5 דק'=נטוש.
- **🟡 #5 — תוצאות ביניים לא נראות (עונה על שאלה פתוחה #4).** ✅ `get_results()` (`scanner.py:459`) קורא רק `scan_results.json` (נכתב בסיום מלא). **תיקון:** `/api/results` יקרא מה-checkpoint כשמושהה. סוגר החלטה #4 (חלק 4).
- **🟡 #4 — פרץ בקשות בחסימה קריטית (טווח חסום).** ✅ אמיתי אך חסום ל-tasks של אותה קבוצה (~5), לא ספאם אינסופי. **תיקון (הקשחה זולה):** דגל `_CRITICAL_ABORT` גלובלי ש-`safe_api_call` בודק לפני הרשת.

### 7.2 מה שגם גימיני פספס 🔍
- **Cloud Run Job task-timeout ברירת מחדל = 10 דק'** → חובה `--task-timeout≈7200`, אחרת ה-Job נהרג ב-10 דק'. (נכנס לחלק 3.4.)
- **הגנה מפני שתי הרצות Job במקביל** (נגזרת מ-#3 + מרוץ `is_running`).

### 7.3 Checklist תיקונים לפני מימוש (מסבב #3 + follow-up)
1. **retry ל-5xx/רשת** ב-`safe_api_call` (3 ניסיונות, backoff); אם כולם נכשלו — **עצירה מבוקרת** לאותו מסלול resumable (checkpoint + סטטוס + הודעה), **לא** דילוג שקט. ⚠️ ה-except blocks ב-`engine.py:216-221,249-254` חייבים לפרסם את החריגה החדשה — כרגע הם מפרסמים **רק** `CRITICAL_RATE_LIMIT`, אז 5xx ייפול ל-`break`/דילוג. [#2 · חודד בסבב 4]
2. **טוקן משתמש = provider דינמי** שמרענן על 401 (או יזום כל ~50 דק') — מכסה את שלוש הנקודות: שליפת אמנים, resume, auto-export. לא רענון חד-פעמי לפני export בלבד. [#1 · חודד בסבב 4]
3. **entrypoint של ה-Job:** lifecycle (חדש/resume/נטוש) + `--task-timeout=7200s` + `--max-retries=0`. [#3]
4. **`_CRITICAL_ABORT` flag** גלובלי ב-`engine.py`. [#4]
5. **`/api/results` קורא מ-checkpoint** כשמושהה. [#5]
6. **הגנת מקביליות דו-שכבתית:** API `409` + entrypoint lock (heartbeat). [Gemini follow-up]
7. **סטטוסים נפרדים** לעצירת רשת (`interrupted_error`) מול חסימת-קצב (`blocked_resumable`) — הודעות שונות, אותו resume. ✅ **הוכרע (2026-07-19): להבחין.**
8. **timeout קשיח (~6s) לקריאות GCS** ב-`storage_manager.py` — שכתיבה תיכשל נקי בתוך חלון ה-10 שנ' של SIGTERM→SIGKILL. מזערי; אין סכנת השחתה (כתיבת GCS אטומית). [חדש בסבב 4]

### 7.4 אימות מספרי Cloud Run מול תיעוד רשמי (✅ הושלם 2026-07-19)
| טענה | תוצאה | ערך מאומת |
|---|---|---|
| Job task-timeout ברירת מחדל = 600s (10 דק') | ✅ אושר | ברירת מחדל 10 דק' |
| Job task-timeout מקסימלי | ❌ **תוקן** | **168 שעות (7 ימים) = 604,800s**, לא 24ש'. (GPU: 1ש'.) אצלנו 7200s — עמוק בתוך הטווח. |
| Job `--max-retries`: ברירת מחדל 3, `=0` מבטל auto-retry | ✅ אושר | ברירת מחדל 3, טווח 0–10; `0` = ריצה אחת בלי retry |
| Service request timeout מקסימלי = 60 דק' | ✅ אושר | ברירת מחדל 300s, ניתן להאריך עד 3600s |
| Service מבטיח סיום עבודת רקע (cpu-throttling=false) | ❌ **הופרך** | **אין ערובה** — instance עלול לקבל SIGTERM→SIGKILL (~10s grace). גוגל ממליצה Jobs ל-run-to-completion. מאשש את בחירת ה-Job. |

בונוס: התיעוד ממליץ שבקשות Service ארוכות מ-15 דק' יהיו resumable/idempotent — מאשש ישירות את עיצוב ה-checkpoint/resume.
מקורות: `cloud.google.com/run/docs/configuring/{task-timeout,max-retries,request-timeout}` + `.../container-contract`.

**מסקנה:** הגדרות ה-Job (`--task-timeout=7200s --max-retries=0`) נכונות ובטוחות. תיקון עובדתי יחיד: המקסימום 7 ימים ולא 24ש' — לא משפיע על התוכנית.

**סטטוס: GO** — כל הממצאים מהסבבים 1–3 + follow-up שוקללו. הבאג ה"קיים היום" (#2) עדיף לתקן כחלק מחלק 1 (רשת ביטחון), כי הוא-עצמו מקור לאובדן שקט.

---

## חלק 8 — סבב ביקורת #4 + ההערכה שלי (2026-07-19)

**NO-GO — אבל מטעה.** שני ה"באגים הוודאיים" הם **בדיוק ממצאים #1 ו-#2 מסבב 3, שכבר ב-checklist** (7.3, פריטים 1–2). המבקר דיווח מחדש פריטים מתוכננים כחדשים. הם אמיתיים וחייבים מימוש — אבל לא חושפים חוסם חדש.

### 8.1 מה שאושש/חוזק
- ✅ **אטומיות checkpoint (תשובה לפרוב שלי):** כתיבת אובייקט ל-GCS אטומית — SIGKILL באמצע כתיבה משאיר את הגרסה הקודמת שלמה, אין קובץ פגום. מאשש שאין צורך ב-temp-file-rename.
- **טוקן (#1):** חודד — provider דינמי שמרענן על 401 (מכסה fetch+resume+export), לא רק לפני export.
- **5xx (#2):** חודד — ה-except blocks ב-`engine.py:216-254` חייבים לפרסם חריגה ייעודית (`ScanInterruptedException`) → `_CRITICAL_ABORT` → checkpoint, כי כרגע הם מפרסמים רק `CRITICAL_RATE_LIMIT`.

### 8.2 ממצא חדש יחיד (מזערי)
- **timeout ל-GCS IO** תחת חלון ה-grace: ~6s ב-`storage_manager.py` לסגירה נקייה. אין סכנת השחתה (כתיבה אטומית) — רק לוג נקי יותר. → checklist פריט 8.

### 8.3 דגלי over-engineering — תואם לתוכנית
generation-match locking, backoff אדפטיבי מורכב, temp-file-rename — כולם נפסלו, תואם למה שכבר החלטנו.

### 8.4 מסקנה
ה-NO-GO מסתכם ל**"ממש את 2 התיקונים שכבר תכננת + timeout מזערי אחד"**. אין החלטה חדשה נדרשת, אין שינוי מהותי בתוכנית. מהצד שלנו: **GO** — התיקונים האלה הם חלק מהמימוש ממילא.
