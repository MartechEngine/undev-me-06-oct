# Compatibility shim for legacy imports in older tests
# Old path: `app.security`
# New path: `app.auth.security`

from app.auth.security import *  # re-export for tests
