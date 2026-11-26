"""Debug toggle: python debug_surface_log.py on|off - per-frame log (speed, gravity, location, on ground) from AC_SurfaceAlignment tick."""
import sys, ue, dsl
from ue import must, ref
P = "/Game/Game/Movement/AC_SurfaceAlignment.AC_SurfaceAlignment"
G = P + ":EventGraph"
DEBUG = sys.argv[1] == "on"

# remove the current Tick chain (keep BeginPlay chain)
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(G), "title": ""}), "nodes", show=0)
infos = must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0)
tick = [i for i in infos if "EventTick" in i.get("type_id", "")]
if tick:
    sub = must(ue.call("BP", "get_connected_subgraph", {"node": tick[0]["node"]}), "sub", show=0)
    for n in sub:
        node = n["node"] if isinstance(n, dict) and "node" in n else n
        ue.call("BP", "delete_node", {"node": node})

body = "(CallFunction|UpdateGravityDirection :DeltaSeconds DeltaSeconds)"
if DEBUG:
    body += r'''
  (bind move (Variables|Surface|GetCharacterMovement))
  (Development|PrintString :InString (Utilities|String|BuildString(Float) :AppendTo "" :Prefix "DBG speed=" :InDouble (Math|Vector|VectorLength (Class|MovementComponent|GetVelocity :self move)) :Suffix "") :bPrintToScreen false)
  (Development|PrintString :InString (Utilities|String|BuildString(Vector) :AppendTo "" :Prefix "DBG grav=" :InVector (Pawn|Components|CharacterMovement|GetGravityDirection :self move) :Suffix "") :bPrintToScreen false)
  (Development|PrintString :InString (Utilities|String|BuildString(Vector) :AppendTo "" :Prefix "DBG loc=" :InVector (Transformation|GetActorLocation :self (Components|GetOwner)) :Suffix "") :bPrintToScreen false)
  (Development|PrintString :InString (Utilities|String|BuildString(Boolean) :AppendTo "" :Prefix "DBG ground=" :InBool (Movement|IsMovingonGround :self move) :Suffix "") :bPrintToScreen false)'''
dsl.write(G, "(event EventTick (DeltaSeconds)\n  " + body + ")", clear_first=False)
nodes = must(ue.call("BP", "find_nodes", {"graph": ref(G), "title": ""}), "nodes", show=0)
must(ue.call("BP", "arrange_nodes", {"nodes": nodes}), "arrange", show=0)
must(ue.call("BP", "compile_blueprint", {"blueprint": ref(P), "warnings_as_errors": not DEBUG}), "compile")


