"""Question 2b: is an Instagram handle still active - headless Chrome, not logged in to any account.

Run: python q2b_instagram_headless.py [--channel chrome|chromium] [--tag NAME] [--handles a,b,c]
Same handle set, order and pacing/budget rules as 2a (common.IgBudget). A fresh browser context per handle
(no cookies kept). The page is judged by what a person would see after the page settles:
 profile shown / "isn't available" message / login wall or challenge.
"""
import argparse
import json
import os
import re
import time

from playwright.sync_api import sync_playwright

from common import IgBudget, RESULTS
from ig_set import round_set


def judge(handle, final_url, title, text):
    t = title.lower()
    if "/accounts/login" in final_url or "/challenge" in final_url:
        return "login_or_block"
    if "isn't available" in text or "page not found" in t:
        return "not_exist"
    if ("(@%s)" % handle) in t or ("@%s" % handle) in t:
        return "active"
    return "unclear"


def check(browser, handle):
    t0 = time.time()
    ctx = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    res = {"handle": handle}
    try:
        page.goto("https://www.instagram.com/%s/" % handle, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4000)  # let client-side routing / login redirect settle
        final = page.url
        title = page.title()
        text = page.evaluate("() => document.body ? document.body.innerText.slice(0, 4000) : ''")
        res.update({"final_path": re.sub(r"^https?://[^/]+", "", final)[:80], "title": title[:120],
                    "verdict": judge(handle, final, title, text),
                    "login_form": "log in" in text.lower() and "password" in text.lower()})
    except Exception as e:
        res.update({"verdict": "error", "error": type(e).__name__ + " " + str(e).splitlines()[0][:100]})
    finally:
        ctx.close()
    res["seconds"] = round(time.time() - t0, 2)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", default="chrome")
    ap.add_argument("--tag", default="host")
    ap.add_argument("--handles")
    a = ap.parse_args()
    items = ([{"handle": h, "kind": "adhoc", "expect": None} for h in a.handles.split(",")]
             if a.handles else round_set())
    budget = IgBudget()
    rows, first_block = [], None
    with sync_playwright() as p:
        kw = {"headless": True}
        if a.channel == "chrome":
            kw["channel"] = "chrome"
        else:
            kw["args"] = ["--no-sandbox"]
            if os.environ.get("CHROMIUM_PATH"):
                kw["executable_path"] = os.environ["CHROMIUM_PATH"]
        browser = p.chromium.launch(**kw)
        for it in items:
            n = budget.take()
            r = check(browser, it["handle"])
            if r["verdict"] == "login_or_block" and first_block is None:
                first_block = n
            rows.append({"request_no_in_round": n, **it, **r})
            print(n, it["kind"], it["handle"], r["verdict"], r.get("title", "")[:50], flush=True)
        browser.close()
    out = {"probe": "q2b", "tag": a.tag, "first_block_at_round_request": first_block, "rows": rows}
    (RESULTS / ("q2b_%s.json" % a.tag)).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
