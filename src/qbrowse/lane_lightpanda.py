"""Lane 1 — Ultra-fast headless JS engine (Lightpanda 1.0 native arm64 + optional Obscura)."""

from __future__ import annotations

import json
import os
import subprocess
import time
from typing import Any

from qbrowse.paths import find_lightpanda, find_obscura, validate_http_url

BATCH_CHUNK_SIZE = 20


def _lp_env() -> dict[str, str]:
    env = os.environ.copy()
    env["LIGHTPANDA_DISABLE_TELEMETRY"] = "true"
    return env


def _run_lp_chunk(
    lp: os.PathLike[str],
    urls: list[str],
    *,
    dump: str,
    strip_clutter: bool,
    max_bytes: int,
    timeout: float,
) -> tuple[int, str, str]:
    cmd = [
        str(lp),
        "fetch",
        *urls,
        "--json",
        "--dump",
        dump,
        "--log-level",
        "error",
        "--log-filter",
        "note",
    ]
    if dump in ("html", "markdown") and max_bytes > 0:
        cmd.extend(["--dump-max-bytes", str(max_bytes)])
    if strip_clutter and dump in ("html", "markdown"):
        cmd.extend(["--strip-mode", "clutter"])
    r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=_lp_env(), timeout=timeout, check=False)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def fetch_lightpanda(
    urls: list[str],
    *,
    dump: str = "markdown",
    strip_clutter: bool = True,
    max_bytes: int = 60000,
    timeout: float = 45.0,
) -> dict[str, Any]:
    """Fetch 1 or N URLs in parallel inside Lightpanda 1.0 (~55 MB RAM, telemetry disabled)."""
    if not urls:
        return {"ok": False, "lane": "lightpanda", "error": "no_urls_provided"}

    try:
        safe_urls = [validate_http_url(u) for u in urls]
    except ValueError as exc:
        return {"ok": False, "lane": "lightpanda", "error": str(exc)}

    lp = find_lightpanda()
    if lp is None:
        return {
            "ok": False,
            "lane": "lightpanda",
            "error": "lightpanda_not_installed",
            "fix": "Run `qbrowse setup` on supported platforms.",
        }

    t0 = time.monotonic()
    if len(safe_urls) == 1:
        try:
            rc, raw, stderr = _run_lp_chunk(
                lp, safe_urls, dump=dump, strip_clutter=strip_clutter, max_bytes=max_bytes, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            return {
                "ok": False,
                "lane": "lightpanda",
                "urls": safe_urls,
                "elapsed_ms": int((time.monotonic() - t0) * 1000),
                "error": "lightpanda_timeout",
            }
        except OSError as exc:
            return {"ok": False, "lane": "lightpanda", "urls": safe_urls, "error": f"os_error:{exc}"}

        elapsed_ms = int((time.monotonic() - t0) * 1000)
        if not raw:
            return {
                "ok": False,
                "lane": "lightpanda",
                "urls": safe_urls,
                "elapsed_ms": elapsed_ms,
                "error": "empty_output",
                "stderr": stderr[:400],
            }
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {
                "ok": False,
                "lane": "lightpanda",
                "urls": safe_urls,
                "elapsed_ms": elapsed_ms,
                "error": f"malformed_json_rc_{rc}",
                "stderr": stderr[:400],
            }

        if isinstance(parsed, dict) and "results" not in parsed:
            err = parsed.get("error")
            bot_challenge = parsed.get("bot_challenge")
            content = parsed.get("content") or ""
            return {
                "ok": err is None and bot_challenge is None and bool(content),
                "lane": "lightpanda",
                "url": parsed.get("url") or safe_urls[0],
                "status_code": parsed.get("http_status"),
                "dump_mode": parsed.get("dump") or dump,
                "bot_challenge": bot_challenge,
                "content": content,
                "content_length": len(content) if isinstance(content, str) else 0,
                "error": err or (f"bot_challenge:{bot_challenge}" if bot_challenge else None),
                "elapsed_ms": elapsed_ms,
            }

    # Chunk large batches to prevent ARG_MAX and single-call timeouts
    all_results: list[dict[str, Any]] = []
    for i in range(0, len(safe_urls), BATCH_CHUNK_SIZE):
        chunk = safe_urls[i : i + BATCH_CHUNK_SIZE]
        chunk_timeout = max(timeout, float(len(chunk) * 5))
        try:
            rc, raw, stderr = _run_lp_chunk(
                lp, chunk, dump=dump, strip_clutter=strip_clutter, max_bytes=max_bytes, timeout=chunk_timeout
            )
            parsed = json.loads(raw) if raw else {}
            if isinstance(parsed, dict) and isinstance(parsed.get("results"), list):
                all_results.extend(parsed["results"])
            elif isinstance(parsed, dict) and len(chunk) == 1:
                all_results.append(parsed)
            else:
                for u in chunk:
                    all_results.append({"url": u, "error": f"malformed_json_rc_{rc}", "stderr": stderr[:200]})
        except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError) as exc:
            for u in chunk:
                all_results.append({"url": u, "error": str(exc)})

    elapsed_ms = int((time.monotonic() - t0) * 1000)
    ok_count = sum(
        1
        for item in all_results
        if isinstance(item, dict)
        and item.get("error") is None
        and item.get("bot_challenge") is None
        and bool(item.get("content"))
    )
    return {
        "ok": ok_count > 0,
        "lane": "lightpanda",
        "count": len(all_results),
        "succeeded": ok_count,
        "failed": len(all_results) - ok_count,
        "elapsed_ms": elapsed_ms,
        "results": all_results,
    }


def fetch_obscura(url: str, *, timeout: float = 45.0) -> dict[str, Any]:
    """Optional Lane 1b fallback if user installs `obscura` binary (`~/.local/bin/obscura`)."""
    try:
        safe_url = validate_http_url(url)
    except ValueError as exc:
        return {"ok": False, "lane": "obscura", "error": str(exc)}
    obs = find_obscura()
    if obs is None:
        return {
            "ok": False,
            "lane": "obscura",
            "error": "obscura_not_installed",
            "message": "Optional engine `obscura` is not installed. Use `--lane lightpanda` instead.",
        }
    t0 = time.monotonic()
    try:
        r = subprocess.run([str(obs), "fetch", safe_url], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return {"ok": False, "lane": "obscura", "url": safe_url, "error": "obscura_timeout"}
    except OSError as exc:
        return {"ok": False, "lane": "obscura", "url": safe_url, "error": f"os_error:{exc}"}
    return {
        "ok": r.returncode == 0,
        "lane": "obscura",
        "url": safe_url,
        "content": (r.stdout or "")[:60000],
        "stderr": (r.stderr or "").strip()[:400],
        "elapsed_ms": int((time.monotonic() - t0) * 1000),
    }
