"""Read the Landscape panel through the Slate inspector.  python landscape_ui.py [click <ref> ...]"""
import sys, time, slate

for ref in sys.argv[2:] if len(sys.argv) > 1 and sys.argv[1] == "click" else []:
    print("click", ref, slate.call("Click", {"ref": ref}))
    time.sleep(1.0)

lines = slate.snapshot("w1", 80).splitlines()
print("tools:", [l.strip()[:60] for l in lines if 'checkbox "' in l and any(k in l for k in ('"New"', '"Import"', '"Select"'))])
start = next((i for i, l in enumerate(lines) if "[ref=sc1]" in l), 0)
keep = ('text "', 'button "', 'checkbox', 'editabletext', 'textbox', 'combobox "', 'spinbox', 'slider')
for l in lines[start:start + 160]:
    if any(k in l.lower() for k in keep):
        print(l[:170])
