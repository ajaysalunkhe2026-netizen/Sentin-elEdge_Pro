# SentinelEdge

> **Lab / prototype — independent work by Ajay Salunkhe.** SentinelEdge is an experimental defensive gateway for studying heuristic threat classification and deception routing. It is not a WAF, SOC platform, or production security control.

## What it does

The gateway inspects bounded request metadata and a bounded text view of the request body. A heuristic classifier assigns categories and a score. Requests above the configured threshold are routed to the isolated honeypot service; other requests are routed to the demo application.

Detection categories currently include SQL injection indicators, XSS indicators, path traversal, known scanner user agents, and selected sensitive-file probes.

**Important:** heuristic matches are not proof of exploitability. The detector can produce false positives and false negatives. Do not expose this prototype to untrusted networks or use it as the only security boundary.

## Architecture

```text
Client
  |
  v
Gateway :8080
  |-- below threshold --> Demo application :3000
  `-- at/above threshold --> Honeypot :4000
```

The demo and honeypot services are not published to the host by Compose. They share an internal-only Docker network. The gateway is the only published service.

## Quick start

Requirements: Docker Engine with the Compose plugin.

```bash
docker compose up --build
```

Open http://localhost:8080. Gateway health: http://localhost:8080/health.

Stop:

```bash
docker compose down
```

## Local development

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q
ruff check .
```

Run the three services in separate terminals when testing without Docker:

```bash
uvicorn real_site:app --port 3000
uvicorn dummy_site:app --port 4000
uvicorn main:app --port 8080
```

## Configuration

Settings can be supplied as environment variables or in a local .env file:

| Setting | Default | Meaning |
|---|---|---|
| REAL_APP_URL | http://127.0.0.1:3000 | Demo upstream |
| HONEYPOT_URL | http://127.0.0.1:4000 | Honeypot upstream |
| THREAT_THRESHOLD | 0.6 | Routing threshold (0–1) |
| DETECTION_MAX_CHARS | 16384 | Maximum request text inspected |
| UPSTREAM_TIMEOUT_SECONDS | 10 | Upstream request timeout |
| LOG_FILE | logs/sentinel-edge.jsonl | Append-only local JSONL event log |

Do not put credentials in upstream URLs. Only configure upstreams you control. The gateway does not trust client-supplied forwarding headers for source IP attribution.

## Logging and privacy

The gateway records timestamp, peer IP, path, routing outcome, detector score, categories, and pattern identifiers. It does not intentionally log request bodies, query values, cookies, authorization headers, or honeypot form passwords. Paths can still contain sensitive data; deploy only with an appropriate retention and access policy. Local JSONL output is not tamper-evident and its thread lock is process-local.

## Current limitations

- Detection is regex-based and heuristic, not a parser or maintained attack-signature engine.
- No measured precision, recall, false-positive rate, or throughput claim is made.
- The demo app is static and the honeypot is a simulation, not a high-interaction environment.
- Request/response bodies are buffered; this is not a streaming proxy.
- No trusted reverse-proxy chain, authentication, rate limiting, TLS termination, multi-worker log coordination, or production deployment validation is provided.
- Container hardening settings are a baseline and must be validated in the target runtime.

## Security reporting

Please do not publish exploitable details in public issues. Use GitHub's private vulnerability reporting feature if enabled for this repository; otherwise contact the maintainer through the address on the GitHub profile.

## License

MIT
