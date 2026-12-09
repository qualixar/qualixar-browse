"""Zero-prompt cross-platform runtime bootstrap for Qualixar Browse (`qbrowse setup`).

Designed so 99% non-technical end users (standalone or via `antigravity-studio`) get
SHA-256-verified runtimes (`agent-browser 0.45.0`, `Lightpanda`, `Patchright`) at $0.
Never executes an unverified binary: downloads fail closed if no pinned SHA-256 is present.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from qbrowse.paths import (
    DEFAULT_PROFILE_NAME,
    current_platform,
    data_dir,
    find_agent_browser,
    find_chrome,
    find_lightpanda,
    runtimes_dir,
)

MAX_BINARY_BYTES = 150_000_000
AGENT_BROWSER_VERSION = "0.45.0"
AGENT_BROWSER_BINARIES: dict[str, dict[str, str]] = {
    "darwin-arm64": {
        "url": f"https://github.com/vercel-labs/agent-browser/releases/download/v{AGENT_BROWSER_VERSION}/agent-browser-darwin-arm64",
        "sha256": "bdd665cddefcc61488e0ffe383d7aee33d47b7a6b5b36dc75ae10d1e827826f7",
        "filename": "agent-browser-darwin-arm64",
    },
    "darwin-x64": {
        "url": f"https://github.com/vercel-labs/agent-browser/releases/download/v{AGENT_BROWSER_VERSION}/agent-browser-darwin-x64",
        "sha256": "4696167af4c90394c1cd1da78d461f39bd074d3e0d686ac57cf67b29e28b2171",
        "filename": "agent-browser-darwin-x64",
    },
    "linux-x64": {
        "url": f"https://github.com/vercel-labs/agent-browser/releases/download/v{AGENT_BROWSER_VERSION}/agent-browser-linux-x64",
        "sha256": "5eff2baaabb337ec728e4571ccfb228ad1fb6babce529fcaf7a6062fcdec6087",
        "filename": "agent-browser-linux-x64",
    },
    "linux-arm64": {
        "url": f"https://github.com/vercel-labs/agent-browser/releases/download/v{AGENT_BROWSER_VERSION}/agent-browser-linux-arm64",
        "sha256": "dcdab91ae7ce8ee3bd6a189e3e5ce41b8f713e4b07c25cb18506b984960cd224",
        "filename": "agent-browser-linux-arm64",
    },
    "win32-x64": {
        "url": f"https://github.com/vercel-labs/agent-browser/releases/download/v{AGENT_BROWSER_VERSION}/agent-browser-win32-x64.exe",
        "sha256": "191a4a04bed6fbecc0260eb0fe73f1ab3779a9595bb74e414606b4f57a0ff120",
        "filename": "agent-browser-win32-x64.exe",
    },
}

# Pinned immutable Lightpanda releases only (AGPL-3.0 standalone CLI binary).
LIGHTPANDA_VERSION = "1.0.7"
LIGHTPANDA_BINARIES: dict[str, dict[str, str]] = {
    "darwin-arm64": {
        "url": f"https://github.com/lightpanda-io/browser/releases/download/v{LIGHTPANDA_VERSION}/lightpanda-aarch64-macos",
        "sha256": "5dd68481f143d373bde21e1d7c567b39e36d962ed8acddf95f6992cfceafbbbc",
        "filename": "lightpanda-aarch64-macos",
    },
}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _download_binary(url: str, dest: Path, *, expected_sha256: str, timeout: float = 120.0) -> Path:
    if urlsplit(url).scheme != "https":
        raise ValueError(f"Refused non-HTTPS binary URL: {url!r}")
    if not expected_sha256 or len(expected_sha256.strip()) != 64:
        raise ValueError(f"Refused unverified binary download (missing 64-char SHA-256) for {dest.name}")

    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "qualixar-browse/0.1"})
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        tmp_path = Path(tmp.name)
        total = 0
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                final_url = resp.geturl()
                if urlsplit(final_url).scheme != "https":
                    raise RuntimeError(f"Refused insecure redirect to {final_url!r}")
                while True:
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_BINARY_BYTES:
                        raise RuntimeError(f"Downloaded binary exceeded {MAX_BINARY_BYTES} byte safety cap")
                    tmp.write(chunk)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise

    if total < 100_000:
        tmp_path.unlink(missing_ok=True)
        raise RuntimeError(f"Downloaded file from {url} is unexpectedly small ({total} bytes)")

    actual = _sha256_file(tmp_path)
    if actual.lower() != expected_sha256.strip().lower():
        tmp_path.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 mismatch for {dest.name}: expected {expected_sha256}, got {actual}")

    if not sys.platform.startswith("win"):
        os.chmod(tmp_path, 0o755)
    os.replace(tmp_path, dest)
    return dest


def _try_symlink_local_bin(target: Path, link_name: str) -> str | None:
    if sys.platform.startswith("win"):
        return None
    local_bin = Path.home() / ".local/bin"
    try:
        local_bin.mkdir(parents=True, exist_ok=True)
        link = local_bin / link_name
        if link.is_symlink() and not link.exists():
            # Replace dangling/broken symlink cleanly
            link.unlink(missing_ok=True)
        if link.exists():
            return str(link)
        link.symlink_to(target)
        return str(link)
    except OSError:
        return None


def ensure_lightpanda(*, platform: str | None = None, dry_run: bool = False) -> dict[str, Any]:
    existing = find_lightpanda()
    if existing is not None:
        return {"step": "lightpanda", "ok": True, "cached": True, "path": str(existing)}
    plat = platform or current_platform()
    spec = LIGHTPANDA_BINARIES.get(plat)
    if not spec or not spec.get("sha256"):
        return {
            "step": "lightpanda",
            "ok": True,
            "skipped": True,
            "detail": f"No SHA-256-pinned Lightpanda binary for {plat}; Lane 0 HTTP and Lane 4 Chrome still work.",
        }
    dest = runtimes_dir() / "lightpanda" / spec["filename"]
    if dry_run:
        return {"step": "lightpanda", "ok": True, "dry_run": True, "would_download": spec["url"], "dest": str(dest)}
    try:
        _download_binary(spec["url"], dest, expected_sha256=spec["sha256"])
        link = _try_symlink_local_bin(dest, "lightpanda")
        return {"step": "lightpanda", "ok": True, "cached": False, "path": str(dest), "symlink": link}
    except Exception as exc:
        return {"step": "lightpanda", "ok": False, "error": str(exc)}


def ensure_agent_browser(*, platform: str | None = None, dry_run: bool = False) -> dict[str, Any]:
    existing = find_agent_browser()
    if existing is not None:
        return {"step": "agent-browser", "ok": True, "cached": True, "path": str(existing)}
    plat = platform or current_platform()
    spec = AGENT_BROWSER_BINARIES.get(plat)
    if not spec:
        return {"step": "agent-browser", "ok": False, "error": f"No prebuilt agent-browser binary for {plat}"}
    dest = runtimes_dir() / "agent-browser" / AGENT_BROWSER_VERSION / spec["filename"]
    if dry_run:
        return {"step": "agent-browser", "ok": True, "dry_run": True, "would_download": spec["url"], "dest": str(dest)}
    try:
        _download_binary(spec["url"], dest, expected_sha256=spec["sha256"])
        link = _try_symlink_local_bin(dest, "agent-browser")
        return {"step": "agent-browser", "ok": True, "cached": False, "path": str(dest), "symlink": link}
    except Exception as exc:
        return {"step": "agent-browser", "ok": False, "error": str(exc)}


def run_setup(
    *,
    profile: str = DEFAULT_PROFILE_NAME,
    with_lightpanda: bool = True,
    with_agent_browser: bool = True,
    dry_run: bool = False,
    platform: str | None = None,
) -> dict[str, Any]:
    """One-shot idempotent runtime setup for standalone users and Antigravity Studio."""
    plat = platform or current_platform()
    steps: list[dict[str, Any]] = []
    if not dry_run:
        data_dir()
    if with_lightpanda:
        steps.append(ensure_lightpanda(platform=plat, dry_run=dry_run))
    if with_agent_browser:
        steps.append(ensure_agent_browser(platform=plat, dry_run=dry_run))

    chrome = find_chrome()
    steps.append(
        {
            "step": "chrome",
            "ok": chrome is not None,
            "path": str(chrome) if chrome else None,
            "detail": "Ready" if chrome else "Install Google Chrome for logged-in Gemini Ultra & social lanes.",
        }
    )

    try:
        import patchright  # type: ignore  # noqa: F401

        steps.append({"step": "patchright", "ok": True})
    except Exception:
        steps.append({"step": "patchright", "ok": False, "detail": "Install with: pip install patchright"})

    all_ok = all(s.get("ok", False) for s in steps if s.get("step") != "chrome")
    return {
        "ok": all_ok,
        "platform": plat,
        "profile": profile,
        "runtimes_dir": str(runtimes_dir()),
        "steps": steps,
    }
