"""Lane 0 — Instant direct HTTP / api-anything fetch (0 MB browser)."""

from __future__ import annotations

import json
import re
import subprocess
import time
from typing import Any

import httpx
from bs4 import BeautifulSoup

from qbrowse.paths import find_api_anything, validate_http_url

MAX_DOWNLOAD_BYTES = 5_000_000  # 5 MB safety cap so binary downloads never OOM BeautifulSoup
JS_SHELL_PATTERNS = re.compile(
    r"(enable javascript|javascript is required|please turn on javascript|checking your browser|just a moment\.\.\.|__NEXT_DATA__|id=\"root\">\s*</div>|id=\"app\">\s*</div>)",
    re.IGNORECASE,
)

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_http(url: str, *, timeout: float = 15.0, max_chars: int = 40000) -> dict[str, Any]:
    t0 = time.monotonic()
    try:
        safe_url = validate_http_url(url)
    except ValueError as exc:
        return {"ok": False, "lane": "http", "url": url, "error": str(exc), "needs_js_escalation": False}

    try:
        with httpx.Client(follow_redirects=True, timeout=timeout, headers=DEFAULT_HEADERS) as client:
            with client.stream("GET", safe_url) as resp:
                status_code = resp.status_code
                final_url = str(resp.url)
                content_type = (resp.headers.get("content-type") or "").lower()
                if status_code >= 400:
                    return {
                        "ok": False,
                        "lane": "http",
                        "url": final_url,
                        "status_code": status_code,
                        "elapsed_ms": int((time.monotonic() - t0) * 1000),
                        "error": f"http_{status_code}",
                        "needs_js_escalation": status_code in (403, 429, 503),
                    }
                chunks: list[bytes] = []
                total = 0
                for chunk in resp.iter_bytes(65536):
                    total += len(chunk)
                    if total > MAX_DOWNLOAD_BYTES:
                        chunks.append(chunk[: max(0, MAX_DOWNLOAD_BYTES - (total - len(chunk)))])
                        break
                    chunks.append(chunk)
                raw = b"".join(chunks).decode(resp.encoding or "utf-8", errors="replace")
    except Exception as exc:
        return {
            "ok": False,
            "lane": "http",
            "url": safe_url,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
            "error": str(exc),
            "needs_js_escalation": True,
        }

    if "application/json" in content_type or safe_url.rstrip("/").endswith(".json"):
        text = raw[:max_chars]
        return {
            "ok": True,
            "lane": "http",
            "url": final_url,
            "status_code": status_code,
            "title": None,
            "content": text,
            "content_length": len(text),
            "needs_js_escalation": False,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
        }

    if content_type and not any(t in content_type for t in ("text/", "html", "xml", "xhtml")):
        return {
            "ok": False,
            "lane": "http",
            "url": final_url,
            "status_code": status_code,
            "error": f"non_text_content_type:{content_type.split(';')[0]}",
            "needs_js_escalation": False,
            "elapsed_ms": int((time.monotonic() - t0) * 1000),
        }

    soup = BeautifulSoup(raw, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else None
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    text = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())

    thin_or_shell = len(text) < 250 or (len(text) < 900 and bool(JS_SHELL_PATTERNS.search(raw)))
    return {
        "ok": not thin_or_shell,
        "lane": "http",
        "url": final_url,
        "status_code": status_code,
        "title": title,
        "content": text[:max_chars],
        "content_length": len(text),
        "needs_js_escalation": thin_or_shell,
        "elapsed_ms": int((time.monotonic() - t0) * 1000),
    }


def call_api_anything(site: str, operation: str, kv_args: list[str] | None = None, timeout: float = 30.0) -> dict[str, Any]:
    bin_path = find_api_anything()
    if bin_path is None:
        return {"ok": False, "lane": "api-anything", "error": "api_anything_not_installed"}
    cmd = [str(bin_path), "call", site, operation, *(kv_args or [])]
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return {"ok": False, "lane": "api-anything", "error": f"timeout_{timeout}s"}
    except OSError as exc:
        return {"ok": False, "lane": "api-anything", "error": f"os_error:{exc}"}
    raw = (r.stdout or "").strip()
    try:
        parsed = json.loads(raw) if raw else {"ok": False, "stderr": r.stderr.strip()}
    except json.JSONDecodeError:
        parsed = {"ok": r.returncode == 0, "raw": raw, "stderr": r.stderr.strip()}
    if isinstance(parsed, dict):
        parsed.setdefault("lane", "api-anything")
    return parsed
