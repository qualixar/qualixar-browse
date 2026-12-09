"""Lane 2 — 100% Headless NotebookLM Deep Research via `nlm` CLI (Google AI Ultra, $0)."""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from qbrowse.job_store import atomic_write_text, create_job, save_job
from qbrowse.paths import find_nlm


def _run_nlm(args: list[str], timeout: float = 120.0) -> dict[str, Any]:
    nlm = find_nlm()
    if nlm is None:
        return {"ok": False, "returncode": 127, "stdout": "", "stderr": "nlm CLI not found", "error": "nlm_not_installed"}
    try:
        r = subprocess.run([str(nlm), *args], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, check=False)
        return {"ok": r.returncode == 0, "returncode": r.returncode, "stdout": r.stdout or "", "stderr": r.stderr or ""}
    except subprocess.TimeoutExpired:
        return {"ok": False, "returncode": 124, "stdout": "", "stderr": f"timeout_{timeout}s", "error": "nlm_timeout"}
    except OSError as exc:
        return {"ok": False, "returncode": 126, "stdout": "", "stderr": str(exc), "error": f"os_error:{exc}"}


def ensure_nlm_auth() -> dict[str, Any]:
    if find_nlm() is None:
        return {"ok": False, "error": "nlm_not_installed"}
    chk = _run_nlm(["login", "--check"], timeout=18.0)
    if chk["ok"]:
        return {"ok": True, "refreshed": False}
    ref = _run_nlm(["auth", "refresh"], timeout=45.0)
    if ref["ok"]:
        return {"ok": True, "refreshed": True}
    return {
        "ok": False,
        "error": ref.get("error") or "nlm_auth_expired",
        "fix": "Run `nlm login` once in Terminal to re-authenticate NotebookLM.",
        "detail": (ref["stderr"] or ref["stdout"]).strip()[:300],
    }


def run_notebooklm_research(
    query: str,
    *,
    mode: str = "deep",
    title: str | None = None,
    max_wait: int = 420,
    import_cited: bool = True,
) -> dict[str, Any]:
    """Run headless NotebookLM research end-to-end and write report.md to the job store."""
    auth = ensure_nlm_auth()
    if not auth["ok"]:
        return {"ok": False, "lane": "notebooklm", **auth}

    job = create_job("nlm", {"lane": "notebooklm", "query": query, "mode": mode, "title": title})
    t0 = time.monotonic()

    start_args = ["research", "start", query, "--mode", mode, "--source", "web", "--json"]
    if title:
        start_args.extend(["--title", title])
    r = _run_nlm(start_args, timeout=60.0)
    if not r["ok"]:
        job["status"] = "failed"
        job["error"] = (r.get("error") or r["stderr"] or r["stdout"] or "nlm_research_start_failed").strip()[:500]
        save_job(job)
        return {"ok": False, "lane": "notebooklm", **job}

    try:
        start_data = json.loads(r["stdout"])
    except json.JSONDecodeError:
        m_nb = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", r["stdout"])
        start_data = {"notebook_id": m_nb.group(1) if m_nb else None, "raw": r["stdout"].strip()}

    nb_id = start_data.get("notebook_id")
    task_id = start_data.get("task_id")
    job.update({"status": "running", "notebook_id": nb_id, "task_id": task_id})
    save_job(job)

    if not nb_id:
        job["status"] = "failed"
        job["error"] = "missing_notebook_id"
        save_job(job)
        return {"ok": False, "lane": "notebooklm", **job}

    st_args = ["research", "status", nb_id, "--max-wait", str(max_wait), "--json"]
    if task_id:
        st_args.extend(["--task-id", str(task_id)])
    st = _run_nlm(st_args, timeout=float(max_wait + 30))
    if not st["ok"]:
        job["status"] = "failed"
        job["error"] = (st.get("error") or st["stderr"] or st["stdout"] or "nlm_status_failed").strip()[:500]
        save_job(job)
        return {"ok": False, "lane": "notebooklm", **job}

    try:
        st_data = json.loads(st["stdout"])
    except json.JSONDecodeError:
        job["status"] = "failed"
        job["error"] = "nlm_malformed_status_json"
        save_job(job)
        return {"ok": False, "lane": "notebooklm", **job}

    report = st_data.get("report") or ""
    sources = st_data.get("sources") or []
    resolved_task_id = st_data.get("task_id") or task_id
    if report:
        atomic_write_text(Path(job["report_path"]), report)

    imported_count = 0
    if import_cited and resolved_task_id and st_data.get("status") == "completed":
        imp = _run_nlm(["research", "import", nb_id, str(resolved_task_id), "--cited-only", "--json"], timeout=180.0)
        if imp["ok"]:
            try:
                imported_count = int(json.loads(imp["stdout"]).get("imported_count", 0))
            except Exception:
                pass

    job.update(
        {
            "status": "completed" if st_data.get("status") == "completed" else st_data.get("status", "unknown"),
            "sources_found": st_data.get("sources_found", len(sources)),
            "imported_count": imported_count,
            "elapsed_sec": round(time.monotonic() - t0, 1),
            "report_chars": len(report),
        }
    )
    save_job(job)
    return {"ok": job["status"] == "completed", "lane": "notebooklm", **job}
