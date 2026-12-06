"""The fixed set of handles checked by 2a and 2b (same set, same order, so the two ways are comparable).
29 unique correct handles of week 339 (Young T and Young T & Bugsey share one), up to 10 replaced handles,
2 random control handles that cannot exist. Order is shuffled with a fixed seed so that a block that starts
mid-run does not hit one class only."""
import json
import random

from common import HERE, load_truth, norm


def round_set():
    seen, items = set(), []
    for t in load_truth():
        h = norm(t["handle_true"])
        if h not in seen:
            seen.add(h)
            items.append({"handle": h, "kind": "current_339", "expect": "active"})
    for o in json.loads((HERE / "old_handles.json").read_text(encoding="utf-8")):
        h = norm(o["old_handle"])
        if h not in seen:
            seen.add(h)
            items.append({"handle": h, "kind": "old_replaced", "expect": None})
    rnd = random.Random(339)
    for _ in range(2):
        h = "zq" + "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(18))
        items.append({"handle": h, "kind": "control_random", "expect": "not_exist"})
    random.Random(7).shuffle(items)
    return items
