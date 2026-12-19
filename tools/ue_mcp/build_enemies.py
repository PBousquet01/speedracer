"""Part 4, task B9: optional enemies you defeat by rolling into them (or landing on them), which bounces you up.

Creates (or updates) and wires:
  AC_AttackState (Game/World)  capability component on the runner: "is my owner attacking right now?" (bIsAttacking).
                               BP_Ability_SpinBall switches it on when the roll starts and off when it ends.
                               Enemies read it; they never know the spin ball or the runner class.
  PDA_EnemyConfig (Game/World) + DA_Enemy_Thornbug (Game/Data)   bounce speed, stomp margin
  BP_Enemy_Thornbug (Game/World)  child of BP_HazardBase: a thorny beetle patrolling across the lane
                                  (InterpToMovement). Overrides BP_HazardBase.TryDefeat (built by build_hazards.py): a rolling or stomping Character defeats it
                                  (bounced up, the bug disappears); anyone else gets the normal hit.
  MI_Enemy_Shell / MI_Enemy_Eye (Game/Art/Materials)   instances of M_Prop
  BP_RunnerCharacter gets an AttackState component.

Run from tools/ue_mcp, after build_hazards.py:   python build_enemies.py   then   python build_course.py --enemies-only
Safe to re-run. To change a function's inputs/outputs, delete that Blueprint first.
"""
import json
import ue, dsl
import racekit as K
import matkit as M
import build_hazards as HZ
from ue import must, ref

WORLD, DATA, CORE, ART = HZ.WORLD, HZ.DATA, HZ.CORE, HZ.ART
ATTACK = f"{WORLD}/AC_AttackState.AC_AttackState"
PDA = f"{WORLD}/PDA_EnemyConfig.PDA_EnemyConfig"
DA = f"{DATA}/DA_Enemy_Thornbug.DA_Enemy_Thornbug"
BUG = f"{WORLD}/BP_Enemy_Thornbug.BP_Enemy_Thornbug"
SPIN = "/Game/Game/Abilities/BP_Ability_SpinBall.BP_Ability_SpinBall"
CHAR = "/Script/Engine.Character"

# Seeds a fresh DA_Enemy_Thornbug only: after the first build, tune in the Data Asset.
ENEMY_DEFAULTS = {"BounceSpeedCmPerSec": 1400.0, "StompHeightCm": 130.0}   # standing runner centre ≈ 96 cm
MATERIALS = {
    "MI_Enemy_Shell": ({"Metallic": 0.3, "Roughness": 0.4, "Glow": 0.3}, {"BaseColor": (0.35, 0.08, 0.5)}),
    "MI_Enemy_Eye": ({"Metallic": 0.0, "Roughness": 0.3, "Glow": 1.0}, {"BaseColor": (1.0, 1.0, 0.9)}),
}
PATROL_LEG_SECONDS = 1.6

A = "Variables|Attack|"
ATTACK_FUNCTIONS = {
    "SetAttacking": ((("bAttacking", "bool"),), (), f'''
(fn SetAttacking (bAttacking)
  ({A}SetIsAttacking bAttacking))
'''),
    "IsAttacking": ((), (("bAttacking", "bool"),), f'''
(fn IsAttacking ()
  (return ({A}GetIsAttacking)))
'''),
}

# The spin ball tells its owner's AC_AttackState (if it has one) that it is attacking or not.
SPIN_SET_ATTACKING = r'''
(fn SetOwnerAttacking (bAttacking)
  (bind state (Utilities|Casting|CastToAC_AttackState
                :Object (Actor|GetComponentbyClass :self (Variables|Ability|GetOwnerCharacter) :ComponentClass "/Game/Game/World/AC_AttackState.AC_AttackState_C"))
    (:then
      (Class|ACAttackState|SetAttacking :self state :bAttacking bAttacking))
    (:CastFailed)))
'''

