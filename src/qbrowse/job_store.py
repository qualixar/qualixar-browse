"""Persistent async job store for Qualixar Browse (Gemini Ultra & NotebookLM jobs)."""

from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from qbrowse.paths import jobs_root

_VALID_JOB_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,80}$")


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _validate_job_id(job_id: str) -> str:
    if not isinstance(job_id, str) or not _VALID_JOB_ID_RE.match(job_id):
        raise ValueError(f"Invalid job_id: {job_id!r}")
    root = jobs_root().resolve()
    cand = (root / job_id).resolve()
    if cand.parent != root:
        raise ValueError(f"Path traversal blocked for job_id: {job_id!r}")
    return job_id


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def new_job_id(prefix: str = "job") -> str:
    safe_prefix = re.sub(r"[^a-z0-9]+", "", prefix.lower()) or "job"
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{safe_prefix}-{ts}-{uuid.uuid4().hex[:6]}"


def job_dir(job_id: str, *, create: bool = False) -> Path:
    safe_id = _validate_job_id(job_id)
    d = jobs_root() / safe_id
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def job_meta_path(job_id: str, *, create: bool = False) -> Path:
    return job_dir(job_id, create=create) / "job.json"


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def create_job(kind: str, payload: dict[str, Any]) -> dict[str, Any]:
    jid = new_job_id(kind)
    jdir = job_dir(jid, create=True)
    now = utc_now_iso()
    record = {
        "job_id": jid,
        "kind": kind,
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "job_dir": str(jdir),
        "report_path": str(jdir / "report.md"),
        "log_path": str(jdir / "worker.log"),
        **payload,
    }
    save_job(record)
    return record


def save_job(record: dict[str, Any]) -> dict[str, Any]:
    record["updated_at"] = utc_now_iso()
    mp = job_meta_path(record["job_id"], create=True)
    atomic_write_text(mp, json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    return record


def load_job(job_id: str, *, check_liveness: bool = True) -> dict[str, Any] | None:
    try:
        mp = job_meta_path(job_id, create=False)
    except ValueError:
        return None
    if not mp.is_file():
        return None
    try:
        rec = json.loads(mp.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(rec, dict):
        return None
    if check_liveness and rec.get("status") == "running":
        wpid = rec.get("worker_pid")
        if isinstance(wpid, int) and not _pid_alive(wpid):
            rec["status"] = "failed"
            rec["error"] = rec.get("error") or "worker_exited_unexpectedly"
            save_job(rec)
    return rec


def list_jobs(limit: int = 20) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for child in sorted(jobs_root().iterdir(), reverse=True):
        mp = child / "job.json"
        if mp.is_file():
            try:
                items.append(json.loads(mp.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
        if len(items) >= limit:
            break
    return items
