from __future__ import annotations

from app.core.sse_manager import SSEManager, PrivacyLevel


def test_apply_privacy_redaction_internal_level():
    mgr = SSEManager()
    payload = {
        "api_key": "supersecret",
        "token": "tkn",
        "vendor_response": {
            "foo": "bar",
            "api_params": {"q": "x", "auth_token": "abc123"},
        },
        "url": "https://example.com/callback?token=abc&auth=xyz&ok=1",
        "nested": {"external_params": {"provider_key": "pkey", "safe": 1}},
    }

    red = mgr._apply_privacy_redaction(payload, PrivacyLevel.INTERNAL)

    # Sensitive keys should be redacted
    assert red["api_key"] == "[REDACTED]"
    assert red["token"] == "[REDACTED]"

    # Vendor/external blobs are redacted wholesale at INTERNAL+
    assert red["vendor_response"] == "[REDACTED]"
    assert red["nested"]["external_params"] == "[REDACTED]"

    # URL query token/auth must be redacted but other params preserved
    assert "token=[REDACTED]" in red["url"], red["url"]
    assert "auth=[REDACTED]" in red["url"], red["url"]
    assert "ok=1" in red["url"], red["url"]
