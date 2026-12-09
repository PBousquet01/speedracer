"""Save an image of the whole editor window.  python capture_editor.py <out.png>"""
import base64, json, sys, ue
text, err = ue.call("Editor", "CaptureEditorImage", {})
if err:
    print(text[:300]); sys.exit(1)
def find_b64(o):
    if isinstance(o, str) and len(o) > 1000: return o
    if isinstance(o, dict):
        for v in o.values():
            r = find_b64(v)
            if r: return r
    if isinstance(o, list):
        for v in o:
            r = find_b64(v)
            if r: return r
b64 = find_b64(json.loads(text))
if "," in b64[:100]: b64 = b64.split(",", 1)[1]
open(sys.argv[1], "wb").write(base64.b64decode(b64))
print("saved", sys.argv[1])
