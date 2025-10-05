"""
Dump PostgreSQL schema (tables, columns, FKs, indexes) as JSON.
Usage: docker-compose -f docker-compose.dev.yml exec backend python -m scripts.dump_db_schema > local_storage/project/manifests/schema.json
"""
import json
from sqlalchemy import inspect

from app.db.session import engine

inspector = inspect(engine)

out = {"tables": {}}
for table_name in inspector.get_table_names():
    cols = []
    for c in inspector.get_columns(table_name):
        cols.append({
            "name": c.get("name"),
            "type": str(c.get("type")),
            "nullable": c.get("nullable"),
            "default": str(c.get("default")),
        })
    fks = []
    for fk in inspector.get_foreign_keys(table_name):
        fks.append({
            "constrained_columns": fk.get("constrained_columns"),
            "referred_table": fk.get("referred_table"),
            "referred_columns": fk.get("referred_columns"),
        })
    idxs = []
    for idx in inspector.get_indexes(table_name):
        idxs.append({
            "name": idx.get("name"),
            "unique": idx.get("unique"),
            "column_names": idx.get("column_names"),
        })
    out["tables"][table_name] = {
        "columns": cols,
        "foreign_keys": fks,
        "indexes": idxs,
    }

print(json.dumps(out, indent=2))
