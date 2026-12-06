# ig-probe: measurements for the weekly Instagram post (round `ig-probe`, 06.12.2026)

Measurement scripts only. No product code. No accounts, no tokens, no secrets. Round record: `docs/planning/archive/2026-12-06-ig-probe.md`.

## One-time setup (inside this folder)
```
python -m venv .venv
.venv\Scripts\python -m pip install playwright==1.52.0 requests python-docx openpyxl
```
Needs Google Chrome installed (scripts launch it with `channel="chrome"`, headless). `.venv/` and `out/` are not committed.

## Inputs
- `ground_truth_339.json`: the 30 artists of week 339 with the Instagram handle published in the post (`handle_true`) and the Spotify artist URI.
- `old_handles.json` (not committed, personal data): created by `python make_old_handles.py`, which reads `Changed handles` from the owner's Excel in the main checkout (`docs/Aum Artist IG - extracted (1).xlsx`) read-only.

## Scripts
| Script | Question | What it does |
|---|---|---|
| `q1a_spotify_headless.py` | 1א | headless Chrome opens each artist page, scrolls to About, opens the About dialog, reads Instagram only from inside it |
| `q1b_spotify_traffic_observe.py` | 1ב | listens (only) to the web player's own requests: operation name, query hash, token endpoint, token lifetime, header names, and the `externalLinks` in the `queryArtistOverview` response |
| `q2a_instagram_plain.py` | 2א | plain HTTP GET of `instagram.com/<handle>/`, no browser |
| `q2b_instagram_headless.py` | 2ב | headless Chrome on the same page, no login |
| `ig_set.py` | 2 | the fixed handle set and order shared by 2א and 2ב (29 current + 10 replaced + 2 random controls) |
| `common.py` | | helpers; `IgBudget` enforces at least 5 s between Instagram requests and at most 100 per round (ledger in `out/ig_request_ledger.json`) |
| `summarize_all.py` | | merges `results/*.json` into the tables of the record |
| `sanitize_results.py` | | replaces replaced-handle strings in the committed results by `old_N` |
| `docker/Dockerfile` | 1א | Debian + Chromium image for the Linux run |

## Re-running
```
.venv\Scripts\python q1a_spotify_headless.py --tag host_headless_chrome
.venv\Scripts\python q1a_spotify_headless.py --tag host_headless_chrome_rerun --pause 20 --names "Name1|Name2"   # artists that errored
.venv\Scripts\python q1b_spotify_traffic_observe.py --tag host_observe
.venv\Scripts\python q2a_instagram_plain.py --tag host_plain_requests     # delete out/ig_request_ledger.json first for a new round
.venv\Scripts\python q2b_instagram_headless.py --tag host_headless_chrome
.venv\Scripts\python summarize_all.py
```
Linux run:
```
docker build -t ig-probe -f tools/probes/ig/docker/Dockerfile tools/probes/ig/docker
docker run --rm -e CHROMIUM_PATH=/usr/bin/chromium -v "<repo>/tools/probes/ig:/probe" -w /probe ig-probe python q1a_spotify_headless.py --channel chromium --tag docker_linux
```
Before any Spotify run: check `scan_state.json` in the `aumradar` bucket (`is_running` must be false).
Do not run two probes at the same time: concurrent runs slowed pages and produced false timeouts in this round.
