"""Small helpers around the SlateInspector toolset (drive the editor UI).
CLI: python slate.py snap [ref] [depth] [filter-regex]   |   python slate.py click <ref>   |   python slate.py key <key>"""
import json, re, sys, ue
T = "SlateInspectorToolset.SlateInspectorToolset"


def call(tool, args):
    text, err = ue.call(T, tool, args)
    if err:
        raise RuntimeError(text[:500])
    try:
        return json.loads(text)["returnValue"]
    except Exception:
        return text


def snapshot(ref="", depth=60):
    return call("Snapshot", {"ref": ref, "maxDepth": depth})


def find(pattern, ref="", depth=60):
    snap = snapshot(ref, depth)
    snap = snap if isinstance(snap, str) else json.dumps(snap)
    return [l for l in snap.replace("\\n", "\n").splitlines() if re.search(pattern, l, re.I)]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "snap":
        ref = a[1] if len(a) > 1 else ""
        depth = int(a[2]) if len(a) > 2 else 60
        pat = a[3] if len(a) > 3 else "."
        for l in find(pat, ref, depth)[:200]:
            print(l)
    elif a[0] == "observe":
        print(call("Observe", {"ref": a[1], "maxDepth": int(a[2]) if len(a) > 2 else 60}))
    elif a[0] == "click":
        print(call("Click", {"ref": a[1]}))
    elif a[0] == "key":
        print(call("PressKey", {"key": a[1]}))
