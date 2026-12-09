"""Unit tests for Qualixar Browse routing, security guards, job store, and CLI."""

from __future__ import annotations

from pathlib import Path

import pytest

from qbrowse import cli, job_store, paths, router, setup_runtimes


def test_router_sends_authenticated_domains_to_chrome() -> None:
    assert router.is_auth_domain("https://gemini.google.com/app") is True
    assert router.is_auth_domain("https://studio.youtube.com/channel/UC_EXAMPLE_CHANNEL") is True
    assert router.is_auth_domain("https://www.instagram.com/example/") is True
    assert router.is_auth_domain("https://docs.python.org/3/") is False


def test_url_validation_blocks_file_and_flag_injection() -> None:
    assert paths.validate_http_url("https://example.com/a") == "https://example.com/a"
    with pytest.raises(ValueError):
        paths.validate_http_url("file:///etc/passwd")
    with pytest.raises(ValueError):
        paths.validate_http_url("--headless")
    with pytest.raises(ValueError):
        paths.validate_http_url("javascript:alert(1)")


def test_job_store_blocks_path_traversal_without_creating_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QBROWSE_HOME", str(tmp_path))
    assert job_store.load_job("../../evil") is None
    assert not (tmp_path / "evil").exists()
    rec = job_store.create_job("gemini", {"prompt": "hello"})
    loaded = job_store.load_job(rec["job_id"])
    assert loaded is not None and loaded["job_id"] == rec["job_id"]


def test_download_binary_refuses_missing_sha256(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="SHA-256"):
        setup_runtimes._download_binary("https://example.com/bin", tmp_path / "bin", expected_sha256="")
    with pytest.raises(ValueError, match="non-HTTPS"):
        setup_runtimes._download_binary("http://example.com/bin", tmp_path / "bin", expected_sha256="a" * 64)


def test_cli_parser_accepts_core_and_setup_commands() -> None:
    p = cli.build_parser()
    assert p.parse_args(["doctor"]).cmd == "doctor"
    assert p.parse_args(["setup", "--dry-run"]).dry_run is True
    assert p.parse_args(["fetch", "https://example.com"]).lane == "auto"
    assert p.parse_args(["gemini", "start", "test", "--mode", "canvas"]).mode == "canvas"
    assert p.parse_args(["research", "ai", "--engine", "notebooklm"]).mode == "deep"


def test_setup_dry_run_is_safe() -> None:
    res = setup_runtimes.run_setup(dry_run=True)
    assert isinstance(res, dict) and "steps" in res
