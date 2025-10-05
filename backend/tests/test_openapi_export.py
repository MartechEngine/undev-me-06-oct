import json
from pathlib import Path
from app.tools.export_openapi import main as export_openapi_main


def test_openapi_artifacts_exist_and_valid():
    # Proactively (re)export artifacts to ensure presence during test run
    dest = export_openapi_main()

    # Prefer the destination returned by exporter, falling back to common locations
    docs_dir = None
    tried = []
    if dest and (dest / "openapi.json").exists():
        docs_dir = dest
    else:
        # Locate docs directory robustly across environments (container vs host)
        here = Path(__file__).resolve()
        parents = list(here.parents)
        candidate_bases = parents + [Path.cwd(), Path("/")]
        for base in candidate_bases:
            cand = base / "docs"
            tried.append(str(cand))
            if (cand / "openapi.json").exists():
                docs_dir = cand
                break
    assert docs_dir is not None, f"Could not find docs/openapi.json in any of: {[str(dest)] + tried if dest else tried}"

    # JSON must always exist (exported regardless of PyYAML availability)
    json_path = docs_dir / "openapi.json"
    assert json_path.exists(), f"Missing {json_path} (ensure exporter writes to a writable path)"

    data = json.loads(json_path.read_text(encoding="utf-8"))
    # Minimal shape checks
    assert isinstance(data, dict)
    assert "openapi" in data
    assert "paths" in data
    assert "info" in data and isinstance(data["info"], dict)

    # YAML is best-effort
    yaml_path = docs_dir / "openapi.yaml"
    if yaml_path.exists():
        # Basic sanity: file is non-empty
        assert yaml_path.stat().st_size > 0
