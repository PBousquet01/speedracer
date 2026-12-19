"""Task C10 (loops): on steep ground the stick is ignored, the runner rides on its momentum.

- AC_SurfaceAlignment.IsOnSteepSurface -> bSteep: on the ground, and gravity (which this component points into the
  floor) is tilted more than SteepSurfaceAngle from world-down. Same angle as the "too slow → fall off" rule.
- BP_RunnerCharacter overrides the template's Move: on steep ground it does nothing; elsewhere it does what the template
  does (stick → AddMovementInput along the camera's yaw). Why: the template turns the stick into a world-horizontal
  direction, which on a wall or a ceiling pulls the runner off the surface (measured on the corkscrew: it flies 70 m up).

Run from tools/ue_mcp:  python build_steep_input.py      (safe to re-run)
"""
import ue, dsl
import racekit as K
from ue import must, ref

SURF = "/Game/Game/Movement/AC_SurfaceAlignment.AC_SurfaceAlignment"
RUNNER = "/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter"
G = RUNNER + ":EventGraph"

# gravity.z > -cos(angle)  ⇔  the floor is tilted more than the angle (gravity = -floor normal on the ground)
IS_STEEP = '''
(fn IsOnSteepSurface ()
  (bind cmc (Variables|Surface|GetCharacterMovement))
  (bind grounded (Movement|IsMovingonGround :self cmc))
  (bind tilt (Math|Trig|Cos(Degrees) (Class|PDASurfaceAlignmentProfile|GetSteepSurfaceAngle (Variables|Surface|GetSurfaceProfile))))
  (bind steep (> (.z (Pawn|Components|CharacterMovement|GetGravityDirection :self cmc)) (- 0.0 tilt)))
  (return (and grounded steep)))
'''

# The MCP tools can't place a Parent call in an event-shaped override, so the non-steep branch repeats the
# template's two AddMovementInput calls (camera yaw forward/right). The DSL can't name the event's "X Axis" /
# "Y Axis" pins (spaces), so ScaleValue gets placeholders 1.0 (right) / 2.0 (forward), wired by wire_axes().
MOVE = '''
(event EventMove
  (bind surface (Utilities|Casting|CastToAC_SurfaceAlignment
                  :Object (Actor|GetComponentbyClass :self self :ComponentClass "/Game/Game/Movement/AC_SurfaceAlignment.AC_SurfaceAlignment_C"))
    (:then
      (if (not (Class|ACSurfaceAlignment|IsonSteepSurface :self surface))
        (Pawn|Input|AddMovementInput :WorldDirection (Math|Vector|GetRightVector (Pawn|GetControlRotation :self (Pawn|GetController))) :ScaleValue 1.0)
        (Pawn|Input|AddMovementInput :WorldDirection (Math|Vector|GetForwardVector (Pawn|GetControlRotation :self (Pawn|GetController))) :ScaleValue 2.0)))
    (:CastFailed)))
'''


def remove_events(type_id):
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(G), "title": ""}), "nodes", show=0)
    for i in must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0):
        if i.get("type_id") == type_id:
            for n in must(ue.call("BP", "get_connected_subgraph", {"node": i["node"]}), "sub", show=0):
                ue.call("BP", "delete_node", {"node": n.get("node", n)})


def wire_axes():
    """Connect Event Move's X Axis / Y Axis outputs to the AddMovementInput placeholders 1.0 / 2.0."""
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(G), "title": ""}), "nodes", show=0)
    infos = must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0)
    event = [i for i in infos if i.get("type_id") == "AddEvent|EventMove"][0]
    for i in infos:
        if i.get("type_id") != "Pawn|Input|AddMovementInput":
            continue
        scale = [p for p in i["input_pins"] if p["name"] == "ScaleValue"][0]
        axis = {"1.0": "X Axis", "2.0": "Y Axis"}.get(scale["value"])
        if axis and not scale["connected_pins"]:
            must(ue.call("BP", "connect_pins", {"output_pin": K.pin_id(event, axis, True), "input_pin": scale["pin_id"]}), axis, show=0)


def main():
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save before", show=0)
    surf = ref(SURF)
    K.add_function(surf, SURF, "IsOnSteepSurface", (), (("bSteep", "bool"),))
    ue.call("BP", "compile_blueprint", {"blueprint": surf})
    dsl.write(SURF + ":IsOnSteepSurface", IS_STEEP)
    K.arrange(SURF + ":IsOnSteepSurface")
    K.compile_bp(surf, "AC_SurfaceAlignment")
    remove_events("AddEvent|EventMove")
    dsl.write(G, MOVE, clear_first=False)
    wire_axes()
    K.compile_bp(ref(RUNNER), "BP_RunnerCharacter")
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save")


if __name__ == "__main__":
    main()
