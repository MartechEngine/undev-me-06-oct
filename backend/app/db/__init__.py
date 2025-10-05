from typing import Any
from sqlalchemy.orm import Session

def get(db: Session, model: Any, id_: Any):
    """
    Back-compat helper so older tests can patch `app.db.get`.
    Delegates to Session.get (SQLAlchemy 1.4+/2.0), with a fallback
    to the legacy query().get(...) for older code paths.
    """
    getter = getattr(db, "get", None)
    if callable(getter):
        return getter(model, id_)
    # Fallback for older APIs (deprecated in SA 1.4; OK for tests)
    return db.query(model).get(id_)