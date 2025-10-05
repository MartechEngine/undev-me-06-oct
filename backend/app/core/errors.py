from typing import Optional, Dict, Any
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(self, code: str, status: int, message: Optional[str] = None, extra: Optional[Dict[str, Any]] = None):
        self.code = code
        self.status = status
        self.message = message or code
        self.extra = extra or {}
        super().__init__(self.message)


def error_response(exc: "AppError") -> JSONResponse:
    body = {"error": {"code": exc.code, "message": exc.message}}
    if exc.extra:
        body["error"]["extra"] = exc.extra
    return JSONResponse(status_code=exc.status, content=body)


_CANONICAL_MAP: Dict[str, AppError] = {
    "INSUFFICIENT_AVAILABLE_CREDITS": AppError("INSUFFICIENT_AVAILABLE_CREDITS", 402, "Payment Required"),
    "USER_NOT_FOUND": AppError("USER_NOT_FOUND", 404, "User not found"),
    "PROJECT_NOT_FOUND": AppError("PROJECT_NOT_FOUND", 404, "Project not found"),
    "INVALID_INPUT": AppError("INVALID_INPUT", 400, "Invalid input"),
    "UNAUTHORIZED": AppError("UNAUTHORIZED", 401, "Unauthorized"),
    "FORBIDDEN": AppError("FORBIDDEN", 403, "Forbidden"),
    "RATE_LIMITED": AppError("RATE_LIMITED", 429, "Too Many Requests"),
}


def map_value_error(err: ValueError) -> Optional[AppError]:
    key = str(err)
    if not key:
        return None
    # Exact match first
    if key in _CANONICAL_MAP:
        base = _CANONICAL_MAP[key]
        return AppError(base.code, base.status, base.message)
    # Allow prefixed forms like "INVALID_INPUT: reason"
    for k, base in _CANONICAL_MAP.items():
        if key.startswith(k + ":"):
            reason = key[len(k) + 1 :].strip()
            msg = base.message
            if reason:
                msg = f"{base.message}: {reason}"
            return AppError(base.code, base.status, msg)
    return None




