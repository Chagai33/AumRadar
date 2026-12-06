"""Replaces replaced-handle strings (from the owner's personal Excel) in the committed result files by old_1..old_10."""
import json
from common import RESULTS, HERE, norm

old = {norm(o["old_handle"]): "old_%d" % (i + 1) for i, o in enumerate(json.loads((HERE / "old_handles.json").read_text(encoding="utf-8")))}
for f in RESULTS.glob("q2*.json"):
    d = json.loads(f.read_text(encoding="utf-8"))
    for r in d["rows"]:
        if r.get("kind") == "old_replaced":
            r["handle"] = old.get(norm(r["handle"]), r["handle"])
            r["final_path"] = r.get("final_path", "")[:0] + "<login redirect>" if "login" in r.get("final_path", "") else r.get("final_path", "")
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("sanitized", f.name)
