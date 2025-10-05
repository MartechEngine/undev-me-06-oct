#!/usr/bin/env python3
"""
Module import smoke test for the backend app.

- Discovers endpoint, schema, and service modules and attempts to import them.
- Reports all import errors without stopping at the first one.
- Useful to quickly identify missing modules, bad imports, or syntax errors.

Run inside the backend container:
    python dev_tools/smoke_imports.py
"""
import sys
import traceback
from pathlib import Path
import importlib

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"

# Make sure the Python path contains the project root so that 'app' can be imported
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

def to_module(path: Path, prefix: str) -> str:
    rel = path.relative_to(APP)
    parts = rel.with_suffix("").parts
    return prefix + "." + ".".join(parts)

categories = [
    (APP / "api" / "v1" / "endpoints", "app"),
    (APP / "schemas", "app"),
    (APP / "services", "app"),
]

errors = []
imported = []

for base, prefix in categories:
    if not base.exists():
        continue
    for f in sorted(base.rglob("*.py")):
        # Skip __init__.py
        if f.name == "__init__.py":
            continue
        mod = to_module(f, prefix)
        # Convert path like app/api/v1/endpoints/x.py -> app.api.v1.endpoints.x
        mod = mod.replace("/", ".").replace("\\", ".")
        try:
            importlib.import_module(mod)
            imported.append(mod)
        except Exception as e:
            tb = traceback.format_exc()
            errors.append((mod, str(e), tb))

print(f"Imported modules: {len(imported)}")
print(f"Errors: {len(errors)}\n")
for i, (mod, err, tb) in enumerate(errors, 1):
    print(f"[{i}] {mod}")
    print(f"Error: {err}")
    print(tb)
    print("-" * 80)

# Non-zero exit if errors present
sys.exit(1 if errors else 0)
