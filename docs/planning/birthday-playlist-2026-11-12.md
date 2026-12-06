# Birthday playlist 2026-11-12 — "🎂 יומולדת 2026 · הכי אהובים"

Playlist: https://open.spotify.com/playlist/1gvx7yn1yIWe5b44DpIO2r (private, 300 tracks — measured after write)

## User decisions (chat, 2026-11-12)
- "כל פלייליסט שבועי week#xxx נחשב וגם כל שאר הפלייליסטים חוץ מ outofplaylist או כל מיני פלייליסטים שברור שהם לא העניין"
- "הפלייליסט השבועי הוא ההוכחה הטובה שהשיר טוב"
- "שים לב גם לשמות הפלייליסטים הם מעידים על סוג המוזיקה"
- Derived playlist: "אין מה להשתמש בו כבסיס". Israeli share: "לא באמת משנה".

## Data sources (measured)
- `gs://aumradar/cache/library_index.json` generated 2026-11-07: 13,293 songs, 7,819 liked, 772 playlists (Out Of Playlist already excluded). Covers followed artists only.
- Fetched live: Skiley `7oWbt8KVrQon3oKYG0GYRT` (200), "מוזיקת רקע" `7hntZXjCRdLNUble2lmfed` (34, the user's derived playlist), Week#336 now closed (19).
- Coverage: 186/200 Skiley tracks are in the index; 189/200 by a followed artist.
- Genres: `cache/artists_cache.json` (Dec 2025), 2,572/3,994 artists have genres.
- Token: prod refresh token copied to scratch, refreshed locally with `backend/.env` creds; prod token file not written. No new refresh token was issued.

## Scoring
Playlist classes by name: weekly 353, other 356, excluded 27 (All/AIO/dumps, Releases, Weekly Radar, למיין, להקשיב, Check, Shazam, לייק מתעדכן, Outofparty), fav 23 (Favorite, AumTops, Masterpiece, Best of 2024-2026…), listen 12 ([Skiley], Top tracks, Repeat Rewind). Open ❤ week skipped (re-pulled closed).

love = 2·weekly + 2·fav + 2·min(listen,3) + 1·other + 1.5·liked

vibe (from playlist names + artist genres): +1 per party/groove name (party, Dj, Upim, dance, birthday, groove, afro, dancehall, reggae, house, שישי, summer…), −1.5 per quiet/heavy name (sad, romantic, slow, late night, meditation, psy, trance, hard techno, drum & bass, memorial…), −0.5 per gym/chill/work name, +0.75 dance-friendly genre, −1.25 heavy/quiet genre.

score = love + 0.6·clip(vibe, −3, 4)

Age correction: songs were grouped by the season of their first weekly playlist (S1 ≤100, S2 ≤200, S3 ≤300, S4 >300, none). Without it, new songs lose to old songs, which have had more time to land in playlists: only 8/34 of the user's own "מוזיקת רקע" picks reached the top 300. Ranking is by percentile within the group.

Eligible: vibe > 0, or vibe = 0 for S4 (too new to carry any tag). Top 300 taken.

## Result (measured)
- 300 tracks; 267 are not in the Skiley 200; 73 Israeli (Hebrew title or Israeli/Mizrahi genre); 245 liked; 168 in at least one weekly.
- Groups: none 132, S3 65, S2 49, S1 33, S4 21.
- Calibration: 13/34 of "מוזיקת רקע" made it in.
- Cut by vibe: 199 songs with love ≥ 8, mostly Late Night / Romantic / folk / Valentine (sample of 25 checked by hand).

## Known gaps (not measured unless stated)
- Songs by non-followed artists that are only in playlists, not liked, are missing from the index (~7% of the Skiley 200 — measured).
- No audio data (tempo/energy): Spotify blocks it for this app. Vibe is inferred from names and genres only.
- Ordering inside the playlist = rank; intended to be played on shuffle.

## Opening playlist — "🎂 יומולדת 2026 · פתיחה רגועה"
User decision: "1א". https://open.spotify.com/playlist/0pauS0eG1fMcBUQTt5EdgY (private, 60 tracks, 0 overlap with the main 300 — measured).

- Pool: the 199 songs with love ≥ 8 cut by vibe. Heavy removed (30: psy/trance/techno/gym/D&B names or heavy genre). Sad/ritual removed (24: sad, memorial, חרבות ברזל, meditation, yoga, חופה, דתי…). 145 quiet remain.
- Ranked by score (no season correction: quiet classics are the point). Top 60: 30 Israeli, 47 liked, min love 10.
- First pass ranked by season percentile and dropped top favorites (מאמי, מוסיקה לפרסומות, למעלה למטה), so it was replaced.

## Genre assessment of the 360 songs (question, no playlists created)
Script: `scratchpad/scripts/genre.py` → `scratchpad/bday/genres.json`.

Signals, in priority order: (1) the user's own genre Best-of playlists ("… | Best of 2024-2026 | Aum.Music"), weight 4; (2) Spotify artist genres, weight 3 each; (3) other playlist names, weight 1. Israeli = Hebrew in title/artist or Israeli/Mizrahi genre; Israeli songs only get Israeli buckets.

Findings (measured):
- 91/360 songs had no or weak genre signal. 73 of them were placed by artist style (my judgment of the artist, not measured against audio). 1 is left unknown (Tony T).
- Spotify tags almost every Israeli artist "mizrahi" (Anna Zak, Noa Kirel, Static, Hadag Nahash, Tuna, Ravid Plotnik…). Israeli songs were therefore re-placed: first by the user's Best-of tag, then by an artist-style map. 41 songs moved.

| Genre | Total | Main 300 | Opening 60 |
|---|---|---|---|
| Indie/Funk/Chill | 65 | 46 | 19 |
| House/Electronic | 55 | 53 | 2 |
| Hip Hop/Rap | 52 | 46 | 6 |
| Israeli Indie/Rock | 46 | 19 | 27 |
| Afrobeats/Amapiano | 41 | 41 | 0 |
| Dancehall/Reggae | 34 | 33 | 1 |
| Israeli Pop | 27 | 25 | 2 |
| Israeli Mizrahi | 19 | 17 | 2 |
| Israeli Hip Hop | 12 | 11 | 1 |
| Reggaeton/Latin | 4 | 4 | 0 |
| Pop/Mainstream | 4 | 4 | 0 |
| unknown | 1 | 1 | 0 |

Folders: the Spotify Web API has no folder endpoint; folders are made only in the Spotify app (not measured: known API surface, not tested). Genre playlists can be created by API; moving them into a folder is a manual drag.

## Four stage playlists (user: "מקבל מה שכתבת בסיכום")
Groups: 1 = Indie/Funk/Chill + Israeli Indie/Rock; 2 = Afro + Dancehall/Reggae + Reggaeton + unknown; 3 = Israeli Pop + Mizrahi + Israeli Hip Hop; 4 = House/Electronic + Hip Hop/Rap + Pop/Mainstream. Order = score.
6 songs the user had removed from the two birthday playlists were left out (measured).

| Playlist | Tracks (measured) | URL |
|---|---|---|
| 🎂 1 · צהריים רגוע | 110/110 | https://open.spotify.com/playlist/5sewkhYXrT5fH2108qleS7 |
| 🎂 2 · גרוב טרופי | 79/79 | https://open.spotify.com/playlist/0Gu6Jy7oR7KRfYv3lx5lRA |
| 🎂 3 · ישראלי שמח | 56/56 | https://open.spotify.com/playlist/1vkbhPiuLptpzZ28mMJJB5 |
| 🎂 4 · מסיבה | 109/109 | https://open.spotify.com/playlist/4sBANPMsA0xhaUxKot7eWk |

Spotify returned HTTP 503 three times (twice during creates, once on a read); no 429 was seen. The user stopped all calls ("תעצור יש מצב שנחסמת"). The user then allowed continuing ("תמשיך אם אתה לא חושב שסיכוי טוב שנחסמת"). One probe call with no retry returned 200, so there was no block. Playlist 4 already had 109 tracks, and each of the four names exists once (no duplicates), so nothing more was written. At that time the main playlist held 287 tracks, which reflects the user's own removals.

## Scripts
Scratchpad only (not in repo): `scratchpad/scripts/sp.py` (Spotify read/write helper), `scratchpad/scripts/score.py` (scoring), output `scratchpad/bday/scored.csv`.
