"""Shared helpers for the ig-probe measurements. No secrets, no tokens are written anywhere."""
import json
import re
import time
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "out"          # raw per-run output, ignored by git
RESULTS = HERE / "results"  # small per-run summaries, committed
OUT.mkdir(exist_ok=True)
RESULTS.mkdir(exist_ok=True)

IG_LEDGER = OUT / "ig_request_ledger.json"
IG_MAX_REQUESTS = 100      # round limit, from the prompt
IG_MIN_GAP_SECONDS = 5.0   # round limit, from the prompt


def load_truth():
    return json.loads((HERE / "ground_truth_339.json").read_text(encoding="utf-8"))


def handle_from_url(url):
    """https://instagram.com/Foo.Bar/?x=1 -> foo.bar  (None if not a profile link)."""
    m = re.search(r"instagram\.com/([^/?#\s]+)", url or "", re.I)
    if not m:
        return None
    h = m.group(1).lower()
    return h if h not in ("p", "reel", "explore", "accounts") else None


def norm(handle):
    return (handle or "").lstrip("@").strip().lower()


class IgBudget:
    """Counts every Instagram page request across all runs of the round and enforces the pacing."""

    def __init__(self):
        self.state = {"count": 0, "last": 0.0}
        if IG_LEDGER.exists():
            self.state = json.loads(IG_LEDGER.read_text())

    def take(self, n=1):
        if self.state["count"] + n > IG_MAX_REQUESTS:
            raise SystemExit("Instagram request budget (%d) exhausted" % IG_MAX_REQUESTS)
        wait = IG_MIN_GAP_SECONDS - (time.time() - self.state["last"])
        if wait > 0:
            time.sleep(wait)
        self.state["count"] += n
        self.state["last"] = time.time()
        IG_LEDGER.write_text(json.dumps(self.state))
        return self.state["count"]


def summarize(rows, key_ok="ok"):
    n = len(rows)
    return {
        "n": n,
        "correct": sum(1 for r in rows if r.get("verdict") == "correct"),
        "wrong": sum(1 for r in rows if r.get("verdict") == "wrong"),
        "empty": sum(1 for r in rows if r.get("verdict") == "empty"),
        "error": sum(1 for r in rows if r.get("verdict") == "error"),
        "spotify_own": sum(1 for r in rows if r.get("handle") == "spotify"),
        "avg_seconds": round(sum(r.get("seconds", 0) for r in rows) / max(n, 1), 2),
    }
