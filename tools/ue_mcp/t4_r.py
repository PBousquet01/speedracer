import json, re, time, ue
SL = "SlateInspectorToolset.SlateInspectorToolset"
if not json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 1.0}})
    time.sleep(1.5)
print(ue.call(SL, "Windows", {"action": "list"})[0][:800])
snap = ue.call(SL, "Snapshot", {"ref": "", "maxDepth": 40})[0]
lines = [l for l in snap.replace("\\n", "\n").splitlines() if re.search(r"viewport|PIE|GameLayer|SViewport", l, re.I)]
print(len(snap))
print("\n".join(lines[:30]))

