import uuid
from typing import Callable
from fastapi import Request, Response

REQUEST_ID_HEADER = "X-Request-ID"


class RequestIDMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                headers = message.setdefault("headers", [])
                # Ensure request id header is present on the response
                headers.append((REQUEST_ID_HEADER.encode(), scope.get("request_id", "").encode()))
            await send(message)

        # Generate/propagate request id
        headers = dict(scope.get("headers", []))
        incoming = headers.get(REQUEST_ID_HEADER.lower().encode())
        req_id = (incoming.decode() if incoming else str(uuid.uuid4()))
        scope["request_id"] = req_id

        await self.app(scope, receive, send_wrapper)
