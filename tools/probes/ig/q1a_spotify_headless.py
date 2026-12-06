"""Question 1a: artist social links from Spotify with a headless Chrome, About area only.

Run: python q1a_spotify_headless.py [--channel chrome|chromium] [--limit N] [--tag NAME]
Opens each artist page anonymously (no account), scrolls to the About card, clicks it, reads links
inside the dialog only (never the page footer, which holds Spotify's own Instagram).
"""
import argparse
import json
import os
import time

from playwright.sync_api import sync_playwright

from common import RESULTS, OUT, handle_from_url, load_truth, norm, summarize

JS_LINKS = """() => {
  const ds = Array.from(document.querySelectorAll('dialog')).filter(d => /Monthly Listeners|Followers/i.test(d.innerText));
  if (!ds.length) return null;
  const out = [];
  ds.forEach(d => d.querySelectorAll('a[href]').forEach(a => out.push({href: a.href})));
  return out;
}"""


def probe_artist(browser, uri):
    t0 = time.time()
    url = "https://open.spotify.com/artist/" + uri.split(":")[-1]
    ctx = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    res = {"url": url, "status": "ok", "links": [], "handle": None}
    try:
        page.goto(url, wait_until="commit", timeout=60000)
        page.wait_for_selector('[data-testid=entityTitle]', timeout=60000)
        about = None
        for _ in range(25):
            page.mouse.move(700, 500)
            page.mouse.wheel(0, 1500)
            page.wait_for_timeout(500)
            loc = page.locator("h2", has_text="About")
            if loc.count():
                about = loc.first
                break
        if about is None:
            res["status"] = "no_about_section"
        else:
            about.scroll_into_view_if_needed()
            page.wait_for_timeout(500)
            btn = about.locator("xpath=following-sibling::*//button").first
            btn.click(timeout=8000)
            page.wait_for_selector("dialog[open]", timeout=8000)
            page.wait_for_timeout(600)
            links = page.evaluate(JS_LINKS)
            if links is None:
                res["status"] = "no_about_dialog"
                links = []
            res["links"] = [l["href"] for l in links]
            for l in links:
                h = handle_from_url(l["href"])
                if h:
                    res["handle"] = h
                    break
    except Exception as e:  # keep going, record what broke
        res["status"] = "error: " + type(e).__name__ + " " + str(e).splitlines()[0][:120]
    finally:
        ctx.close()
    res["seconds"] = round(time.time() - t0, 2)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", default="chrome", help="chrome (installed Chrome) or chromium (playwright build)")
    ap.add_argument("--limit", type=int, default=30)
    ap.add_argument("--tag", default="host")
    ap.add_argument("--names", help="only these artists, separated by |")
    ap.add_argument("--pause", type=float, default=0, help="seconds to wait between artists")
    a = ap.parse_args()
    truth = load_truth()[: a.limit]
    if a.names:
        truth = [t for t in load_truth() if t["name"] in a.names.split("|")]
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
        for t in truth:
            r = probe_artist(browser, t["uri"])
            r["name"] = t["name"]
            r["handle_true"] = t["handle_true"]
            if r["status"] != "ok":
                r["verdict"] = "error"
            elif r["handle"] is None:
                r["verdict"] = "empty"
            elif norm(r["handle"]) == norm(t["handle_true"]):
                r["verdict"] = "correct"
            else:
                r["verdict"] = "wrong"
            rows.append(r)
            time.sleep(a.pause)
            print(r["name"], r["handle"], r["verdict"], r["status"], r["seconds"], flush=True)
        browser.close()
    out = {"probe": "q1a", "tag": a.tag, "summary": summarize(rows), "rows": [
        {k: r[k] for k in ("name", "handle_true", "handle", "verdict", "status", "seconds", "links")} for r in rows]}
    (RESULTS / ("q1a_%s.json" % a.tag)).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["summary"]))


if __name__ == "__main__":
    main()
