"""One-command agent skill & rule connector for Qualixar Browse (`qbrowse connect`)."""

from __future__ import annotations

import shutil
from importlib import resources
from pathlib import Path
from typing import Any

SKILL_NAME = "qualixar-browse"

CURSOR_MDC = """---
description: Route web fetches, JS batch scraping, NotebookLM deep research, async Gemini Ultra jobs, and logged-in Chrome reads through Qualixar Browse (qbrowse).
alwaysApply: true
---

# Qualixar Browse (`qbrowse`)

Prefer `qbrowse` over slow raw browser automation for web reading, parallel JS fetching, and deep research:
- Public URL: `qbrowse fetch "<url>"` (Lane 0 HTTP -> auto-escalates to Lane 1 Lightpanda 1.0 headless)
- Parallel batch: `qbrowse fetch-batch <url1> <url2> ...` (or `--file urls.txt`)
- Headless Deep Research: `qbrowse research "<topic>" --engine notebooklm --mode deep`
- Async Gemini Ultra: `qbrowse gemini start "<prompt>" --mode deep-research|task|chat|canvas|image|video|music` (poll/pull with `qbrowse gemini status|pull <id>`)
- Logged-in read / crawl: `qbrowse fetch "<url>" --lane chrome --profile qualixar-work` or `qbrowse crawl "<url>" --checkpoint run.jsonl`
- Interactive warm profile: `qbrowse exec -- <open|snapshot -i|click @eN|fill @eN "txt">`

Fail closed on CAPTCHAs, 2FA, and login walls; never bypass bot checks or publish/post without explicit user approval.
"""


def _read_bundled_files() -> dict[str, str]:
    """Read bundled SKILL.md and references/lanes.md from package data."""
    try:
        root = resources.files("qbrowse").joinpath("bundled_skill")
        skill_md = root.joinpath("SKILL.md").read_text(encoding="utf-8")
        lanes_md = root.joinpath("references").joinpath("lanes.md").read_text(encoding="utf-8")
        return {"SKILL.md": skill_md, "references/lanes.md": lanes_md}
    except Exception:
        # Fallback for editable/source checkouts
        repo_skill = Path(__file__).resolve().parents[2] / "skills" / SKILL_NAME
        return {
            "SKILL.md": (repo_skill / "SKILL.md").read_text(encoding="utf-8"),
            "references/lanes.md": (repo_skill / "references" / "lanes.md").read_text(encoding="utf-8"),
        }


def _target_specs(home: Path) -> dict[str, dict[str, Any]]:
    return {
        "antigravity": {
            "detect": [home / ".gemini" / "config", home / ".gemini" / "antigravity"],
            "skill_dirs": [
                home / ".gemini" / "config" / "skills" / SKILL_NAME,
                home / ".agents" / "skills" / SKILL_NAME,
            ],
        },
        "claude": {
            "detect": [home / ".claude"],
            "skill_dirs": [home / ".claude" / "skills" / SKILL_NAME],
        },
        "codex": {
            "detect": [home / ".codex"],
            "skill_dirs": [
                home / ".codex" / "skills" / SKILL_NAME,
                home / ".agents" / "skills" / SKILL_NAME,
            ],
        },
        "gemini-cli": {
            "detect": [home / ".gemini"],
            "skill_dirs": [home / ".gemini" / "skills" / SKILL_NAME],
        },
        "cursor": {
            "detect": [home / ".cursor"],
            "cursor_rule": home / ".cursor" / "rules" / f"{SKILL_NAME}.mdc",
        },
    }


def _install_skill_dir(dest: Path, files: dict[str, str], *, dry_run: bool) -> dict[str, Any]:
    action = "would_install" if dry_run else "installed"
    if not dry_run:
        if dest.is_symlink():
            dest.unlink()
        elif dest.exists() and dest.is_file():
            dest.unlink()
        (dest / "references").mkdir(parents=True, exist_ok=True)
        for rel, content in files.items():
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
    return {"path": str(dest), "status": action}


def _remove_path(dest: Path, *, dry_run: bool) -> dict[str, Any]:
    if not dest.exists() and not dest.is_symlink():
        return {"path": str(dest), "status": "not_present"}
    if not dry_run:
        if dest.is_symlink() or dest.is_file():
            dest.unlink()
        else:
            shutil.rmtree(dest)
    return {"path": str(dest), "status": "would_remove" if dry_run else "removed"}


def connect_agents(
    target: str = "detected",
    *,
    dry_run: bool = False,
    uninstall: bool = False,
    home: Path | None = None,
) -> dict[str, Any]:
    """Install or remove Qualixar Browse skills/rules for AI coding agents."""
    user_home = (home or Path.home()).expanduser()
    specs = _target_specs(user_home)

    alias_map = {
        "claude-code": "claude",
        "agy": "antigravity",
        "google-antigravity": "antigravity",
    }
    norm_target = alias_map.get(target.lower(), target.lower())

    if norm_target == "all":
        chosen = list(specs.keys())
    elif norm_target == "detected":
        chosen = [
            name
            for name, spec in specs.items()
            if any(p.exists() for p in spec["detect"])
        ]
        if not chosen:
            chosen = ["antigravity"]
    elif norm_target in specs:
        chosen = [norm_target]
    else:
        return {
            "ok": False,
            "error": "unknown_target",
            "target": target,
            "supported": ["detected", "all", *specs.keys()],
        }

    files = {} if uninstall else _read_bundled_files()
    seen_paths: set[str] = set()
    results: dict[str, list[dict[str, Any]]] = {}

    for name in chosen:
        spec = specs[name]
        entries: list[dict[str, Any]] = []
        for sdir in spec.get("skill_dirs", []):
            key = str(sdir)
            if key in seen_paths:
                continue
            seen_paths.add(key)
            if uninstall:
                entries.append(_remove_path(sdir, dry_run=dry_run))
            else:
                entries.append(_install_skill_dir(sdir, files, dry_run=dry_run))
        crule: Path | None = spec.get("cursor_rule")
        if crule is not None:
            key = str(crule)
            if key not in seen_paths:
                seen_paths.add(key)
                if uninstall:
                    entries.append(_remove_path(crule, dry_run=dry_run))
                else:
                    if not dry_run:
                        crule.parent.mkdir(parents=True, exist_ok=True)
                        crule.write_text(CURSOR_MDC, encoding="utf-8")
                    entries.append(
                        {"path": str(crule), "status": "would_install" if dry_run else "installed"}
                    )
        results[name] = entries

    return {
        "ok": True,
        "action": "uninstall" if uninstall else "connect",
        "dry_run": dry_run,
        "targets": chosen,
        "results": results,
    }
