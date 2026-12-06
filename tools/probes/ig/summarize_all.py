"""Merges the per-run result files in results/ into the numbers used in the round record. Prints plain text.

Run: python summarize_all.py
A Spotify artist counts once: the first run's answer if it did not error, else the rerun's answer.
"""
import json
from collections import Counter

from common import RESULTS


def load(name):
    p = RESULTS / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def merged(first, rerun):
    rows = {r["name"]: r for r in first["rows"]}
    first_errors = sorted(n for n, r in rows.items() if r["verdict"] == "error")
    if rerun:
        for r in rerun["rows"]:
            if rows[r["name"]]["verdict"] == "error":
                rows[r["name"]] = {**r, "from_rerun": True}
    return rows, first_errors


def spotify_table(label, first_name, rerun_name):
    first, rerun = load(first_name), load(rerun_name)
    if not first:
        return
    rows, first_errors = merged(first, rerun)
    c = Counter(r["verdict"] for r in rows.values())
    secs = [r["seconds"] for r in first["rows"] if r["verdict"] != "error"]
    print("\n%s" % label)
    print("  artists:", len(rows), dict(c))
    print("  errors in first run (%d): %s" % (len(first_errors), ", ".join(first_errors)))
    print("  first run: correct/wrong/empty/error =", first["summary"]["correct"], first["summary"]["wrong"],
          first["summary"]["empty"], first["summary"]["error"])
    print("  average seconds per artist (first run, successful ones): %.1f" % (sum(secs) / max(len(secs), 1)))
    print("  spotify-own instagram answers:", sum(1 for r in rows.values() if r.get("handle") == "spotify"))
    for n, r in rows.items():
        if r["verdict"] in ("wrong", "empty", "error"):
            print("   -", r["verdict"], n, "| spotify:", r.get("handle"), "| published:", r["handle_true"])


def ig_table(label, name):
    d = load(name)
    if not d:
        return
    rows = d["rows"]
    print("\n%s" % label)
    print("  requests:", len(rows), " first block at round request no.:", d["first_block_at_round_request"])
    print("  by kind/verdict:", dict(Counter((r["kind"], r["verdict"]) for r in rows)))
    print("  titles:", dict(Counter(r.get("title") for r in rows)))


if __name__ == "__main__":
    spotify_table("1a host headless Chrome (About dialog)", "q1a_host_headless_chrome.json", "q1a_host_headless_chrome_rerun.json")
    spotify_table("1b host browser traffic (queryArtistOverview response)", "q1b_host_observe.json", "q1b_host_observe_rerun.json")
    spotify_table("1a Docker Linux headless Chromium", "q1a_docker_linux.json", "q1a_docker_linux_rerun.json")
    ig_table("2a plain HTTP", "q2a_host_plain_requests.json")
    ig_table("2b headless Chrome", "q2b_host_headless_chrome.json")
