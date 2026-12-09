"""Tests for one-command agent connection (`qbrowse connect`)."""

from __future__ import annotations

from pathlib import Path

from qbrowse.connect import connect_agents


def test_connect_detected_only_touches_present_hosts(tmp_path: Path) -> None:
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".cursor").mkdir()

    res = connect_agents("detected", home=tmp_path)
    assert res["ok"] is True
    assert set(res["targets"]) == {"claude", "cursor"}
    assert (tmp_path / ".claude" / "skills" / "qualixar-browse" / "SKILL.md").exists()
    assert (tmp_path / ".claude" / "skills" / "qualixar-browse" / "references" / "lanes.md").exists()
    assert (tmp_path / ".cursor" / "rules" / "qualixar-browse.mdc").exists()
    assert not (tmp_path / ".codex").exists()


def test_connect_all_and_uninstall(tmp_path: Path) -> None:
    res = connect_agents("all", home=tmp_path)
    assert res["ok"] is True
    assert (tmp_path / ".gemini" / "config" / "skills" / "qualixar-browse" / "SKILL.md").exists()
    assert (tmp_path / ".agents" / "skills" / "qualixar-browse" / "SKILL.md").exists()
    assert (tmp_path / ".claude" / "skills" / "qualixar-browse" / "SKILL.md").exists()
    assert (tmp_path / ".codex" / "skills" / "qualixar-browse" / "SKILL.md").exists()
    assert (tmp_path / ".gemini" / "skills" / "qualixar-browse" / "SKILL.md").exists()
    assert (tmp_path / ".cursor" / "rules" / "qualixar-browse.mdc").exists()

    removed = connect_agents("all", uninstall=True, home=tmp_path)
    assert removed["ok"] is True
    assert not (tmp_path / ".claude" / "skills" / "qualixar-browse").exists()
    assert not (tmp_path / ".cursor" / "rules" / "qualixar-browse.mdc").exists()


def test_connect_dry_run_writes_nothing(tmp_path: Path) -> None:
    res = connect_agents("antigravity", dry_run=True, home=tmp_path)
    assert res["ok"] is True
    assert res["dry_run"] is True
    assert not (tmp_path / ".gemini").exists()
    assert not (tmp_path / ".agents").exists()
