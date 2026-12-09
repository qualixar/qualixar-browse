"""Health & readiness diagnostics across all 5 Qualixar Browse lanes."""

from __future__ import annotations

import os
import subprocess
from typing import Any

from qbrowse import __version__
from qbrowse.paths import (
    DEFAULT_PROFILE_NAME,
    current_platform,
    find_agent_browser,
    find_api_anything,
    find_chrome,
    find_lightpanda,
    find_nlm,
    find_obscura,
    find_retrieve,
)
from qbrowse.profiles import profile_status
from qbrowse.setup_runtimes import LIGHTPANDA_BINARIES


def _cmd_version(cmd: list[str], *, env_extra: dict[str, str] | None = None, timeout: float = 8.0) -> str | None:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, check=False)
        out = (r.stdout or r.stderr or "").strip()
        return out.splitlines()[0] if out else None
    except (OSError, subprocess.SubprocessError):
        return None


def run_doctor(profile: str = DEFAULT_PROFILE_NAME) -> dict[str, Any]:
    plat = current_platform()
    lp = find_lightpanda()
    ob = find_obscura()
    ab = find_agent_browser()
    nlm = find_nlm()
    chrome = find_chrome()
    retrieve = find_retrieve()
    api_any = find_api_anything()

    lp_ver = _cmd_version([str(lp), "version"], env_extra={"LIGHTPANDA_DISABLE_TELEMETRY": "true"}) if lp else None
    ab_ver = _cmd_version([str(ab), "--version"]) if ab else None

    nlm_ok = False
    nlm_note = "nlm CLI not found"
    if nlm:
        try:
            r = subprocess.run([str(nlm), "login", "--check"], capture_output=True, text=True, timeout=18, check=False)
            nlm_ok = r.returncode == 0
            nlm_note = (r.stdout or r.stderr or "").strip()[:200]
        except (OSError, subprocess.TimeoutExpired) as exc:
            nlm_ok = False
            nlm_note = f"check timed out or failed: {exc}"

    patchright_ver: str | None = None
    try:
        import patchright  # type: ignore

        patchright_ver = getattr(patchright, "__version__", "installed")
    except Exception:
        patchright_ver = None

    pstat = profile_status(profile)
    lp_supported = plat in LIGHTPANDA_BINARIES

    lanes = {
        "lane0_http": {
            "ready": True,
            "retrieve": str(retrieve) if retrieve else None,
            "api_anything": str(api_any) if api_any else None,
        },
        "lane1_lightpanda": {
            "ready": lp is not None,
            "supported_on_platform": lp_supported,
            "bin": str(lp) if lp else None,
            "version": lp_ver,
            "telemetry_disabled": True,
            "optional_obscura": str(ob) if ob else None,
        },
        "lane2_notebooklm": {
            "ready": bool(nlm and nlm_ok),
            "bin": str(nlm) if nlm else None,
            "auth_valid": nlm_ok,
            "note": nlm_note,
            "fix": None if nlm_ok else "Run: nlm auth refresh (or nlm login)",
        },
        "lane3_gemini_async": {
            "ready": bool(ab and chrome),
            "agent_browser": str(ab) if ab else None,
            "agent_browser_version": ab_ver,
            "chrome": str(chrome) if chrome else None,
            "profile": pstat,
        },
        "lane4_persistent_patchright": {
            "ready": bool(patchright_ver and chrome),
            "patchright_version": patchright_ver,
            "chrome": str(chrome) if chrome else None,
            "profile": pstat,
        },
    }

    # On platforms without a pinned Lightpanda build (Windows, Intel Mac), Lane 1 is optional.
    lp_ok_for_core = lanes["lane1_lightpanda"]["ready"] or not lp_supported
    core_ok = (
        lp_ok_for_core
        and lanes["lane3_gemini_async"]["ready"]
        and lanes["lane4_persistent_patchright"]["ready"]
    )
    return {
        "ok": core_ok,
        "service": "qualixar-browse",
        "version": __version__,
        "platform": plat,
        "budget": "$0",
        "lanes": lanes,
        "next_step": (
            f"Run `qbrowse profile setup {profile}` once to sign in to Google Ultra & social accounts."
            if core_ok and not pstat["has_cookies_db"]
            else None
        ),
    }
