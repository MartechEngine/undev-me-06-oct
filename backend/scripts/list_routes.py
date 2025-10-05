"""
List FastAPI routes and output as JSON or text.
Usage: docker-compose -f docker-compose.dev.yml exec backend python -m scripts.list_routes --json
"""
import argparse
import json
from fastapi.routing import APIRoute

from app.main import app

parser = argparse.ArgumentParser()
parser.add_argument("--json", action="store_true", help="Output JSON")
args = parser.parse_args()

routes_info = []
for route in app.routes:
    if isinstance(route, APIRoute):
        routes_info.append({
            "path": route.path,
            "name": route.name,
            "methods": sorted(list(route.methods or [])),
            "tags": list(route.tags or []),
            "endpoint": f"{route.endpoint.__module__}.{route.endpoint.__name__}",
        })

if args.json:
    print(json.dumps({"routes": routes_info}, indent=2))
else:
    for r in routes_info:
        print(f"{','.join(r['methods']):10s} {r['path']:50s} {r['name']}")
