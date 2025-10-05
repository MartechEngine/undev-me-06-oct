from __future__ import annotations

from app.services.params_hash import canonical_params, params_hash


def test_ordering_produces_same_hash():
    a = canonical_params(
        "serp",
        "search",
        {"location_id": 102, "device": "desktop", "query": "widgets"},
    )
    b = canonical_params(
        "serp",
        "search",
        {"query": "widgets", "device": "desktop", "location_id": 102},
    )
    assert a == b
    assert params_hash(a) == params_hash(b)
    assert len(params_hash(a)) == 32


def test_whitespace_and_secrets_scrubbed():
    a = canonical_params(
        "serp",
        "search",
        {"query": "  best\n\twidgets   in  town  ", "token": "SECRET", "device": "desktop"},
    )
    b = canonical_params(
        "serp",
        "search",
        {"query": "best widgets in town", "device": "desktop"},
    )
    assert a == b
    assert params_hash(a) == params_hash(b)


def test_url_normalization_and_provider_rules_psi():
    a = canonical_params(
        "psi",
        "psi",
        {"url": "https://EXAMPLE.com/", "strategy": "mobile", "extra": "ignored"},
    )
    b = canonical_params(
        "psi",
        "psi",
        {"url": "example.com", "strategy": "mobile"},
    )
    assert a == b
    # Only url and strategy keys should be present
    assert set(a["params"].keys()) == {"url", "strategy"}
    h = params_hash(a)
    assert len(h) == 32


def test_provider_rules_serp_defaults():
    a = canonical_params(
        "serp",
        "search",
        {"query": "widgets", "location_id": 123},
    )
    # device default is desktop
    assert a["params"]["device"] == "desktop"


def test_provider_rules_keywords_sort_and_defaults():
    a = canonical_params(
        "keywords",
        "seed",
        {"seed_terms": ["b", "a", "c"], "device": "desktop"},
    )
    assert a["params"]["seed_terms"] == ["a", "b", "c"]
    assert a["params"]["locale"] == "en-US"


def test_provider_rules_backlinks_domain_lower_and_defaults():
    a = canonical_params(
        "backlinks",
        "lookup",
        {"domain": "Example.COM"},
    )
    assert a["params"]["domain"] == "example.com"
    assert a["params"]["scope"] == "domain"
