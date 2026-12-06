# רשומה: הקמת שיטת העבודה (06.12.2026)

## מה התבקש
לקרוא את `docs/WORKING_METHOD_BOOTSTRAP.md` ולפעול לפיו. בעל המוצר אישר את ההשערות (פרויקט, תסכולים, אפליקציית דסקטופ), אישר קריאת 21 שיחות קודמות, אישר את המבנה ("מאשר") והכריע "הכרעה 1 א".

## מה נמצא
- אין `CLAUDE.md` לפרויקט ו-`.claude/` ריק (נמדד).
- מקורות הכללים: `~/.claude/CLAUDE.md` (גלובלי), 13 קובצי זיכרון, מסמכי התכנון ב-`artist-health/` (נמדד).
- סתירה: `dont-checkpoint-mid-plan` (09.08) מול העצירה "לפני מיזוג ודחיפה" הגלובלית. הוכרע: החלטה 2.
- זיכרון שהתיישן: קצב 4/5 בקשות לשנייה (בקוד 2.0, `backend/core/engine.py:34-36`); תיאור הדליפה "דחוף, לא נפתר"; האינדקס "שלב 4 נשאר"; `aumradar-weekly` מתואר כפעיל (מושהה מאז 06.08) (נמדד).
- סקירת השיחות: סקריפט `digest.py` בתיקייה הזמנית שלף 453 הודעות של בעל המוצר מ-21 שיחות (112KB); 5 שיחות עברו דחיסה. סוכן Haiku אחד קרא את התקציר (כ-135 אלף טוקנים). הממצאים: 8 בקשות להסבר פשוט, כ-10 הודעות על בדיקה לפני שהעדכון עלה, 4 פעמים החלטה בלי שאלה, 3 פעמים "מסכים באנגלית", 4 בקשות שנשכחו. התקציר נמחק.
- בקשות שהסוכן דיווח כשנשכחו ונמצאו בגיט, ולכן לא נכנסו לדברים הפתוחים: סרגל ניווט וחיפוש אמן (452bc94), מספר האמנים במעקב בכותרת (9784484), הודעת החסימה בתוך באנר החידוש (846d423).
- תמיכה ב-`.claude/rules/` עם `paths:` בגרסה 2.1.162: נמדד בחיפוש בקובץ ההרצה המותקן.

## מה שונה
- נוצרו: `CLAUDE.md`, `.claude/rules/backend.md`, `.claude/rules/frontend.md`, `docs/ARCHITECTURE.md`, `docs/GLOSSARY.md`, `docs/DONE_CHECKLIST.md`, `docs/planning/DECISIONS.md`, `docs/planning/OPEN_ITEMS.md`, הרשומה הזאת.
- הועברו (לא היו בגיט): שלוש רשומות ל-`docs/planning/`, `scan-resilience-review.md` ל-`docs/planning/archive/`, שני פרומפטים ל-`docs/planning/prompts/`. ההפניות אליהם עודכנו במסמכים ובזיכרון.
- זיכרון: עודכנו `aumradar-secret-leak`, `aumradar-ratelimit-state-arch`, `aumradar-scan-resilience-impl`, `dont-checkpoint-mid-plan`, `planning-only-no-code`, `aumradar-health-live-state-2026-11`, ו-`MEMORY.md`. שום דבר לא נמחק.
- לא נשמר בגיט.

## המשך (אותו יום)
- בעל המוצר: "ומאשר א", כתשובה לשתי ההכרעות שהיו פתוחות: מתאם לכל בקשה (החלטה 23) וענף בסיס `feat/artist-health-planning` (החלטה 24). הפירוש: א בשתיהן.
- נוצרו `.claude/skills/coordinator-aum/SKILL.md` ו-`docs/planning/prompts/_TEMPLATE.md`; `CLAUDE.md` קיבל סעיף "מתאם ומבצעים".
- שם הסקיל שונה מ-`coordinator`, כי בשם הזה כבר קיים סקיל של RTBFIL. הסקיל של RTBFIL לא נקרא: הוא מחוץ לתיקיית הפרויקט.
- תמיכה בסקילים בתיקיית הפרויקט בגרסה 2.1.162: נמדד בחיפוש בקובץ ההרצה.

## מה פתוח
- שמירה בגיט של קבצי ההקמה (`OPEN_ITEMS.md` #3).
- `docs/WORKING_METHOD_BOOTSTRAP.md` ו-`docs/Aum Artist IG - extracted (1).xlsx` נשארו במקומם.