E = "Variables|Enemy|"
BUG_FUNCTIONS = {
    # Override of BP_HazardBase.TryDefeat: a Character that rolls into the bug or lands on it wins. No params here:
    # an override takes its inputs/outputs from the parent. It replaces the parent on purpose (the parent only says
    # "can't be beaten"), so its Parent call node is not kept.
    "TryDefeat": ((), (), '''
(fn TryDefeat (OtherActor)
  (bind runner (Utilities|Casting|CastToCharacter :Object OtherActor)
    (:then
      (if (CallFunction|IsDefeatedBy :Runner runner)
        (CallFunction|BounceRunner :Runner runner)
        (Actor|DestroyActor :self self)
        (return true)
        (else
          (return false))))
    (:CastFailed
      (return false))))
'''),
    "IsDefeatedBy": ((("Runner", CHAR, "object"),), (("bDefeated", "bool"),), '''
(fn IsDefeatedBy (Runner)
  (bind attacking (CallFunction|IsRunnerAttacking :Runner Runner))
  (bind stomping (CallFunction|IsRunnerStomping :Runner Runner))
  (return (or attacking stomping)))
'''),
    # IsAttacking is bound before (return): a function call written inside (return) gets no exec wire.
    "IsRunnerAttacking": ((("Runner", CHAR, "object"),), (("bAttacking", "bool"),), '''
(fn IsRunnerAttacking (Runner)
  (bind state (Utilities|Casting|CastToAC_AttackState
                :Object (Actor|GetComponentbyClass :self Runner :ComponentClass "/Game/Game/World/AC_AttackState.AC_AttackState_C"))
    (:then
      (bind attacking (Class|ACAttackState|IsAttacking :self state))
      (return attacking))
    (:CastFailed
      (return false))))
'''),
    # Falling, and its centre at least StompHeightCm above the bug's base (higher than a standing runner) = landing on it.
    "IsRunnerStomping": ((("Runner", CHAR, "object"),), (("bStomping", "bool"),), f'''
(fn IsRunnerStomping (Runner)
  (bind falling (< (.z (Transformation|GetVelocity :self Runner)) 0.0))
  (bind above (> (- (.z (Transformation|GetActorLocation :self Runner)) (.z (Transformation|GetActorLocation :self self)))
                 (Class|PDAEnemyConfig|GetStompHeightCm ({E}GetEnemyConfig))))
  (return (and falling above)))
'''),
    # Keep the horizontal speed, replace the vertical speed by the bounce.
    "BounceRunner": ((("Runner", CHAR, "object"),), (), f'''
(fn BounceRunner (Runner)
  (Character|LaunchCharacter :self Runner
    :LaunchVelocity (Math|Vector|MakeVector :X 0.0 :Y 0.0 :Z (Class|PDAEnemyConfig|GetBounceSpeedCmPerSec ({E}GetEnemyConfig)))
    :bXYOverride false :bZOverride true))
'''),
}


def build_attack_state():
    bp = K.create_bp(WORLD, "AC_AttackState", "/Script/Engine.ActorComponent")
    K.add_var(bp, "bIsAttacking", "bool", "Attack")
    for name, (ins, outs, _) in ATTACK_FUNCTIONS.items():
        K.add_function(bp, ATTACK, name, ins, outs)
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    for name, (_, _, code) in ATTACK_FUNCTIONS.items():
        dsl.write(f"{ATTACK}:{name}", code)
    K.compile_bp(bp, "AC_AttackState")


def insert_after_event(graph, event_type, call_type, bool_pin, value):
    """Put a call node right after an event (event -> call -> what the event did before). Skipped if already there."""
    nodes = must(ue.call("BP", "find_nodes", {"graph": ref(graph), "title": ""}), "nodes", show=0)
    infos = must(ue.call("BP", "get_node_infos", {"nodes": nodes}), "infos", show=0)
    ev = next(i for i in infos if i.get("type_id") == event_type)
    then = next(p for p in ev["output_pins"] if p["name"] == "then")
    old_next = then["connected_pins"]
    if any(call_type.split("|")[-1] in K.node_info(pin["node"]).get("type_id", "") for pin in old_next):
        return                                             # already inserted by an earlier run
    call = must(ue.call("BP", "create_node", {"graph": ref(graph), "type_id": call_type, "pos": {"X": 0, "Y": 0}}), "call", show=0)
    call = K.node_info(call["node"] if isinstance(call, dict) and "node" in call else call)
    for pin in old_next:
        ue.call("BP", "break_pins", {"output_pin": then["pin_id"], "input_pin": pin})
        must(ue.call("BP", "connect_pins", {"output_pin": K.pin_id(call, "then", True), "input_pin": pin}), "rewire", show=0)
    must(ue.call("BP", "connect_pins", {"output_pin": then["pin_id"], "input_pin": K.pin_id(call, "execute", False)}), "event -> call", show=0)
    must(ue.call("BP", "set_pin_value", {"pin": K.pin_id(call, bool_pin, False), "value": "true" if value else "false"}), "value", show=0)


