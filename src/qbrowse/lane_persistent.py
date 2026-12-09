"""Lane 4 — Persistent real-Chrome & Patchright lane (`$0`, Apple Silicon DBSC + Keychain safe).

Always attaches over CDP to the serialized, lock-protected Chrome managed by `launch_profile_chrome`
(never spawns a competing `launch_persistent_context` with `--remote-debugging-pipe`).
"""

from __future__ import annotations

import json
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from qbrowse.paths import DEFAULT_PROFILE_NAME, profile_dir, validate_http_url
from qbrowse.profiles import launch_profile_chrome

CHALLENGE_RE = re.compile(
    r"(accounts\.google\.com/v3/signin|instagram\.com/accounts/login|x\.com/i/flow/login|"
    r"linkedin\.com/(authwall|login|checkpoint)|facebook\.com/(login|checkpoint)|"
    r"just a moment|verify it'?s you|unusual traffic|confirm you'?re human|"
    r"challenge_required|suspicious login|captcha)",
    re.IGNORECASE,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _load_seen_keys(checkpoint: Path) -> set[str]:
    seen: set[str] = set()
    if not checkpoint.is_file():
        return seen
    for line in checkpoint.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and obj.get("key"):
                seen.add(str(obj["key"]))
        except json.JSONDecodeError:
            continue
    return seen


def fetch_persistent_chrome(
    url: str,
    *,
    profile: str = DEFAULT_PROFILE_NAME,
    wait_sec: float = 4.0,
    max_chars: int = 60000,
) -> dict[str, Any]:
    """Fetch an authenticated URL over CDP via Patchright attached to the shared real Chrome profile."""
    from patchright.sync_api import sync_playwright

    t0 = time.monotonic()
    try:
        safe_url = validate_http_url(url)
    except ValueError as exc:
        return {"ok": False, "lane": "chrome", "url": url, "error": str(exc)}

    launched = launch_profile_chrome(profile)
    if not launched.get("ok"):
        return {"ok": False, "lane": "chrome", **launched}

    cdp_port = int(launched["cdp_port"])
    pdir = profile_dir(profile)

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{cdp_port}")
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()
        page = ctx.new_page()
        try:
            page.goto(safe_url, wait_until="domcontentloaded", timeout=45000)
            time.sleep(wait_sec)
            final_url = page.url
            title = page.title()
            body = page.evaluate("() => (document.body ? (document.body.innerText || document.body.textContent || '') : '').trim()")

            if CHALLENGE_RE.search(final_url) or CHALLENGE_RE.search(title) or CHALLENGE_RE.search(body[:3500]):
                shot = str(pdir / "last-challenge.png")
                page.screenshot(path=shot)
                return {
                    "ok": False,
                    "lane": "chrome",
                    "status": "needs_human_action",
                    "url": final_url,
                    "title": title,
                    "screenshot": shot,
                    "error": "login_or_challenge_detected",
                    "fix": f"Complete login/check manually in Chrome via `qbrowse profile setup {profile}`.",
                    "elapsed_ms": int((time.monotonic() - t0) * 1000),
                }

            return {
                "ok": True,
                "lane": "chrome",
                "profile": profile,
                "attached_cdp": True,
                "url": final_url,
                "title": title,
                "content": body[:max_chars],
                "content_length": len(body),
                "elapsed_ms": int((time.monotonic() - t0) * 1000),
            }
        finally:
            page.close()


def crawl_persistent_scroll(
    url: str,
    *,
    checkpoint_path: str,
    profile: str = DEFAULT_PROFILE_NAME,
    selector: str = "a[href*='/p/'], a[href*='/reel/'], article",
    max_items: int = 100,
    max_minutes: float = 30.0,
    min_delay_sec: float = 2.5,
    max_delay_sec: float = 5.5,
) -> dict[str, Any]:
    """Human-paced, checkpointed, resumable long-running reader over an authenticated feed.

    Fail-closed: immediately pauses and saves checkpoint on any login wall, challenge, or CAPTCHA.
    Strictly read/extract only (never likes, follows, comments, or bypasses challenges).
    """
    from patchright.sync_api import sync_playwright

    try:
        safe_url = validate_http_url(url)
    except ValueError as exc:
        return {"ok": False, "lane": "chrome", "url": url, "error": str(exc)}

    launched = launch_profile_chrome(profile)
    if not launched.get("ok"):
        return {"ok": False, "lane": "chrome", **launched}

    cdp_port = int(launched["cdp_port"])
    cp = Path(checkpoint_path).expanduser().resolve()
    cp.parent.mkdir(parents=True, exist_ok=True)
    seen = _load_seen_keys(cp)
    initial_count = len(seen)
    added = 0
    stagnant_rounds = 0
    deadline = time.monotonic() + (max_minutes * 60.0)

    extract_js = """(sel) => {
      const nodes = Array.from(document.querySelectorAll(sel));
      return nodes.map((el) => {
        const postLink = el.tagName === 'A'
          ? el
          : (el.querySelector("a[href*='/p/'], a[href*='/reel/'], a[href*='/status/'], a[href*='/posts/'], a[href]"));
        const href = postLink ? postLink.href : '';
        const text = (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 1000);
        const img = el.querySelector('img');
        const alt = img ? (img.alt || '').trim().slice(0, 300) : '';
        const key = href || text.slice(0, 120);
        return { key, href, text, alt };
      }).filter(x => x.key);
    }"""

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{cdp_port}")
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()
        page = ctx.new_page()
        try:
            page.goto(safe_url, wait_until="domcontentloaded", timeout=45000)
            time.sleep(3.5)

            with cp.open("a", encoding="utf-8") as out_f:
                while time.monotonic() < deadline and len(seen) < max_items:
                    try:
                        cur_url = page.url
                        title = page.title()
                        body_head = page.evaluate("() => (document.body ? (document.body.innerText || '') : '').slice(0, 2500)")
                    except Exception as exc:
                        out_f.flush()
                        return {
                            "ok": False,
                            "status": "interrupted",
                            "lane": "chrome",
                            "error": str(exc),
                            "checkpoint": str(cp),
                            "total_saved": len(seen),
                            "added_this_run": added,
                        }

                    if CHALLENGE_RE.search(cur_url) or CHALLENGE_RE.search(title) or CHALLENGE_RE.search(body_head):
                        shot = str(cp.with_suffix(".challenge.png"))
                        page.screenshot(path=shot)
                        return {
                            "ok": False,
                            "status": "paused_challenge",
                            "lane": "chrome",
                            "url": cur_url,
                            "checkpoint": str(cp),
                            "screenshot": shot,
                            "total_saved": len(seen),
                            "added_this_run": added,
                            "message": "Login wall or security check detected; paused safely. Resolve manually and re-run to resume.",
                        }

                    try:
                        items = page.evaluate(extract_js, selector)
                    except Exception as exc:
                        out_f.flush()
                        return {
                            "ok": False,
                            "status": "interrupted",
                            "lane": "chrome",
                            "error": str(exc),
                            "checkpoint": str(cp),
                            "total_saved": len(seen),
                            "added_this_run": added,
                        }

                    round_new = 0
                    for item in items:
                        k = str(item["key"])
                        if k in seen:
                            continue
                        seen.add(k)
                        item["observed_at"] = _utc_now()
                        item["source_url"] = cur_url
                        out_f.write(json.dumps(item, ensure_ascii=False) + "\n")
                        added += 1
                        round_new += 1
                        if len(seen) >= max_items:
                            break
                    out_f.flush()

                    if round_new == 0:
                        stagnant_rounds += 1
                        if stagnant_rounds >= 5:
                            break
                    else:
                        stagnant_rounds = 0

                    scroll_px = random.randint(650, 1150)
                    page.evaluate(f"() => window.scrollBy(0, {scroll_px})")
                    time.sleep(random.uniform(min_delay_sec, max_delay_sec))

            return {
                "ok": True,
                "status": "completed",
                "lane": "chrome",
                "profile": profile,
                "checkpoint": str(cp),
                "previously_saved": initial_count,
                "added_this_run": added,
                "total_saved": len(seen),
            }
        finally:
            page.close()
