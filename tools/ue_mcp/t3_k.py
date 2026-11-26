import json, ue
from ue import must
T = "ConfigSettingsToolset.ConfigSettingsToolset"
A = {"containerName": "Editor", "categoryName": "General", "sectionName": "EditorPerformanceSettings"}
schema = json.loads(must(ue.call(T, "GetSectionSchema", A), "schema", show=0))
key = next(k for k in schema if "throttle" in k.lower() and "foreground" in k.lower())
print("before", must(ue.call(T, "GetSectionPropertyValues", {**A, "propertyNames": [key]}), "get"))
must(ue.call(T, "SetSectionProperties", {**A, "propertiesJson": json.dumps({key: False})}), "set " + key)