def build_spin_ball_link():
    bp = ref(SPIN)
    K.add_function(bp, SPIN, "SetOwnerAttacking", [("bAttacking", "bool")])
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    dsl.write(SPIN + ":SetOwnerAttacking", SPIN_SET_ATTACKING)
    K.arrange(SPIN + ":SetOwnerAttacking")
    graph = SPIN + ":EventGraph"
    insert_after_event(graph, "AddEvent|EventOnActivated", "CallFunction|SetOwnerAttacking", "bAttacking", True)
    insert_after_event(graph, "AddEvent|EventOnEnded", "CallFunction|SetOwnerAttacking", "bAttacking", False)
    K.compile_bp(bp, "BP_Ability_SpinBall")


def build_data():
    for name, (scalars, vectors) in MATERIALS.items():
        M.instance(ART, name, ref(HZ.PROP), scalars, vectors)
    pda = K.create_bp(WORLD, "PDA_EnemyConfig", "/Script/Engine.PrimaryDataAsset")
    K.add_var(pda, "BounceSpeedCmPerSec", "float", "Enemy", editable=True)
    K.add_var(pda, "StompHeightCm", "float", "Enemy", editable=True)
    K.compile_bp(pda, "PDA_EnemyConfig")
    if not K.exists(f"{DATA}/DA_Enemy_Thornbug"):
        must(ue.call("DA", "create", {"folder_path": DATA, "asset_name": "DA_Enemy_Thornbug",
                                      "asset_type": ref(PDA + "_C")}), "DA_Enemy_Thornbug")
        must(ue.call("Obj", "set_properties", {"instance": ref(DA), "values": json.dumps(ENEMY_DEFAULTS)}), "DA values")


def build_bug():
    bp = K.create_bp(WORLD, "BP_Enemy_Thornbug", HZ.BASE + "_C")
    sm, hits, look = "/Script/Engine.StaticMeshComponent", HZ.HITS, HZ.NO_COLLISION
    K.component(bp, BUG, sm, "Body", HZ.mesh(HZ.SPHERE, "MI_Enemy_Shell", (0, 0, 40), (1.4, 1.2, 0.8), hits))
    # Thorns point forward and to both sides (cone tip = its +Z): you can't touch the bug from there unless rolling.
    thorns = {"ThornFront": ((90, 0, 40), {"Pitch": -90, "Yaw": 0, "Roll": 0}),
              "ThornLeft": ((0, -85, 40), {"Pitch": 0, "Yaw": 0, "Roll": 90}),
              "ThornRight": ((0, 85, 40), {"Pitch": 0, "Yaw": 0, "Roll": -90})}
    for name, (loc, rot) in thorns.items():
        K.component(bp, BUG, sm, name, dict(HZ.mesh(HZ.CONE, "MI_Hazard_Spikes", loc, (0.35, 0.35, 0.5), hits), RelativeRotation=rot))
    for name, y in (("EyeLeft", -22), ("EyeRight", 22)):
        K.component(bp, BUG, sm, name, HZ.mesh(HZ.SPHERE, "MI_Enemy_Eye", (55, y, 62), (0.18, 0.18, 0.18), look))
    K.component(bp, BUG, "/Script/Engine.InterpToMovementComponent", "Patrol", {
        "Duration": PATROL_LEG_SECONDS, "BehaviourType": "PingPong", "ControlPoints": [
            {"PositionControlPoint": {"X": 0, "Y": 0, "Z": 0}, "bPositionIsRelative": True},
            {"PositionControlPoint": {"X": 0, "Y": 800, "Z": 0}, "bPositionIsRelative": True}]})
    K.add_obj_var(bp, "EnemyConfig", PDA + "_C", "Enemy")
    for name, (ins, outs, _) in BUG_FUNCTIONS.items():
        K.add_function(bp, BUG, name, ins, outs)
    ue.call("BP", "compile_blueprint", {"blueprint": bp})
    must(ue.call("Obj", "set_properties", {"instance": bp, "values": json.dumps({"EnemyConfig": ref(DA)})}), "EnemyConfig default", show=0)
    for name, (_, _, code) in BUG_FUNCTIONS.items():
        dsl.write(f"{BUG}:{name}", code)
        K.arrange(f"{BUG}:{name}")
    K.compile_bp(bp, "BP_Enemy_Thornbug")


def build_runner():
    bp = ref(HZ.RUNNER)
    K.component(bp, HZ.RUNNER, ATTACK + "_C", "AttackState")
    K.compile_bp(bp, "BP_RunnerCharacter")


if __name__ == "__main__":
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save before", show=0)
    build_attack_state()
    build_spin_ball_link()
    build_data()
    build_bug()
    build_runner()
    must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save after", show=0)
    print("enemies built")
