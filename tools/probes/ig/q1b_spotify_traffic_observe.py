"""Question 1b (passive observation): the web player's internal artist request, as seen in the browser's own traffic.

Run: python q1b_spotify_traffic_observe.py [--channel chrome|chromium] [--tag NAME] [--limit N]

What it does: opens each artist page in a headless Chrome (anonymous, no account) and only LISTENS to the
requests the page itself makes. It records: the request name (operationName) and query hash, which token
endpoint supplies the anonymous access token, the token's stated lifetime, the names (not values) of the
request headers, and the social links found in the response of queryArtistOverview (externalLinks).
It does NOT send any request of its own to Spotify's internal endpoints and does not save tokens.
Replaying the request without a browser is NOT done here (see the round record).
"""
import argparse
import json
import os
import time
from urllib.parse import urlsplit, parse_qsl

from playwright.sync_api import sync_playwright

from common import RESULTS, handle_from_url, load_truth, norm, summarize


def observe(browser, uri):
    t0 = time.time()
    ctx = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    obs = {"links": None, "token_lifetime_s": None, "token_anonymous": None, "hash": None,
           "header_names": None, "token_url_params": None, "clienttoken_status": None, "status": "ok"}
    t_token = {}
    obs["http"] = {}

    def on_resp(r):
        u = r.url
        for key, frag in (("token", "open.spotify.com/api/token"), ("clienttoken", "clienttoken.spotify.com"),
                          ("pathfinder", "pathfinder/v2/query")):
            if frag in u:
                obs["http"].setdefault(key, []).append(r.status)
                if r.status == 429:
                    obs["retry_after"] = r.headers.get("retry-after")
        try:
            if "open.spotify.com/api/token" in u and r.status == 200 and "t" not in t_token:
                t_token["t"] = time.time()
                j = r.json()
                obs["token_lifetime_s"] = round(j["accessTokenExpirationTimestampMs"] / 1000.0 - t_token["t"])
                obs["token_anonymous"] = j.get("isAnonymous")
                obs["token_url_params"] = sorted(k for k, _ in parse_qsl(urlsplit(u).query))
            elif "clienttoken.spotify.com" in u:
                obs["clienttoken_status"] = r.status
            elif "pathfinder/v2/query" in u:
                post = json.loads(r.request.post_data or "{}")
                if post.get("operationName") == "queryArtistOverview" and obs["links"] is None:
                    obs["hash"] = post["extensions"]["persistedQuery"]["sha256Hash"]
                    obs["header_names"] = sorted(r.request.all_headers().keys())
                    items = r.json()["data"]["artistUnion"]["profile"]["externalLinks"]["items"]
                    obs["links"] = [(i["name"], i["url"]) for i in items]
                    obs["query_seconds"] = round(time.time() - t0, 2)
        except Exception:
            pass

    page.on("response", on_resp)
    try:
        page.goto("https://open.spotify.com/artist/" + uri.split(":")[-1], wait_until="commit", timeout=60000)
        deadline = time.time() + 60
        while time.time() < deadline and obs["links"] is None:
            page.wait_for_timeout(250)
        if obs["links"] is None:
            obs["status"] = "no_queryArtistOverview_in_60s"
    except Exception as e:
        obs["status"] = "error: " + type(e).__name__
    finally:
        ctx.close()
    obs["seconds"] = round(time.time() - t0, 2)
    return obs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", default="chrome")
    ap.add_argument("--tag", default="host")
    ap.add_argument("--names", help="only these artists, separated by |")
    ap.add_argument("--pause", type=float, default=0, help="seconds to wait between artists")
    ap.add_argument("--limit", type=int, default=30)
    a = ap.parse_args()
    rows = []
    with sync_playwright() as p:
        kw = {"headless": True}
        if a.channel == "chrome":
            kw["channel"] = "chrome"
        else:
            kw["args"] = ["--no-sandbox"]
            if os.environ.get("CHROMIUM_PATH"):
                kw["executable_path"] = os.environ["CHROMIUM_PATH"]
        browser = p.chromium.launch(**kw)
        sel = [t for t in load_truth() if t["name"] in a.names.split("|")] if a.names else load_truth()[: a.limit]
        for t in sel:
            o = observe(browser, t["uri"])
            handle = None
            for n, u in (o["links"] or []):
                if n.upper() == "INSTAGRAM":
                    handle = handle_from_url(u)
                    break
            if o["links"] is None:
                v = "error"
            elif handle is None:
                v = "empty"
            elif norm(handle) == norm(t["handle_true"]):
                v = "correct"
            else:
                v = "wrong"
            rows.append({"name": t["name"], "handle_true": t["handle_true"], "handle": handle, "verdict": v, **o})
            print(t["name"], handle, v, o["status"], o["seconds"], flush=True)
            time.sleep(a.pause)
        browser.close()
    ok = [r for r in rows if r["links"] is not None]
    summary = {
        **summarize(rows),
        "hashes_seen": sorted({r["hash"] for r in ok if r["hash"]}),
        "token_lifetime_s_stated": sorted({r["token_lifetime_s"] for r in rows if r["token_lifetime_s"]})[:3],
        "token_anonymous_all": all(r["token_anonymous"] for r in rows if r["token_anonymous"] is not None),
        "token_url_params": rows[0]["token_url_params"] if rows else None,
        "header_names": ok[0]["header_names"] if ok else None,
        "http_status_counts": {k: dict(__import__("collections").Counter(s for r in rows for s in r["http"].get(k, []))) for k in ("token", "clienttoken", "pathfinder")},
        "link_kinds_seen": sorted({n for r in ok for n, _ in r["links"]}),
    }
    out = {"probe": "q1b_observe", "tag": a.tag, "summary": summary, "rows": [
        {k: r[k] for k in ("name", "handle_true", "handle", "verdict", "status", "seconds", "links", "http")} for r in rows]}
    (RESULTS / ("q1b_%s.json" % a.tag)).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
