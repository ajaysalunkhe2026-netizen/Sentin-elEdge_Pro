"""Local JSONL audit sink; not tamper-evident or multi-host storage."""
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from config import settings

class AuditLogger:
    def __init__(self, log_file=None):
        self.log_file = Path(log_file or settings.LOG_FILE)
        self._lock = threading.Lock()
        self.log_file.parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe(value, limit=512):
        if value is None or isinstance(value, (bool, int, float)):
            return value
        if isinstance(value, (list, tuple, set)):
            return [AuditLogger._safe(item, limit) for item in list(value)[:20]]
        return str(value).replace("\r", " ").replace("\n", " ")[:limit]

    def log(self, event):
        record = {key: self._safe(value) for key, value in event.items()}
        record["timestamp"] = datetime.now(timezone.utc).isoformat()
        encoded = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        with self._lock:
            fd = os.open(self.log_file, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
            try:
                os.write(fd, encoded.encode("utf-8"))
            finally:
                os.close(fd)

    def threat(self, ip, path, details):
        self.log({"type": "THREAT", "client_ip": ip, "path": path, "score": details.get("score"), "categories": details.get("categories", []), "matched": details.get("matched", [])})

    def access(self, ip, path, target):
        self.log({"type": "ACCESS", "client_ip": ip, "path": path, "routed_to": target})
