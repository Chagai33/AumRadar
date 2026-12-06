"""Question 2a: is an Instagram handle still active - plain HTTP request to the profile page, no browser, no account.

Run: python q2a_instagram_plain.py [--tag NAME] [--handles a,b,c]   (without --handles: the full round set)
Pacing and total budget are enforced by common.IgBudget (>=5 s between requests, <=100 per round, shared with 2b).
Cookies are not kept between requests (each call is a fresh session).
"""
import argparse
import json
import re
import time

import requests

from common import IgBudget, RESULTS, load_truth, norm
from ig_set import round_set

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/158.0.0.0 Safari/537.36")


def features(handle, status, final_url, text):
    title = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I)
    title = (title.group(1).strip() if title else "")[:120]
    return {
        "status": status,
        "final_path": re.sub(r"^https?://[^/]+", "", final_url)[:80],
        "bytes": len(text),
        "title": title,
        "has_handle_in_title": ("(@%s)" % handle) in title.lower(),
        "not_available_text": "isn't available" in text or "Page Not Found" in title,
        "login_url": "/accounts/login" in final_url,
        "has_profile_json": ('"username":"%s"' % handle) in text.lower(),
    }


def classify(f):
    if f["status"] in (429, 403) or f["login_url"]:
        return "login_or_block"
    if f["status"] == 404 or f["not_available_text"]:
        return "not_exist"
    if f["status"] == 200 and (f["has_handle_in_title"] or f["has_profile_json"]):
        return "active"
    return "unclear"


def fetch(session, handle):
    t = time.time()
    r = session.get("https://www.instagram.com/%s/" % handle, timeout=30, allow_redirects=True,
                    headers={"user-agent": UA, "accept-language": "en-US,en;q=0.9",
                             "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"})
    f = features(handle, r.status_code, r.url, r.text)
    f["seconds"] = round(time.time() - t, 2)
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="host")
    ap.add_argument("--handles")
    a = ap.parse_args()
    items = ([{"handle": h, "kind": "adhoc", "expect": None} for h in a.handles.split(",")]
             if a.handles else round_set())
    budget = IgBudget()
    rows, first_block = [], None
    for it in items:
        n = budget.take()
        f = fetch(requests.Session(), it["handle"])
        v = classify(f)
        if v == "login_or_block" and first_block is None:
            first_block = n
        rows.append({"request_no_in_round": n, **it, **f, "verdict": v})
        print(n, it["kind"], it["handle"], v, f["status"], f["title"][:50], flush=True)
    out = {"probe": "q2a", "tag": a.tag, "first_block_at_round_request": first_block, "rows": rows}
    (RESULTS / ("q2a_%s.json" % a.tag)).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
