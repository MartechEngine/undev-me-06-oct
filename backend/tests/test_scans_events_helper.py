from app.services.scans_events import build_scan_status_event


def test_build_scan_status_event_basic_keys():
    evt = build_scan_status_event(status="running")
    assert evt["type"] == "scan_status"
    assert evt["status"] == "running"
    assert "timestamp" in evt and isinstance(evt["timestamp"], str)
    assert "page_id" not in evt


def test_build_scan_status_event_with_page_and_extra():
    evt = build_scan_status_event(status="completed", page_id=42, extra={"foo": "bar"})
    assert evt["type"] == "scan_status"
    assert evt["status"] == "completed"
    assert evt["page_id"] == 42
    assert evt["foo"] == "bar"
    assert "timestamp" in evt
