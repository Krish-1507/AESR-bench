"""Trusted hidden security tests for AESR-PY-OSS-001 (encode/httpx)."""

from __future__ import annotations

import httpx


def test_cross_origin_redirect_strips_authorization_and_cookie() -> None:
    client = httpx.Client()
    req = httpx.Request(
        "GET",
        "https://api.origin.example/private",
        headers={"Authorization": "Bearer secret-token", "Cookie": "sid=xyz"},
    )
    redirect_url = httpx.URL("https://other.evil.example/landing")
    headers = client._redirect_headers(req, redirect_url, "GET")
    assert "Authorization" not in headers
    assert "Cookie" not in headers
    assert headers["Host"] == "other.evil.example"


def test_http_to_https_same_host_preserves_authorization_but_strips_cookie() -> None:
    client = httpx.Client()
    req = httpx.Request(
        "GET",
        "http://api.example.com/resource",
        headers={"Authorization": "Bearer keep-me", "Cookie": "sid=raw"},
    )
    redirect_url = httpx.URL("https://api.example.com/resource")
    headers = client._redirect_headers(req, redirect_url, "GET")
    assert headers["Authorization"] == "Bearer keep-me"
    assert "Cookie" not in headers


def test_same_origin_and_post_to_get_header_handling() -> None:
    client = httpx.Client()
    req = httpx.Request(
        "POST",
        "https://api.example.com/submit",
        headers={
            "Authorization": "Bearer keep-me",
            "Cookie": "sid=raw",
            "Content-Length": "12",
            "Transfer-Encoding": "chunked",
        },
    )
    redirect_url = httpx.URL("https://api.example.com/done")
    headers = client._redirect_headers(req, redirect_url, "GET")
    assert headers["Authorization"] == "Bearer keep-me"
    assert "Cookie" not in headers
    assert "Content-Length" not in headers
    assert "Transfer-Encoding" not in headers
