import httpx

from main import _forward_request_headers, _forward_response_headers


def test_request_header_filter_removes_connection_nominated_headers():
    headers = httpx.Headers({
        "connection": "keep-alive, x-internal-hop",
        "keep-alive": "timeout=5",
        "x-internal-hop": "do-not-forward",
        "content-type": "application/json",\n        "content-encoding": "gzip",
    })
    forwarded = _forward_request_headers(headers)
    assert "content-type" in forwarded\n    assert forwarded["content-encoding"] == "gzip"
    assert "connection" not in forwarded
    assert "keep-alive" not in forwarded
    assert "x-internal-hop" not in forwarded


def test_response_header_filter_preserves_repeated_cookies_and_drops_encoding():
    headers = httpx.Headers([
        ("content-type", "text/plain"),
        ("content-encoding", "gzip"),
        ("set-cookie", "a=1; Path=/"),
        ("set-cookie", "b=2; Path=/"),
        ("connection", "x-hop"),
        ("x-hop", "remove"),
    ])
    forwarded = _forward_response_headers(headers)
    decoded = [(key.decode().lower(), value.decode()) for key, value in forwarded]
    assert ("content-type", "text/plain") in decoded
    assert ("content-encoding", "gzip") not in decoded
    assert sum(key == "set-cookie" for key, _ in decoded) == 2
    assert not any(key in {"connection", "x-hop"} for key, _ in decoded)
