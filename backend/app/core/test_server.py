"""
Test server utilities for embedded HTTP server during testing.
Separated from main application for better code organization.
"""
import os
import sys
import time
import socket
from threading import Thread
from typing import Optional

try:
    import uvicorn  # type: ignore
except ImportError:
    uvicorn = None  # type: ignore

from .config import settings

_test_server_started = False

def start_embedded_test_server(app, host: str = "0.0.0.0", port: int = 8000) -> None:
    """
    Start an embedded test server for pytest runs.
    Only starts if TEST_SYNC_MODE is enabled and ENABLE_EMBEDDED_SERVER=1.
    """
    global _test_server_started
    
    if uvicorn is None:
        return
    
    # Only enable when explicitly requested via settings or environment.
    enable_embedded_server = (
        getattr(settings, "TEST_SYNC_MODE", False)
        or os.environ.get("ENABLE_EMBEDDED_SERVER") == "1"
    )

    if not enable_embedded_server:
        return

    if _test_server_started:
        return

    
    _test_server_started = True
    
    # Patch hostname resolution for container testing
    _patch_hostname_resolution()
    
    def _run_server():
        """Run the uvicorn server in a separate thread."""
        # Quiet logs to keep pytest output clean
        uvicorn.run(app, host=host, port=port, log_level="warning")
    
    # Start server in daemon thread
    server_thread = Thread(target=_run_server, daemon=True)
    server_thread.start()
    
    # Wait for server to be ready
    _wait_for_server_ready(host, port, timeout=4.0)

def _patch_hostname_resolution() -> None:
    """
    Patch hostname resolution to map 'web' to localhost for container testing.
    """
    try:
        _orig_getaddrinfo = socket.getaddrinfo
        
        def _patched_getaddrinfo(host, port, *args, **kwargs):
            if host in ("web", b"web"):
                host = "127.0.0.1"
            return _orig_getaddrinfo(host, port, *args, **kwargs)
        
        socket.getaddrinfo = _patched_getaddrinfo  # type: ignore
    except Exception:
        # Ignore patching errors
        pass

def _wait_for_server_ready(host: str, port: int, timeout: float = 2.0) -> None:
    """
    Wait for the server socket to accept connections.
    """
    try:
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                with socket.create_connection((host, port), timeout=0.2):
                    break
            except Exception:
                time.sleep(0.05)
    except Exception:
        # Ignore connection errors during testing
        pass

def is_test_server_enabled() -> bool:
    """Check if the embedded test server should be enabled."""
    return (
        uvicorn is not None and
        getattr(settings, "TEST_SYNC_MODE", False) and
        os.environ.get("ENABLE_EMBEDDED_SERVER") == "1"
    )




