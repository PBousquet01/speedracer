"""Minimal MCP-over-HTTP client for the local Unreal editor.

CLI:
  python ue.py toolsets                       list toolsets
  python ue.py tools <toolset>                one line per tool
  python ue.py doc <toolset> <tool>           full description + input schema
  python ue.py call <toolset> <tool> [json]   call a tool
Module: import ue; ue.call("editor_toolset.toolsets.asset.AssetTools", "x", {...})
"""
import json, sys, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
URL = "http://127.0.0.1:8000/mcp"
_session = None
_ready = False

SHORT = {
    "Asset": "editor_toolset.toolsets.asset.AssetTools",
    "BP": "editor_toolset.toolsets.blueprint.BlueprintTools",
    "DA": "editor_toolset.toolsets.data_asset.DataAssetTools",
    "Obj": "editor_toolset.toolsets.object.ObjectTools",
    "Scene": "editor_toolset.toolsets.scene.SceneTools",
    "Actor": "editor_toolset.toolsets.actor.ActorTools",
    "Prog": "editor_toolset.toolsets.programmatic.ProgrammaticToolset",
    "Editor": "EditorToolset.EditorAppToolset",
    "Logs": "EditorToolset.LogsToolset",
    "Prim": "editor_toolset.toolsets.primitive.PrimitiveTools",
}


def _post(payload):
    global _session
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if _session:
        headers["Mcp-Session-Id"] = _session
    req = urllib.request.Request(URL, json.dumps(payload).encode(), headers)
    with urllib.request.urlopen(req, timeout=600) as r:
        _session = r.headers.get("Mcp-Session-Id") or _session
        body = r.read().decode("utf-8", "replace")
    if body.lstrip().startswith(("event:", "data:")):
        datas = [l[5:].strip() for l in body.splitlines() if l.startswith("data:")]
        body = datas[-1] if datas else ""
    return json.loads(body) if body.strip() else None


def _init():
    global _ready
    if _ready:
        return
    _post({"jsonrpc": "2.0", "id": 0, "method": "initialize",
           "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                      "clientInfo": {"name": "claude-code-script", "version": "1"}}})
    try:
        _post({"jsonrpc": "2.0", "method": "notifications/initialized"})
    except Exception:
        pass
    _ready = True


def meta(name, args=None):
    """Call a top-level MCP tool; returns (text, is_error)."""
    _init()
    res = _post({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": name, "arguments": args or {}}})
    if "error" in res:
        return json.dumps(res["error"]), True
    out = res["result"]
    text = "\n".join(c.get("text", json.dumps(c)) for c in out.get("content", []))
    return text, bool(out.get("isError"))


def call(toolset, tool, args=None):
    toolset = SHORT.get(toolset, toolset)
    return meta("call_tool", {"toolset_name": toolset, "tool_name": tool, "arguments": args or {}})


def must(res, what, show=300):
    text, err = res
    print(f"[{'FAIL' if err else 'ok'}] {what}: {text[:show]}")
    if err:
        raise SystemExit(1)
    try:
        return json.loads(text).get("returnValue")
    except Exception:
        return text


def ref(path):
    return {"refPath": path}


def describe(toolset):
    toolset = SHORT.get(toolset, toolset)
    text, err = meta("describe_toolset", {"toolset_name": toolset})
    return json.loads(text)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "toolsets":
        print(meta("list_toolsets")[0])
    elif a[0] == "tools":
        for t in describe(a[1])["tools"]:
            print(t["name"].split(".")[-1], "|", t["description"].strip().splitlines()[0][:130])
    elif a[0] == "doc":
        for t in describe(a[1])["tools"]:
            if t["name"].split(".")[-1] == a[2]:
                print(t["description"])
                print(json.dumps(t["inputSchema"], indent=1))
    elif a[0] == "sig":
        tools = describe(a[1])["tools"]
        for name in a[2:]:
            for t in tools:
                if t["name"].split(".")[-1] == name:
                    s = t["inputSchema"]
                    req = set(s.get("required", []))
                    ps = []
                    for k, v in s.get("properties", {}).items():
                        ty = v.get("title") or v.get("type")
                        if "enum" in v:
                            ty = "|".join(map(str, v["enum"]))
                        ps.append(f"{k}{'' if k in req else '?'}:{ty}")
                    desc = t["description"].strip()
                    print(f"## {name}({', '.join(ps)})\n{desc[:900]}\n")
    elif a[0] == "call":
        args = json.loads(a[3]) if len(a) > 3 else {}
        text, err = call(a[1], a[2], args)
        print(text)
        if err:
            print("[isError=True]")
