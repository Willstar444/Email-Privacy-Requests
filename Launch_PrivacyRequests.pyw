# Starts the newest PrivacyRequests_v* folder next to this file.
import re, runpy, sys, os
from pathlib import Path
here = Path(__file__).resolve().parent
found = []
for p in here.glob("PrivacyRequests_v*"):
    m = re.fullmatch(r"PrivacyRequests_v(\d+(?:\.\d+)*)", p.name)
    if m and (p / "app.pyw").exists():
        found.append((tuple(int(x) for x in m.group(1).split(".")), p))
if found:
    app = max(found)[1]
    os.chdir(app)
    sys.path.insert(0, str(app))
    runpy.run_path(str(app / "app.pyw"), run_name="__main__")
