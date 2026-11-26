"""Delete the bogus BPI asset; probe component-bound event + overlap pins."""
import json, ue
from ue import must, ref
print(ue.call("Asset", "delete", {"path": "/Game/Game/Core/BPI_Launchable"}))
S = must(ue.call("BP", "create", {"folder_path": "/Game/Game/World", "asset_name": "BP_Spring", "asset_type": ref("/Script/Engine.Actor")}), "BP_Spring")
print(ue.call("BP", "list_component_events", {"component": ref("/Script/Engine.BoxComponent")})[0][:300])
