# Compatibility shim for legacy imports in older tests
# Old path: `app.actions`
# New path: `app.auth.actions`

from app.auth.actions import *  # re-export for tests
