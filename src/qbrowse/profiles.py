"""Isolated persistent Chrome profile manager for Qualixar Browse (`qualixar-work`).

Launches the real Apple-notarized / OS-installed Google Chrome with NO automation flags so
macOS Keychain Safe Storage & Secure Enclave DBSC keep Google Ultra, YouTube Studio, and
social logins warm indefinitely at $0.
"""

from __future__ import annotations

import contextlib
import json
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from qbrowse.job_store import atomic_write_text, utc_now_iso
from qbrowse.paths import (
    DEFAULT_PROFILE_NAME,
    FORBIDDEN_CHROME_FLAGS,
    find_chrome,
    profile_dir,
    validate_http_url,
)

STATE_FILE = "qbrowse-profile.json"


@contextlib.contextmanager
def _profile_lock(pdir: Path) -> Iterator[None]:
    """Serialize Chrome launches for the same profile across concurrent callers."""
    lock_path = pdir / ".qbrowse.lock"
    fh = lock_path.open("a+", encoding="utf-8")
    try:
        if sys.platform != "win32":
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        if sys.platform != "win32":
            import fcntl

            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
        fh.close()


def _state_path(name: str = DEFAULT_PROFILE_NAME) -> Path:
    return profile_dir(name) / STATE_FILE


def read_profile_state(name: str = DEFAULT_PROFILE_NAME) -> dict[str, Any]:
    sp = _state_path(name)
    if not sp.is_file():
        return {}
    try:
        data = json.loads(sp.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def write_profile_state(name: str, payload: dict[str, Any]) -> None:
    sp = _state_path(name)
    atomic_write_text(sp, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def port_alive(port: int, timeout: float = 1.0) -> bool:
    """Verify 127.0.0.1:port answers as a real Chrome DevTools endpoint (not a recycled unrelated server)."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=timeout) as resp:
            if resp.status != 200:
                return False
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            return isinstance(data, dict) and bool(data.get("Browser"))
    except (OSError, urllib.error.URLError, ValueError, json.JSONDecodeError):
        return False


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def launch_profile_chrome(
    name: str = DEFAULT_PROFILE_NAME,
    *,
    start_urls: list[str] | None = None,
    wait_sec: float = 20.0,
) -> dict[str, Any]:
    """Ensure the dedicated Chrome profile is running with a live CDP port; reuse if alive."""
    chrome = find_chrome()
    if chrome is None:
        return {
            "ok": False,
            "error": "chrome_not_found",
            "message": "Google Chrome was not found. Install Chrome first.",
        }

    safe_urls: list[str] = []
    for u in start_urls or []:
        safe_urls.append(validate_http_url(u))

    pdir = profile_dir(name)
    with _profile_lock(pdir):
        state = read_profile_state(name)
        existing_port = state.get("cdp_port")
        if isinstance(existing_port, int) and port_alive(existing_port):
            return {
                "ok": True,
                "reused": True,
                "profile": name,
                "profile_dir": str(pdir),
                "cdp_port": existing_port,
                "chrome": str(chrome),
            }

        port = free_port()
        cmd = [
            str(chrome),
            f"--user-data-dir={pdir}",
            f"--remote-debugging-port={port}",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        if safe_urls:
            cmd.extend(safe_urls)

        # Runtime guard (never `assert`, which python -O strips) AFTER full cmd assembly.
        for bad in FORBIDDEN_CHROME_FLAGS:
            if any(arg == bad or arg.startswith(f"{bad}=") for arg in cmd[1:]):
                raise ValueError(f"Refused to pass forbidden automation flag to Chrome: {bad}")

        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

        deadline = time.monotonic() + wait_sec
        while time.monotonic() < deadline:
            if port_alive(port, timeout=0.6):
                write_profile_state(
                    name,
                    {
                        "profile": name,
                        "profile_dir": str(pdir),
                        "cdp_port": port,
                        "pid": proc.pid,
                        "chrome": str(chrome),
                        "started_at": utc_now_iso(),
                    },
                )
                return {
                    "ok": True,
                    "reused": False,
                    "profile": name,
                    "profile_dir": str(pdir),
                    "cdp_port": port,
                    "pid": proc.pid,
                    "chrome": str(chrome),
                }
            if proc.poll() is not None:
                return {
                    "ok": False,
                    "error": "chrome_exited_early",
                    "returncode": proc.returncode,
                    "profile": name,
                    "profile_dir": str(pdir),
                }
            time.sleep(0.4)

        return {
            "ok": False,
            "error": "chrome_cdp_timeout",
            "profile": name,
            "profile_dir": str(pdir),
            "cdp_port": port,
        }


def profile_status(name: str = DEFAULT_PROFILE_NAME) -> dict[str, Any]:
    pdir = profile_dir(name)
    state = read_profile_state(name)
    port = state.get("cdp_port")
    alive = isinstance(port, int) and port_alive(port)
    has_cookies = any(
        (pdir / rel).is_file()
        for rel in ("Default/Cookies", "Default/Network/Cookies")
    )
    return {
        "profile": name,
        "profile_dir": str(pdir),
        "initialized": (pdir / "Default").is_dir(),
        "has_cookies_db": has_cookies,
        "cdp_port": port if alive else None,
        "running": alive,
        "started_at": state.get("started_at"),
    }
