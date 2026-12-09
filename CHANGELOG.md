# Changelog

All notable changes to Qualixar Browse (`qbrowse`) are documented in this file.

## [0.1.0] — 2026-12-10

### Added
- **Five-lane local browser & research router (`qbrowse`):**
  - Lane 0: Direct HTTP streaming fetch (`httpx` + `BeautifulSoup`/`lxml`, 5 MB cap) + `api-anything` passthrough.
  - Lane 1: `Lightpanda 1.0` headless JS execution and chunked parallel `fetch-batch` (`LIGHTPANDA_DISABLE_TELEMETRY=true`).
  - Lane 2: Headless NotebookLM research via `nlm` CLI (`--mode fast|deep`).
  - Lane 3: Detached async Gemini Ultra background worker supporting `deep-research`, `task`, `chat`, `canvas`, `image`, `video`, and `music` modes with atomic `report.md` job storage and tab cleanup.
  - Lane 4: Isolated real Google Chrome profile management (`qualixar-work`) with `Patchright` over CDP, interactive `qbrowse exec`, and resumable JSONL `qbrowse crawl`.
- **One-command installation & agent integration:**
  - `install.sh` (macOS/Linux) and `install.ps1` (Windows) zero-prerequisite installers.
  - `qbrowse connect [detected|all|antigravity|claude|codex|cursor|gemini-cli]` CLI subcommand with `--dry-run` and `--uninstall`.
  - Native plugin manifests for Google Antigravity (`plugin/`), Claude Code (`.claude-plugin/marketplace.json`), and OpenAI Codex (`.agents/plugins/marketplace.json`).
  - Agent-guided `SETUP.md`, complete `docs/` suite, `llms.txt`, and `llms-full.txt`.
- **Fail-closed security & reliability hardening:**
  - SHA-256 pinned runtime downloads with HTTPS-only redirect checks and 150 MB cap (`qbrowse setup`).
  - Post-assembly `FORBIDDEN_CHROME_FLAGS` guard and exclusive file locks on Chrome profile startup.
  - Strict `http`/`https` URL validation and regex `job_id` validation blocking path traversal.
  - Fail-closed CAPTCHA, 2FA, and login-wall detection with automatic `challenge.png` capture.
