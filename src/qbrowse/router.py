"""Smart automatic hybrid lane router for Qualixar Browse (`qbrowse`)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

from qbrowse.lane_http import fetch_http
from qbrowse.lane_lightpanda import fetch_lightpanda, fetch_obscura
from qbrowse.lane_persistent import fetch_persistent_chrome
from qbrowse.paths import DEFAULT_PROFILE_NAME

AUTH_DOMAINS = (
    "gemini.google.com",
    "studio.youtube.com",
    "mail.google.com",
    "drive.google.com",
    "docs.google.com",
    "flow.google.com",
    "labs.google",
    "instagram.com",
    "www.instagram.com",
    "x.com",
    "twitter.com",
    "linkedin.com",
    "www.linkedin.com",
    "facebook.com",
    "www.facebook.com",
    "m.facebook.com",
    "reddit.com",
    "www.reddit.com",
    "chatgpt.com",
    "chat.openai.com",
)


def is_auth_domain(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    # Keep public Reddit JSON endpoints on ultra-fast Lane 0 HTTP.
    if (host == "reddit.com" or host.endswith(".reddit.com")) and parsed.path.rstrip("/").endswith(".json"):
        return False
    return any(host == d or host.endswith("." + d) for d in AUTH_DOMAINS)


def smart_fetch(
    url: str,
    *,
    lane: str = "auto",
    dump: str = "markdown",
    profile: str = DEFAULT_PROFILE_NAME,
) -> dict[str, Any]:
    """Route a URL through the fastest `$0` lane capable of reading it cleanly."""
    if lane == "http":
        return fetch_http(url)
    if lane == "lightpanda":
        return fetch_lightpanda([url], dump=dump)
    if lane == "obscura":
        return fetch_obscura(url)
    if lane == "chrome":
        return fetch_persistent_chrome(url, profile=profile)

    # Auto routing:
    # 1. Known auth/logged-in domains go straight to persistent Chrome (Lane 4).
    if is_auth_domain(url):
        res = fetch_persistent_chrome(url, profile=profile)
        res["routed_reason"] = "auth_domain"
        return res

    # 2. Try Lane 0 (Direct HTTP, <0.5s, 0 MB browser).
    r0 = fetch_http(url)
    if r0.get("ok") and not r0.get("needs_js_escalation"):
        r0["routed_reason"] = "static_http_ok"
        return r0

    # 3. Escalate to Lane 1 (Lightpanda 1.0 headless V8, ~55 MB).
    r1 = fetch_lightpanda([url], dump=dump)
    r1["escalated_from"] = "http"
    r1["http_reason"] = r0.get("error") or ("thin_or_js_shell" if r0.get("needs_js_escalation") else None)
    if r1.get("ok"):
        r1["routed_reason"] = "js_escalated_to_lightpanda"
        return r1

    # 4. Return Lightpanda failure with clean hint (do not silently pop Chrome on public URL unless asked).
    r1["hint"] = f"Retry with `qbrowse fetch '{url}' --lane chrome --profile {profile}` if site requires login or full Chrome rendering."
    return r1
