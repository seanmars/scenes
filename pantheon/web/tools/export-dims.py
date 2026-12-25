# /// script
# requires-python = ">=3.11"
# ///
"""Write the dimensions of scripts/dims.py to src/dims.json, the only source of building sizes for the web tour.

uv run tools/export-dims.py
"""

import json
import runpy
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
names = runpy.run_path(str(WEB.parent / "scripts" / "dims.py"))
sizes = {name: value for name, value in names.items() if name.isupper()}
target = WEB / "src" / "dims.json"
target.write_text(json.dumps(sizes, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")
print(f"{len(sizes)} dimensions -> {target}")
