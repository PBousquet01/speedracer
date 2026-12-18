"""Task A1 check (L_OpenWorld): countdown -> race -> finish line -> results.

Starts Play and checks, without touching the keyboard:
  1. during the countdown the runner is frozen (lifted 2 m, it stays in the air) and CountdownRemaining counts down;
  2. after GO the race is running and the runner moves again (lifted 2 m, it falls);
  3. teleported onto the finish line, the race stops: bIsRaceFinished, a final time, the results screen
     (mouse cursor shown, input mode UI).
Run from tools/ue_mcp: python test_race.py      (L_OpenWorld open, no debug hook needed)
"""
import json, time
import ue
from ue import must, ref

T = "ConfigSettingsToolset.ConfigSettingsToolset"
PERF = {"containerName": "Editor", "categoryName": "General", "sectionName": "EditorPerformanceSettings"}


def props(o, names):
    return json.loads(json.loads(ue.call("Obj", "get_properties", {"instance": o, "properties": names})[0])["returnValue"])


def pie_actor(cls):
    acts = must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [], "actor_type": ref(cls)}), cls, show=0)
    return [a for a in acts if "UEDPIE" in a["refPath"]][0]


def location(actor):
    return json.loads(ue.call("Actor", "get_actor_transform", {"actor": actor})[0])["returnValue"]["location"]


def lift_and_watch(char):
    """Lift the runner 2 m and return how far it fell in 0.4 s (a frozen runner doesn't fall)."""
    l = location(char)
    ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": {**l, "z": l["z"] + 200}}})
    time.sleep(0.4)
    return l["z"] + 200 - location(char)["z"]


def check(label, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {label} {detail}")
    return ok


def main():
    results = []
    if json.loads(ue.call("Editor", "IsPIERunning", {})[0])["returnValue"]:
        ue.call("Editor", "StopPIE", {})
    ue.call("Editor", "StartPIE", {"options": {"WarmupSeconds": 0.5}})
    time.sleep(0.6)
    try:
        race = pie_actor("/Game/Game/Core/BP_RaceGameState.BP_RaceGameState_C")
        char = pie_actor("/Script/Engine.Character")
        pc = pie_actor("/Script/Engine.PlayerController")

        s = props(race, ["CountdownRemaining", "bIsRaceRunning"])
        drop = lift_and_watch(char)
        results.append(check("countdown running, runner frozen", s["CountdownRemaining"] > 0 and not s["bIsRaceRunning"] and drop < 5,
                             f"(remaining {s['CountdownRemaining']}, lifted 2 m: fell {drop:.0f} cm in 0.4 s)"))
        time.sleep(3.6)
        s = props(race, ["CountdownRemaining", "bIsRaceRunning", "RaceStartTimeSeconds"])
        drop = lift_and_watch(char)
        results.append(check("GO: race running, runner free", s["bIsRaceRunning"] and drop > 20,
                             f"(remaining {s['CountdownRemaining']}, lifted 2 m: fell {drop:.0f} cm in 0.4 s, start {s['RaceStartTimeSeconds']:.2f} s)"))

        line = [a for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": [],
                "actor_type": ref("/Game/Game/World/BP_FinishLine.BP_FinishLine_C")}), "line", show=0) if "UEDPIE" in a["refPath"]][0]
        l = json.loads(ue.call("Actor", "get_actor_transform", {"actor": line})[0])["returnValue"]["location"]
        time.sleep(1.0)
        ue.call("Actor", "set_actor_transform", {"actor": char, "xform": {"location": {"x": l["x"], "y": l["y"], "z": l["z"] + 300},
                                                                          "rotation": {"pitch": 0, "yaw": 0, "roll": 0}}})
        time.sleep(1.0)
        s = props(race, ["bIsRaceRunning", "bIsRaceFinished", "FinalTimeSeconds"])
        cursor = props(pc, ["bShowMouseCursor"])["bShowMouseCursor"]
        results.append(check("finish line stops the race", s["bIsRaceFinished"] and not s["bIsRaceRunning"] and s["FinalTimeSeconds"] > 0.5,
                             f"(final time {s['FinalTimeSeconds']:.2f} s)"))
        results.append(check("results screen up (mouse cursor shown)", cursor))
    finally:
        ue.call("Editor", "StopPIE", {})
    print(f"\n{sum(results)}/{len(results)} checks passed")


if __name__ == "__main__":
    throttle = json.loads(json.loads(ue.call(T, "GetSectionPropertyValues", {**PERF, "propertyNames": ["bThrottleCPUWhenNotForeground"]})[0])["returnValue"])["bThrottleCPUWhenNotForeground"]
    ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": False})})
    try:
        main()
    finally:
        ue.call(T, "SetSectionProperties", {**PERF, "propertiesJson": json.dumps({"bThrottleCPUWhenNotForeground": throttle})})
