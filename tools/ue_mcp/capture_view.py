"""Save a viewport capture to a PNG.  python capture_view.py <out.png> [x y z pitch yaw]
Without a pose: the current editor camera."""
import base64, json, sys, ue
out = sys.argv[1]
args = {"annotations": {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0, "maxLabelDistance": 0,
                        "classFilter": {"refPath": "/Script/Engine.Actor"}, "maxLabels": 0}, "bShowUI": False}
cam = json.loads(ue.call("Editor", "GetCameraTransform", {})[0])["returnValue"]
args["captureTransform"] = cam
if len(sys.argv) > 2:
    x, y, z, pitch, yaw = map(float, sys.argv[2:7])
    args["captureTransform"] = {"location": {"x": x, "y": y, "z": z}, "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0},
                                "scale": {"x": 1, "y": 1, "z": 1}}
text, err = ue.call("Editor", "CaptureViewport", args)
if err:
    print(text[:400]); sys.exit(1)
data = json.loads(text)
def find_b64(o):
    if isinstance(o, str) and len(o) > 1000:
        return o
    if isinstance(o, dict):
        for v in o.values():
            r = find_b64(v)
            if r: return r
    if isinstance(o, list):
        for v in o:
            r = find_b64(v)
            if r: return r
b64 = find_b64(data)
if not b64:
    print("no image in result:", text[:400]); sys.exit(1)
if "," in b64[:100]:
    b64 = b64.split(",", 1)[1]
open(out, "wb").write(base64.b64decode(b64))
print("saved", out)

