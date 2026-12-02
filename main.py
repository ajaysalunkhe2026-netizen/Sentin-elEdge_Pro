from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from config import settings
from detector import ThreatDetector
from logger import AuditLogger

HOP_BY_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer", "transfer-encoding", "upgrade", "host", "content-length"}

def _connection_tokens(headers):
    tokens = set()
    for value in headers.get_list("connection"):
        tokens.update(part.strip().lower() for part in value.split(",") if part.strip())
    return tokens

def _forward_request_headers(headers):
    blocked = HOP_BY_HOP | _connection_tokens(headers)
    return {key: value for key, value in headers.items() if key.lower() not in blocked}

def _forward_response_headers(headers):
    blocked = HOP_BY_HOP | _connection_tokens(headers) | {"content-length", "content-encoding"}
    return [(key, value) for key, value in headers.raw if key.decode("latin-1").lower() not in blocked]

@asynccontextmanager
async def lifespan(app):
    app.state.upstream = httpx.AsyncClient(timeout=httpx.Timeout(settings.UPSTREAM_TIMEOUT_SECONDS), follow_redirects=False, trust_env=False)
    yield
    await app.state.upstream.aclose()

app = FastAPI(title="SentinelEdge Gateway", version="2.0.0", lifespan=lifespan)
detector = ThreatDetector()
audit = AuditLogger()

@app.middleware("http")
async def sentinel_gateway(request: Request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    client_ip = request.client.host if request.client else "unknown"
    body = await request.body()
    analysis = detector.analyze({
        "path": request.url.path, "query": request.url.query,
        "body": body[:settings.DETECTION_MAX_CHARS].decode("utf-8", errors="replace"),
        "user_agent": request.headers.get("user-agent", ""),
        "referer": request.headers.get("referer", ""),
    })
    target_name = "honeypot" if analysis["is_threat"] else "real_app"
    target_url = settings.HONEYPOT_URL if analysis["is_threat"] else settings.REAL_APP_URL
    if analysis["is_threat"]:
        audit.threat(client_ip, request.url.path, analysis)
    else:
        audit.access(client_ip, request.url.path, target_name)
    upstream_url = f"{target_url}{request.url.path}"
    if request.url.query:
        upstream_url += "?" + request.url.query
    try:
        upstream = await request.app.state.upstream.request(method=request.method, url=upstream_url, headers=_forward_request_headers(request.headers), content=body)
        proxy_response = Response(content=upstream.content, status_code=upstream.status_code)\n        proxy_response.raw_headers = _forward_response_headers(upstream.headers)\n        return proxy_response
    except httpx.TimeoutException:
        return JSONResponse(status_code=504, content={"error": "Upstream timeout"})
    except httpx.HTTPError:
        return JSONResponse(status_code=502, content={"error": "Upstream service unavailable"})

@app.get("/health")
async def health():
    return {"status": "ok", "service": "SentinelEdge Gateway"}
