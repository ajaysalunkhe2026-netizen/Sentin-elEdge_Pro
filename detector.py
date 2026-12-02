"""Heuristic request classifier. Not a WAF or proof of exploitability."""
import html
import re
from urllib.parse import unquote
from config import settings

class ThreatDetector:
    CATEGORY_WEIGHTS = {"sqli": 0.65, "xss": 0.65, "path_traversal": 0.65, "scanner": 0.60, "sensitive_probe": 0.65}
    PATTERNS = {
        "sqli": (
            r"""(?i)\bunion\s+(?:all\s+)?select\b""",
            r"""(?i)(?:\bor\b|\band\b)\s+(?:['"]?\w+['"]?)\s*=\s*(?:['"]?\w+['"]?)\s*(?:--|#|;|$)""",
            r"""(?i)\b(?:sleep|benchmark)\s*\(""",
            r"""(?i)\bselect\b.+\bfrom\b.+(?:--|#|;)""",
            r"""(?i)\b(?:drop|truncate)\s+(?:table|database)\b""",
        ),
        "xss": (r"""(?i)<\s*script\b""", r"""(?i)javascript\s*:""", r"""(?i)\bon(?:error|load|click|mouseover)\s*=""", r"""(?i)<\s*(?:iframe|svg)\b[^>]*(?:onload|onerror)\s*="""),
        "path_traversal": (r"""\.\.(?:/|\\)""", r"""(?i)%2e%2e(?:%2f|%5c|/|\\)""", r"""(?i)(?:/etc/passwd|/proc/self/environ)"""),
        "scanner": (r"""(?i)\b(?:sqlmap|nikto|masscan|dirbuster|gobuster|wfuzz|nuclei)\b""",),
        "sensitive_probe": (r"""(?i)(?:^|/)(?:\.env|\.git/config|wp-config\.php|server-status)(?:$|[/?\\s])""", r"""(?i)(?:^|/)(?:etc/passwd|proc/self/environ)(?:$|[/?\\s])"""),
    }

    def __init__(self, threshold=None, max_chars=None):
        self.threshold = settings.THREAT_THRESHOLD if threshold is None else threshold
        self.max_chars = settings.DETECTION_MAX_CHARS if max_chars is None else max_chars
        self.compiled = {key: tuple(re.compile(p) for p in values) for key, values in self.PATTERNS.items()}

    @staticmethod
    def _canonicalize(value):
        decoded = value
        for _ in range(3):
            next_value = unquote(decoded)
            if next_value == decoded:
                break
            decoded = next_value
        return html.unescape(decoded)

    def analyze(self, request_data):
        raw = " ".join(str(request_data.get(key, "")) for key in ("path", "query", "body", "user_agent", "referer"))
        scanned = self._canonicalize(raw[:self.max_chars]).strip()
        categories, matched = [], []
        for category, patterns in self.compiled.items():
            for pattern in patterns:
                if pattern.search(scanned):
                    categories.append(category)
                    matched.append(category + ":" + pattern.pattern[:80])
                    break
        score = min(1.0, sum(self.CATEGORY_WEIGHTS[item] for item in categories))
        return {"is_threat": score >= self.threshold, "score": round(score, 2), "matched": matched[:8], "categories": categories, "truncated": len(raw) > self.max_chars}
