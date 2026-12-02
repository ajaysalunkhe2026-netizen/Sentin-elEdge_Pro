import json
from logger import AuditLogger

def test_logger_appends_json_lines_and_sanitizes_newlines(tmp_path):
    path = tmp_path / "events.jsonl"
    logger = AuditLogger(str(path))
    logger.access("127.0.0.1", "/hello\nforged", "real_app")
    logger.threat("127.0.0.1", "/login", {"score": 0.6, "categories": ["sqli"], "matched": ["sqli:pattern"]})
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(records) == 2
    assert "\n" not in records[0]["path"]
    assert records[1]["type"] == "THREAT"
    assert "timestamp" in records[1]
