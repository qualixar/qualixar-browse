"""Canonical paths, URL safety validation, and cross-platform runtime discovery for Qualixar Browse."""

from __future__ import annotations

import os
import platform as _platform
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

APP_NAME = "qualixar-browse"
DEFAULT_PROFILE_NAME = "qualixar-work"
MAC_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
LINUX_CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")

# Chrome flags we strictly forbid so Google sees an ordinary browser (DBSC + Keychain intact).
FORBIDDEN_CHROME_FLAGS = (
    "--enable-automation",
    "--headless",
    "--remote-debugging-pipe",
    "--disable-blink-features",
    "--use-mock-keychain",
)


def validate_http_url(url: str) -> str:
    """Strictly allow only http:// and https:// URLs (blocks file:// and CLI flag injection)."""
    raw = (url or "").strip()
    if not raw or raw.startswith("-"):
        raise ValueError(f"Refused unsafe URL: {raw!r}")
    parts = urlsplit(raw)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise ValueError(f"Only http:// and https:// URLs are allowed, got: {raw!r}")
    return raw


def current_platform() -> str:
    machine = _platform.machine().lower()
    arch = "arm64" if machine in ("arm64", "aarch64") else "x64"
    if sys.platform == "darwin":
        return f"darwin-{arch}"
    if sys.platform.startswith("win"):
        # Windows ARM64 runs win32-x64 binaries cleanly via emulation.
        return "win32-x64"
    return f"linux-{arch}"


def data_dir() -> Path:
    env_home = (os.environ.get("QBROWSE_HOME") or "").strip()
    if env_home:
        base = Path(env_home).expanduser()
    elif sys.platform.startswith("win"):
        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData/Local")
        base = Path(local_app) / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / ".local/share" / APP_NAME
    else:
        xdg = (os.environ.get("XDG_DATA_HOME") or "").strip()
        base = (Path(xdg).expanduser() if xdg else Path.home() / ".local/share") / APP_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def profiles_root() -> Path:
    p = data_dir() / "profiles"
    p.mkdir(parents=True, exist_ok=True)
    return p


def profile_dir(name: str = DEFAULT_PROFILE_NAME) -> Path:
    safe = "".join(c for c in name if c.isalnum() or c in ("-", "_")) or DEFAULT_PROFILE_NAME
    p = profiles_root() / safe
    p.mkdir(parents=True, exist_ok=True)
    return p


def jobs_root() -> Path:
    p = data_dir() / "jobs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def runtimes_dir() -> Path:
    p = data_dir() / "runtimes"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _studio_runtimes_root() -> Path:
    env_dir = (os.environ.get("AGSTUDIO_DATA_DIR") or "").strip()
    if env_dir:
        return Path(env_dir).expanduser() / "runtimes"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/antigravity-studio/runtimes"
    if sys.platform.startswith("win"):
        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData/Local")
        return Path(local_app) / "antigravity-studio/runtimes"
    xdg = (os.environ.get("XDG_DATA_HOME") or "").strip()
    return (Path(xdg).expanduser() if xdg else Path.home() / ".local/share") / "antigravity-studio/runtimes"


def _find_bin(env_var: str, names: list[str], extra_paths: list[Path] | None = None) -> Path | None:
    override = (os.environ.get(env_var) or "").strip()
    if override:
        p = Path(override).expanduser()
        if p.is_file() and os.access(p, os.X_OK):
            return p
    for name in names:
        hit = shutil.which(name)
        if hit:
            return Path(hit)
    for candidate in extra_paths or []:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    return None


def find_lightpanda() -> Path | None:
    managed = [
        runtimes_dir() / "lightpanda" / "lightpanda-aarch64-macos",
        runtimes_dir() / "lightpanda" / "lightpanda-x86_64-linux",
        runtimes_dir() / "lightpanda" / "lightpanda-aarch64-linux",
    ]
    return _find_bin(
        "QBROWSE_LIGHTPANDA_BIN",
        ["lightpanda"],
        [
            *managed,
            Path.home() / ".local/bin/lightpanda",
            Path("/opt/homebrew/bin/lightpanda"),
            Path("/usr/local/bin/lightpanda"),
        ],
    )


def find_obscura() -> Path | None:
    return _find_bin(
        "QBROWSE_OBSCURA_BIN",
        ["obscura"],
        [Path.home() / ".local/bin/obscura", Path("/opt/homebrew/bin/obscura"), Path("/usr/local/bin/obscura")],
    )


def find_agent_browser() -> Path | None:
    ab_names = (
        "agent-browser-darwin-arm64",
        "agent-browser-darwin-x64",
        "agent-browser-linux-x64",
        "agent-browser-linux-arm64",
        "agent-browser-win32-x64.exe",
    )
    managed = [runtimes_dir() / "agent-browser" / "0.45.0" / n for n in ab_names]
    studio = [_studio_runtimes_root() / "agent-browser" / "0.45.0" / n for n in ab_names]
    return _find_bin(
        "QBROWSE_AGENT_BROWSER_BIN",
        ["agent-browser"],
        [*managed, *studio, Path.home() / ".local/bin/agent-browser", Path("/usr/local/bin/agent-browser")],
    )


def find_retrieve() -> Path | None:
    return _find_bin("QBROWSE_RETRIEVE_BIN", ["retrieve"], [Path.home() / ".local/bin/retrieve"])


def find_api_anything() -> Path | None:
    return _find_bin(
        "QBROWSE_API_ANYTHING_BIN",
        ["api-anything"],
        [Path.home() / ".hermes/node/bin/api-anything", Path.home() / ".local/bin/api-anything"],
    )


def find_nlm() -> Path | None:
    return _find_bin("QBROWSE_NLM_BIN", ["nlm"], [Path.home() / ".local/bin/nlm"])


def find_chrome() -> Path | None:
    override = (os.environ.get("QBROWSE_CHROME_BIN") or "").strip()
    if override:
        p = Path(override).expanduser()
        if p.is_file():
            return p
    if sys.platform == "darwin":
        return MAC_CHROME if MAC_CHROME.is_file() else None
    if sys.platform.startswith("win"):
        roots = [os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")]
        for r in roots:
            if not r:
                continue
            cand = Path(r) / "Google" / "Chrome" / "Application" / "chrome.exe"
            if cand.is_file():
                return cand
        return None
    for name in LINUX_CHROME_NAMES:
        hit = shutil.which(name)
        if hit:
            return Path(hit)
    return None
