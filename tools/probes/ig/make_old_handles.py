"""Builds old_handles.json: up to 10 handles that an artist replaced (from the 'Changed handles' sheet).
Reads the owner's Excel read-only from the main checkout; writes only handle + artist name."""
import json, re, sys
import openpyxl

SRC = r"C:\Aum_AntiGravity\docs\Aum Artist IG - extracted (1).xlsx"
wb = openpyxl.load_workbook(SRC, read_only=True)
rows = list(wb["Changed handles"].iter_rows(values_only=True))[1:]
out = []
for name, hist, cur, *_ in rows:
    cur = (cur or "").lstrip("@").lower()
    hs = [h.lower() for h in re.findall(r"@([A-Za-z0-9._]+)\s*\(#", hist or "")]
    old = [h for h in hs if h != cur and not h.startswith("-")]
    if old:
        out.append({"name": name, "old_handle": old[0], "current_handle": cur})
    if len(out) == 10:
        break
json.dump(out, open("old_handles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out)); [print(o) for o in out]
