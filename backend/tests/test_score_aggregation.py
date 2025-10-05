from __future__ import annotations

from app.services.score_aggregation import compute_dcs, aggregate_pillar_scores


def test_compute_dcs_and_aggregate_pillars_basic():
    analyzer_results = {
        'performance_score': {'score': 0.9},
        'crawlable_pages': {'score': 0.8},
        'mobile_friendly': {'score': 0.7},
        'title_presence': {'score': 0.6},
        'meta_description': {'score': 0.5},
        'content_length': {'score': 0.4},
        'serp_position': {'score': 0.3},
        'backlinks': {'score': 0.2},
        'gsc_clicks': {'score': 0.1},
        'accessibility': {'score': 0.9},
        'best_practices': {'score': 0.8},
        'structured_data': {'score': 0.7},
    }

    dcs = compute_dcs(analyzer_results)
    assert 'dcs' in dcs and isinstance(dcs['dcs'], float)
    assert 0.0 <= dcs['dcs'] <= 100.0
    assert dcs['catalog_version'] == 'scoring_v1'
    assert 'per_rule' in dcs and isinstance(dcs['per_rule'], list) and len(dcs['per_rule']) > 0

    # Pillar aggregation returns 5 pillars
    pillars = aggregate_pillar_scores(dcs)
    assert isinstance(pillars, dict)
    # The exact pillar names depend on the catalog; check non-empty and values 0..100
    assert len(pillars) >= 1
    for v in pillars.values():
        assert 0.0 <= v <= 100.0


def test_checksum_determinism_and_instability_on_change():
    base = {
        'performance_score': {'score': 0.9},
        'structured_data': {'score': 0.7},
    }
    d1 = compute_dcs(base)
    d2 = compute_dcs(base)
    assert d1['catalog_checksum'] == d2['catalog_checksum']

    # Change a score → checksum should change
    tweaked = dict(base)
    tweaked['performance_score'] = {'score': 0.8}
    d3 = compute_dcs(tweaked)
    assert d1['catalog_checksum'] != d3['catalog_checksum']
