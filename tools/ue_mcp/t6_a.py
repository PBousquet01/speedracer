"""Probe: can we create a Blueprint Interface and make a Blueprint implement it?"""
import json, ue
from ue import must, ref
must(ue.call("Asset", "create_folder", {"path": "/Game/Game/World"}), "folder")
r = ue.call("BP", "create", {"folder_path": "/Game/Game/Core", "asset_name": "BPI_Launchable", "asset_type": ref("/Script/Engine.Interface")})
print("create BPI:", r)
print(ue.call("Asset", "get_asset_class", {"asset_path": "/Game/Game/Core/BPI_Launchable"})[0] if not r[1] else "")
props = ue.call("Obj", "list_properties", {"instance": ref("/Game/Game/Core/BP_RunnerCharacter.BP_RunnerCharacter")})[0]
print("ImplementedInterfaces" in props, "implementedInterfaces" in props)
