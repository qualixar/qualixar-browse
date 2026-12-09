"""Lane 3 — Async Gemini Ultra Bridge (Deep Research, Task, Chat & Creative Modes).

Fires jobs in a detached background worker on its own dedicated tab inside `qualixar-work`
Chrome so Antigravity, Claude Code, and Codex keep working in parallel without blocking or
copy-pasting. Fail-closed on Google sign-in / CAPTCHA challenges (never bypasses challenges).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from qbrowse.job_store import atomic_write_text, create_job, load_job, save_job
from qbrowse.paths import DEFAULT_PROFILE_NAME, find_agent_browser
from qbrowse.profiles import launch_profile_chrome

GEMINI_URL = "https://gemini.google.com/app"
CHALLENGE_RE = re.compile(
    r"(accounts\.google\.com|sign in to continue|verify it'?s you|unusual traffic|captcha)",
    re.IGNORECASE,
)
TRANSIENT_ERR_RE = re.compile(r"i seem to be encountering an error", re.IGNORECASE)


def _ab(
    port: int,
    *args: str,
    timeout: float = 45.0,
    pin_tab: bool = True,
    session: str | None = None,
) -> dict[str, Any]:
    ab = find_agent_browser()
    if ab is None:
        return {"ok": False, "error": "agent_browser_missing"}
    sess = re.sub(r"[^a-zA-Z0-9_-]+", "-", session or f"qbrowse-cdp-{port}")
    cmd = [str(ab), "--session", sess, "--cdp", str(port), "--idle-timeout", "10m", "--json"]
    if pin_tab:
        cmd.append("--pin-tab")
    cmd.extend(args)
    try:
        r = subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "timeout", "cmd": list(args)}
    except OSError as exc:
        return {"ok": False, "error": f"os_error:{exc}", "cmd": list(args)}
    raw = (r.stdout or "").strip()
    try:
        data = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        data = {"raw": raw}
    if r.returncode != 0:
        return {"ok": False, "error": (r.stderr or raw or "ab_failed").strip()[:400], "data": data}
    return {"ok": True, "data": data}


def _unwrap(res: dict[str, Any]) -> dict[str, Any]:
    """Unwrap agent-browser `--json` envelope: `{ok, data: {success, data: {...}}}`."""
    data = res.get("data")
    if isinstance(data, dict) and isinstance(data.get("data"), dict):
        return data["data"]
    if isinstance(data, dict):
        return data
    return {}


def _find_ref(snapshot_text: str, role: str, name_substr: str) -> str | None:
    """Locate an `@eN` ref from agent-browser accessibility snapshot text."""
    pat = re.compile(
        rf"{re.escape(role)}\s+\"[^\"]*{re.escape(name_substr)}[^\"]*\"[^\n]*\[ref=(e\d+)\]",
        re.IGNORECASE,
    )
    m = pat.search(snapshot_text)
    if m:
        return f"@{m.group(1)}"
    for line in snapshot_text.splitlines():
        if role.lower() in line.lower() and name_substr.lower() in line.lower():
            rm = re.search(r"ref=(e\d+)|@(e\d+)", line)
            if rm:
                return f"@{rm.group(1) or rm.group(2)}"
    return None


def _find_ref_in_res(res: dict[str, Any], role: str, name_substr: str) -> str | None:
    """Prefer structured `refs` dict from agent-browser 0.45+, falling back to snapshot text."""
    inner = _unwrap(res)
    refs = inner.get("refs")
    if isinstance(refs, dict):
        role_l = role.lower()
        sub_l = name_substr.lower()
        for ref_id, info in refs.items():
            if not isinstance(info, dict):
                continue
            r = str(info.get("role") or "").lower()
            n = str(info.get("name") or "").lower()
            if r == role_l and sub_l in n:
                return f"@{ref_id}" if not str(ref_id).startswith("@") else str(ref_id)
    return _find_ref(_snapshot_str(res), role, name_substr)


def _snapshot_str(res: dict[str, Any]) -> str:
    inner = _unwrap(res)
    for k in ("snapshot", "result", "tree", "text", "raw"):
        val = inner.get(k)
        if isinstance(val, str):
            return val
    data = res.get("data")
    if isinstance(data, str):
        return data
    return json.dumps(inner or data or {})


def _page_signal_text(port: int, snap_res: dict[str, Any], worker_sess: str) -> str:
    """Combine origin URL, snapshot text, and page body snippet so challenges/errors are never missed."""
    inner = _unwrap(snap_res)
    origin = str(inner.get("origin") or "")
    body_res = _ab(port, "eval", "(document.body?.textContent || '').slice(0, 3500)", timeout=15.0, session=worker_sess)
    body = _snapshot_str(body_res) if body_res.get("ok") else ""
    return f"{origin}\n{_snapshot_str(snap_res)}\n{body}"


def start_gemini_job(
    prompt: str,
    *,
    mode: str = "deep-research",
    model: str = "neon",
    profile: str = DEFAULT_PROFILE_NAME,
    cdp_port: int | None = None,
    max_wait_sec: int = 2700,
) -> dict[str, Any]:
    """Queue a Gemini Ultra job and launch a detached background worker immediately."""
    if find_agent_browser() is None:
        return {"ok": False, "lane": "gemini", "error": "agent_browser_missing"}

    # Write status='running' BEFORE spawning worker so parent and child never race on job.json.
    job = create_job(
        "gemini",
        {
            "lane": "gemini",
            "status": "running",
            "mode": mode,
            "model": model,
            "profile": profile,
            "cdp_port": cdp_port,
            "prompt": prompt,
            "max_wait_sec": max_wait_sec,
            "attempts": 0,
            "thread_url": None,
        },
    )

    with open(job["log_path"], "a", encoding="utf-8") as log_f:
        proc = subprocess.Popen(
            [sys.executable, "-m", "qbrowse.cli", "_gemini-worker", job["job_id"]],
            stdin=subprocess.DEVNULL,
            stdout=log_f,
            stderr=log_f,
            start_new_session=True,
        )

    return {
        "ok": True,
        "lane": "gemini",
        "job_id": job["job_id"],
        "worker_pid": proc.pid,
        "status": "running",
        "mode": mode,
        "model": model,
        "profile": profile,
        "report_path": job["report_path"],
        "log_path": job["log_path"],
        "next_step": f"Keep working in parallel. Check with `qbrowse gemini status {job['job_id']}` or `qbrowse gemini pull {job['job_id']}`.",
    }


def _extract_report_js() -> str:
    return (
        "(() => {"
        "  const url = location.href;"
        "  const title = document.title;"
        "  const drNodes = Array.from(document.querySelectorAll('deep-research-report, .deep-research-content, immersive-panel'));"
        "  const msgNodes = Array.from(document.querySelectorAll('message-content'));"
        "  const containers = drNodes.length ? drNodes : msgNodes;"
        "  const parts = [];"
        "  for (const c of containers) {"
        "    const blocks = Array.from(c.querySelectorAll('h1, h2, h3, h4, p, li, pre, blockquote'));"
        "    let t = '';"
        "    if (blocks.length) {"
        "      t = blocks.map(b => {"
        "        const s = (b.textContent || '').replace(/\\s+/g, ' ').trim();"
        "        if (!s) return '';"
        "        const tag = b.tagName.toLowerCase();"
        "        if (tag === 'li') return '- ' + s;"
        "        if (tag.startsWith('h')) return '## ' + s;"
        "        return s;"
        "      }).filter(Boolean).join('\\n\\n');"
        "    } else {"
        "      t = (c.textContent || '').trim();"
        "    }"
        "    if (t) parts.push(t);"
        "  }"
        "  const text = parts.join('\\n\\n---\\n\\n').trim();"
        "  const links = Array.from(document.querySelectorAll('message-content a[href^=\"http\"], deep-research-report a[href^=\"http\"]'))"
        "    .map(a => ({text: (a.textContent || '').trim(), href: a.href}))"
        "    .filter(x => x.href && !x.href.includes('gemini.google.com') && !x.href.includes('accounts.google.com'));"
        "  return JSON.stringify({"
        "    url, title,"
        "    has_deep_report: drNodes.length > 0,"
        "    response_count: parts.length,"
        "    text,"
        "    links: links.slice(0, 80)"
        "  });"
        "})()"
    )


def run_gemini_worker(job_id: str) -> int:
    """Detached background state machine for Gemini Ultra Deep Research / Task / Chat / Creative modes."""
    job = load_job(job_id, check_liveness=False)
    if job is None:
        return 1

    job["worker_pid"] = os.getpid()
    save_job(job)

    port = job.get("cdp_port")
    if not isinstance(port, int):
        launched = launch_profile_chrome(job.get("profile", DEFAULT_PROFILE_NAME), start_urls=[GEMINI_URL])
        if not launched.get("ok"):
            job["status"] = "failed"
            job["error"] = launched.get("error", "chrome_launch_failed")
            job["detail"] = launched.get("message")
            save_job(job)
            return 1
        port = int(launched["cdp_port"])
        job["cdp_port"] = port
        save_job(job)

    mode = job.get("mode", "deep-research")
    prompt = job["prompt"]
    max_wait = int(job.get("max_wait_sec", 2700))
    worker_sess = f"qbrowse-{job_id}"
    tab_opened = False

    try:
        for attempt in (1, 2):
            job["attempts"] = attempt
            job["stage"] = "opening_gemini"
            save_job(job)

            # Open an isolated new tab so concurrent jobs never hijack each other's active tab.
            if not tab_opened:
                op = _ab(port, "tab", "new", GEMINI_URL, timeout=45.0, session=worker_sess)
                if not op["ok"]:
                    op = _ab(port, "open", GEMINI_URL, timeout=45.0, session=worker_sess)
                tab_opened = op["ok"]
            else:
                op = _ab(port, "open", GEMINI_URL, timeout=45.0, session=worker_sess)

            if not op["ok"]:
                job["status"] = "failed"
                job["error"] = op.get("error")
                save_job(job)
                return 1

            time.sleep(3.0)
            snap_res = _ab(port, "snapshot", "-i", session=worker_sess)
            signals = _page_signal_text(port, snap_res, worker_sess)

            if CHALLENGE_RE.search(signals):
                shot_path = str(Path(job["job_dir"]) / "challenge.png")
                _ab(port, "screenshot", shot_path, session=worker_sess)
                job["status"] = "needs_human_login"
                job["error"] = "google_login_or_challenge_detected"
                job["screenshot"] = shot_path
                job["detail"] = f"Sign in manually via `qbrowse profile setup {job.get('profile')}` and re-run."
                save_job(job)
                return 2

            # Select mode (fail-closed if a requested non-chat mode's control is not found).
            tool_label_map = {
                "canvas": ("Canvas",),
                "image": ("Create images", "Image", "Nano Banana"),
                "video": ("Create videos", "Videos", "Veo"),
                "music": ("Music", "Create music"),
            }
            if mode == "task":
                task_ref = _find_ref_in_res(snap_res, "button", "Task")
                if not task_ref:
                    job["status"] = "failed"
                    job["error"] = "tool_not_found:task"
                    save_job(job)
                    return 1
                _ab(port, "click", task_ref, session=worker_sess)
                time.sleep(1.0)
            elif mode == "deep-research":
                tools_ref = _find_ref_in_res(snap_res, "button", "Upload & tools")
                dr_ref = None
                if tools_ref:
                    _ab(port, "click", tools_ref, session=worker_sess)
                    time.sleep(0.8)
                    s2_res = _ab(port, "snapshot", "-i", session=worker_sess)
                    more_ref = _find_ref_in_res(s2_res, "menuitem", "More tools")
                    if more_ref:
                        _ab(port, "click", more_ref, session=worker_sess)
                        time.sleep(0.6)
                        _ab(port, "press", "ArrowRight", session=worker_sess)
                        time.sleep(0.6)
                    s3_res = _ab(port, "snapshot", "-i", session=worker_sess)
                    dr_ref = _find_ref_in_res(s3_res, "menuitemcheckbox", "Deep research") or _find_ref_in_res(
                        s3_res, "menuitem", "Deep research"
                    )
                if not dr_ref:
                    job["status"] = "failed"
                    job["error"] = "tool_not_found:deep-research"
                    save_job(job)
                    return 1
                _ab(port, "click", dr_ref, session=worker_sess)
                time.sleep(0.8)
            elif mode in tool_label_map:
                tools_ref = _find_ref_in_res(snap_res, "button", "Upload & tools")
                chosen = None
                if tools_ref:
                    _ab(port, "click", tools_ref, session=worker_sess)
                    time.sleep(0.8)
                    s2_res = _ab(port, "snapshot", "-i", session=worker_sess)
                    for label in tool_label_map[mode]:
                        chosen = (
                            _find_ref_in_res(s2_res, "menuitemcheckbox", label)
                            or _find_ref_in_res(s2_res, "menuitem", label)
                            or _find_ref_in_res(s2_res, "button", label)
                        )
                        if chosen:
                            break
                if not chosen:
                    _ab(port, "press", "Escape", session=worker_sess)
                    job["status"] = "failed"
                    job["error"] = f"tool_not_found:{mode}"
                    save_job(job)
                    return 1
                _ab(port, "click", chosen, session=worker_sess)
                time.sleep(0.8)

            snap_prompt_res = _ab(port, "snapshot", "-i", session=worker_sess)
            box_ref = _find_ref_in_res(snap_prompt_res, "textbox", "Enter a prompt for Gemini")
            if not box_ref:
                job["status"] = "failed"
                job["error"] = "composer_not_found"
                save_job(job)
                return 1

            # Prefix leading-dash prompts safely so agent-browser never parses them as CLI flags.
            safe_prompt = f" {prompt}" if prompt.startswith("-") else prompt
            _ab(port, "fill", box_ref, safe_prompt, session=worker_sess)
            time.sleep(0.4)
            # Wake Angular Quill's input model with a real keystroke, then submit with Enter.
            _ab(port, "type", box_ref, " ", session=worker_sess)
            time.sleep(0.4)
            _ab(port, "press", "Enter", session=worker_sess)

            job["stage"] = "submitted_waiting"
            save_job(job)

            deadline = time.monotonic() + max_wait
            plan_clicked = False
            retried_transient = False
            min_chars = 300 if mode == "deep-research" else 40
            last_text_len = -1
            stable_polls = 0

            while time.monotonic() < deadline:
                time.sleep(6.0 if mode != "deep-research" else 10.0)
                s_now_res = _ab(port, "snapshot", "-i", session=worker_sess)
                s_signals = _page_signal_text(port, s_now_res, worker_sess)

                if CHALLENGE_RE.search(s_signals):
                    shot_path = str(Path(job["job_dir"]) / "challenge.png")
                    _ab(port, "screenshot", shot_path, session=worker_sess)
                    job["status"] = "needs_human_login"
                    job["screenshot"] = shot_path
                    save_job(job)
                    return 2

                if TRANSIENT_ERR_RE.search(s_signals):
                    if attempt == 1:
                        job["stage"] = "transient_error_retrying"
                        save_job(job)
                        retried_transient = True
                        break
                    job["status"] = "failed"
                    job["error"] = "gemini_transient_error_twice"
                    save_job(job)
                    return 1

                if mode == "deep-research" and not plan_clicked:
                    start_ref = _find_ref_in_res(s_now_res, "button", "Start research")
                    if start_ref:
                        _ab(port, "click", start_ref, session=worker_sess)
                        plan_clicked = True
                        job["stage"] = "researching"
                        save_job(job)
                        continue

                stop_ref = _find_ref_in_res(s_now_res, "button", "Stop response")
                if stop_ref is not None:
                    stable_polls = 0
                    continue

                if plan_clicked or mode != "deep-research":
                    ev = _ab(port, "eval", _extract_report_js(), session=worker_sess)
                    raw_payload = _snapshot_str(ev)
                    try:
                        extracted = json.loads(raw_payload) if raw_payload.startswith("{") else {}
                    except json.JSONDecodeError:
                        extracted = {}

                    text = (extracted.get("text") or "").strip()
                    resp_count = int(extracted.get("response_count") or 0)
                    # For Deep Research, require the actual report container or Export button (never exit on the Plan card).
                    if mode == "deep-research":
                        has_export = (
                            _find_ref_in_res(s_now_res, "button", "Export") is not None
                            or _find_ref_in_res(s_now_res, "button", "Share & export") is not None
                        )
                        if not (extracted.get("has_deep_report") or has_export):
                            continue

                    if resp_count > 0 and len(text) >= min_chars:
                        has_done_btn = (
                            _find_ref_in_res(s_now_res, "button", "Copy") is not None
                            or _find_ref_in_res(s_now_res, "button", "Good response") is not None
                        )
                        if len(text) == last_text_len:
                            stable_polls += 1
                        else:
                            last_text_len = len(text)
                            stable_polls = 0
                        if not (has_done_btn or stable_polls >= 1):
                            continue

                        md_lines = [
                            f"# {extracted.get('title') or 'Gemini Ultra Report'}",
                            "",
                            f"- **Job ID:** `{job_id}`",
                            f"- **Mode:** `{mode}`",
                            f"- **Thread URL:** {extracted.get('url') or ''}",
                            "",
                            "---",
                            "",
                            text,
                        ]
                        links = extracted.get("links") or []
                        if links:
                            md_lines.extend(["", "---", "", "## Extracted Links"])
                            for lk in links:
                                md_lines.append(f"- [{lk.get('text') or lk.get('href')}]({lk.get('href')})")

                        atomic_write_text(Path(job["report_path"]), "\n".join(md_lines) + "\n")
                        job.update(
                            {
                                "status": "completed",
                                "stage": "done",
                                "thread_url": extracted.get("url"),
                                "report_chars": len(text),
                                "links_count": len(links),
                            }
                        )
                        save_job(job)
                        return 0

            if retried_transient:
                continue

            job["status"] = "timed_out"
            job["error"] = f"exceeded_max_wait_{max_wait}s"
            save_job(job)
            return 1

        return 1
    finally:
        # Clean up dedicated tab so repeated jobs never leak tabs in qualixar-work Chrome.
        if tab_opened:
            _ab(port, "tab", "close", timeout=10.0, session=worker_sess)


def pull_gemini_job(job_id: str) -> dict[str, Any]:
    job = load_job(job_id)
    if job is None:
        return {"ok": False, "error": "job_not_found", "job_id": job_id}
    rp = Path(job["report_path"])
    content = rp.read_text(encoding="utf-8") if rp.is_file() else ""
    return {
        "ok": job.get("status") == "completed" and bool(content),
        **job,
        "report": content,
    }
