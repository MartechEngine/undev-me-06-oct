from __future__ import annotations

import re
from typing import Optional

# Very lightweight domain normalization without external deps
_domain_re = re.compile(r"^[a-z0-9.-]{1,253}$")


def normalize_domain(domain: Optional[str]) -> Optional[str]:
    if not domain:
        return None
    d = domain.strip().lower().rstrip('.')
    # Convert unicode domains to punycode using built-in idna codec
    try:
        d = d.encode("idna").decode("ascii")
    except Exception:
        # If conversion fails, keep original lowercase (will fail validation below)
        pass
    # Basic validation: allowed chars and labels
    if len(d) > 253:
        raise ValueError("DOMAIN_TOO_LONG")
    if not _domain_re.match(d):
        raise ValueError("INVALID_DOMAIN_CHARS")
    # Labels 1..63
    for label in d.split('.'):
        if not label or len(label) > 63:
            raise ValueError("INVALID_DOMAIN_LABEL")
    return d
