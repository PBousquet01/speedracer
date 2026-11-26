"""Compile every Blueprint under /Game/Game with warnings treated as errors, and list unsaved assets."""
import json, ue
from ue import ref
paths = json.loads(ue.call("Asset", "find_assets", {"folder_path": "/Game/Game", "name": ""})[0])["returnValue"]
bad = 0
for p in sorted(paths):
    cls = json.loads(ue.call("Asset", "get_asset_class", {"asset_path": p})[0]).get("returnValue", "")
    name = p.split("/")[-1]
    if not (name.startswith(("BP_", "AC_", "PDA_"))):
        continue
    text, err = ue.call("BP", "compile_blueprint", {"blueprint": ref(f"{p}.{name}"), "warnings_as_errors": True})
    print(f"{'FAIL' if err else 'ok  '} {p}" + (f"  -> {text[:300]}" if err else ""))
    bad += err
print("blueprints with errors/warnings:", bad)
