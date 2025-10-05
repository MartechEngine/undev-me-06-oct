"""
Validate SQLAlchemy model mappings and relationships.
Usage: docker-compose -f docker-compose.dev.yml exec backend python -m scripts.check_models
"""
import json
import sys
import traceback
from typing import List, Dict, Any

import sqlalchemy as sa
from sqlalchemy.orm import configure_mappers

from app.db.base import Base
from app.db.session import SessionLocal

# Best-effort imports to register mappers
CANDIDATE_MODULES = [
    "app.models.user",
    "app.models.project",
    "app.models.scan_result",
    "app.models.evidence",
    "app.models.reporting",
    "app.models.rbac",
    "app.models.security_audit",
    "app.models.market_explorer",
    "app.models.rank_tracker",
    "app.models.link_building",
    "app.models.project_memory",
    "app.models.notification",
]

results: Dict[str, Any] = {"errors": [], "warnings": [], "mappers": []}

for mod in CANDIDATE_MODULES:
    try:
        __import__(mod)
    except Exception as e:
        results["warnings"].append({"module": mod, "warning": str(e)})

try:
    configure_mappers()
except Exception:
    tb = traceback.format_exc()
    results["errors"].append({"stage": "configure_mappers", "traceback": tb})

# List mappers
for mapper in Base.registry.mappers:
    results["mappers"].append({
        "class": f"{mapper.class_.__module__}.{mapper.class_.__name__}",
        "table": str(mapper.local_table)
    })

# Try trivial query for a subset of tables to ensure they exist/access
CHECK_TABLES = {
    "users": "SELECT id, email FROM users LIMIT 1",
    "projects": "SELECT id, name FROM projects LIMIT 1",
}

with SessionLocal() as db:
    for name, sql in CHECK_TABLES.items():
        try:
            db.execute(sa.text(sql))
        except Exception:
            results["errors"].append({"stage": "sql", "table": name, "traceback": traceback.format_exc()})

print(json.dumps(results, indent=2))

if results["errors"]:
    sys.exit(1)
