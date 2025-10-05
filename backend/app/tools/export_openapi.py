from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Tuple

import yaml
from fastapi import FastAPI

from app.main import app


def export_openapi(app: FastAPI, output_dir: Path) -> Tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    schema = app.openapi()

    json_path = output_dir / "openapi.json"
    yaml_path = output_dir / "openapi.yaml"

    json_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    with yaml_path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(schema, handle, sort_keys=False)

    return json_path, yaml_path


def _ensure_writable(directory: Path) -> bool:
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return os.access(directory, os.W_OK)
    except (OSError, PermissionError):
        return False


def resolve_output_dir() -> Path:
    primary = Path(__file__).resolve().parents[2] / "docs"
    if _ensure_writable(primary):
        return primary

    fallback = Path("/tmp/docs")
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def main() -> int:
    output_dir = resolve_output_dir()
    json_path, yaml_path = export_openapi(app, output_dir)
    print(f"OpenAPI schema written to {json_path}")
    print(f"OpenAPI schema written to {yaml_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
