"""Art pass, step 1: lighting and atmosphere of L_OpenWorld (sun, sky light, fog, clouds, post-process).

Idempotent: it only sets properties on the level's existing light actors, and creates the post-process volume
(label `Art_PostProcess`, outliner folder `Art`) the first time. Re-run after changing a value below.
Why these values: a warm sun about 38 deg above the horizon gives long shadows that show the shape of every hill at
speed; light distance fog separates near hills from far ones, so height and distance read at a glance.
"""
import json
import ue
from ue import must

SUN_PITCH_DEG, SUN_YAW_DEG = -38.0, 125.0           # elevation 38 deg; light travels north-west (lights the course's faces)
SUN_LUX, SUN_COLOR = 9.0, {"r": 1.0, "g": 0.93, "b": 0.82, "a": 1.0}     # warm late-morning sun
SKY_LIGHT_INTENSITY = 1.15                          # fill light in the shadows (a bit above 1: stylized, never black)
FOG = {"FogDensity": 0.0025, "FogHeightFalloff": 0.12, "StartDistance": 12000.0,
       "FogInscatteringLuminance": {"r": 0.6, "g": 0.72, "b": 0.88, "a": 1.0}}   # thin blue haze, thicker in valleys
POST = {                                            # stylized grade: a bit more saturation / contrast, soft bloom
    "bOverride_BloomIntensity": True, "BloomIntensity": 0.55,
    "bOverride_VignetteIntensity": True, "VignetteIntensity": 0.25,
    "bOverride_WhiteTemp": True, "WhiteTemp": 6100.0,
    "bOverride_ColorSaturation": True, "ColorSaturation": {"x": 1.05, "y": 1.05, "z": 1.05, "w": 1.0},
    "bOverride_ColorContrast": True, "ColorContrast": {"x": 1.06, "y": 1.06, "z": 1.06, "w": 1.0},
    "bOverride_AutoExposureSpeedUp": True, "AutoExposureSpeedUp": 1.5,       # slower adaptation: no flicker at speed
    "bOverride_AutoExposureSpeedDown": True, "AutoExposureSpeedDown": 1.0,
    "bOverride_AutoExposureBias": True, "AutoExposureBias": 0.3,
}


def actor(prefix):
    for a in must(ue.call("Scene", "find_actors", {"name": "", "tag": "", "collision_channels": []}), "actors", show=0):
        if a["refPath"].split(".")[-1].startswith(prefix):
            return a
    return None


def component(a, name_prefix):
    for c in must(ue.call("Actor", "get_components", {"actor": a}), "comps", show=0):
        if c["refPath"].split(".")[-1].startswith(name_prefix):
            return c


def setp(obj, values, what):
    must(ue.call("Obj", "set_properties", {"instance": obj, "values": json.dumps(values)}), what, show=0)


sun = actor("DirectionalLight")
must(ue.call("Actor", "set_actor_transform", {"actor": sun, "xform": {"location": {"x": 0, "y": 0, "z": 0}, "rotation": {"pitch": SUN_PITCH_DEG, "yaw": SUN_YAW_DEG, "roll": 0}, "scale": {"x": 1, "y": 1, "z": 1}}}), "sun rot", show=0)
setp(component(sun, "LightComponent"), {"Intensity": SUN_LUX, "LightColor": {k: int(v * 255) for k, v in SUN_COLOR.items()},
                                        "bAtmosphereSunLight": True}, "sun")
setp(component(actor("SkyLight"), "SkyLightComponent"), {"Intensity": SKY_LIGHT_INTENSITY, "bRealTimeCapture": True}, "sky light")
setp(component(actor("ExponentialHeightFog"), "HeightFogComponent"), FOG, "fog")

pp = actor("PostProcessVolume")
if pp is None:
    pp = must(ue.call("Scene", "add_to_scene_from_class", {"actor_type": ue.ref("/Script/Engine.PostProcessVolume"), "name": "Art_PostProcess",
              "xform": {"location": {"x": 0, "y": 0, "z": 0}, "rotation": {"pitch": 0, "yaw": 0, "roll": 0}, "scale": {"x": 1, "y": 1, "z": 1}}}), "pp", show=0)
    ue.call("Actor", "set_label", {"actor": pp, "label": "Art_PostProcess"})
    ue.call("Scene", "set_actor_folder", {"actor": pp, "folder_path": "Art"})
setp(pp, {"bUnbound": True, "Settings": POST}, "post-process")
must(ue.call("Asset", "save_assets", {"asset_paths": []}), "save", show=0)
print("lighting set")
