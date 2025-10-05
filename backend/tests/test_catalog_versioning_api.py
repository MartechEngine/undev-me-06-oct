from __future__ import annotations

import os
import tempfile
import textwrap
from typing import Generator

import pytest
from starlette.testclient import TestClient

from app.main import app
from app.core.config import settings
from app.core.dependencies import get_db, get_current_user


class _DummyUser:
    id = 1


def _override_get_db() -> Generator[object, None, None]:
    class _DummyDb:
        pass
    yield _DummyDb()


def _override_get_current_user() -> _DummyUser:
    return _DummyUser()


@pytest.fixture(autouse=True)
def _setup_overrides():
    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_get_current_user
    yield
    app.dependency_overrides.clear()


def test_catalog_active_and_switch(tmp_path: "os.PathLike[str]"):
    # Ensure DEV mode for activation
    settings.DEV_MODE = True

    client = TestClient(app)

    # 1) Active info should exist
    r = client.get("/api/v1/catalogs/active")
    assert r.status_code == 200
    data = r.json()
    assert "scoring_version" in data

    # 2) Create a temporary YAML catalog and activate it
    yaml_text = textwrap.dedent(
        """
        version: "1.0"
        scoring_version: "scoring_vX"
        pillars:
          technical:
            weight: 0.5
            rules:
              sample_rule:
                name: "Sample Rule"
                weight: 1.0
                enabled: true
        """
    )
    tmp_yaml = tmp_path / "alt_rules.yaml"
    tmp_yaml.write_text(yaml_text, encoding="utf-8")

    r2 = client.post("/api/v1/catalogs/active", json={"config_path": str(tmp_yaml)})
    assert r2.status_code == 200
    data2 = r2.json()
    assert data2.get("scoring_version") == "scoring_vX"

    # 3) Weights endpoint reflects the active catalog
    r3 = client.get("/api/v1/catalogs/weights")
    assert r3.status_code == 200
    payload = r3.json()
    assert "pillar_weights" in payload
    assert "technical" in payload["pillar_weights"]
