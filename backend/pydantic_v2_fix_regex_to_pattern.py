#!/usr/bin/env python3
import re
from pathlib import Path

ROOT = Path(__file__).parent
APP = ROOT / "app"

# Only touch Python files in our app directory
files = list(APP.rglob("*.py"))

pattern_changes = 0
files_changed = 0

field_query_regex = re.compile(r"\b(regex=)")

for fp in files:
    text = fp.read_text(encoding="utf-8")
    # Heuristic: only modify lines that mention Field( or Query(
    if "Field(" not in text and "Query(" not in text:
        continue
    new_text, n = field_query_regex.subn("pattern=", text)
    if n > 0:
        fp.write_text(new_text, encoding="utf-8")
        pattern_changes += n
        files_changed += 1
        print(f"Updated {fp} ({n} changes)")

print(f"Done. Files changed: {files_changed}, total replacements: {pattern_changes}")
