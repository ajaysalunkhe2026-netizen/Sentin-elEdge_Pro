import pytest
from detector import ThreatDetector

@pytest.fixture
def detector():
    return ThreatDetector(threshold=0.6)

@pytest.mark.parametrize("request_data, category", [
    ({"path": "/search", "query": "q=' OR '1'='1' --"}, "sqli"),
    ({"path": "/search", "query": "q=%253Cscript%253Ealert(1)"}, "xss"),
    ({"path": "/../../etc/passwd"}, "path_traversal"),
    ({"path": "/", "user_agent": "sqlmap/1.8"}, "scanner"),
    ({"path": "/.git/config"}, "sensitive_probe"),
])
def test_known_attack_signals_are_classified(detector, request_data, category):
    result = detector.analyze(request_data)
    assert category in result["categories"]
    assert result["is_threat"] is True

@pytest.mark.parametrize("request_data", [
    {"path": "/", "query": "category=select"},
    {"path": "/admin/login", "query": "page=1"},
    {"path": "/products", "body": "please update my profile"},
    {"path": "/search", "query": "q=hello world"},
])
def test_benign_requests_do_not_trigger(detector, request_data):
    result = detector.analyze(request_data)
    assert result["is_threat"] is False
    assert result["categories"] == []

def test_threshold_is_configurable():
    assert not ThreatDetector(threshold=0.9).analyze({"path": "/", "user_agent": "sqlmap"})["is_threat"]

def test_input_is_bounded():
    result = ThreatDetector(max_chars=1024).analyze({"path": "/", "query": "a" * 2048})
    assert result["truncated"] is True
