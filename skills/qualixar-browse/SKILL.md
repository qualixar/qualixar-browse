---
name: qualixar-browse
description: "Qualixar Browse (qbrowse): $0 five-lane hybrid browser and Google Ultra research orchestrator (HTTP, Lightpanda headless, NotebookLM, async Gemini Ultra, persistent Chrome/Patchright)."
---

# Qualixar Browse (`qbrowse`) — Five-Lane Browser Orchestrator

Prefer `qbrowse` over opening slow headless Chrome tabs for web fetching, parallel scraping, deep research, and persistent signed-in sessions. Every lane runs locally at `$0`:

| Task | Command | Lane Used |
| :--- | :--- | :--- |
| **Read any public URL** | `qbrowse fetch "<url>"` | Lane 0 (HTTP `<0.5s`) → auto-escalates to Lane 1 (`Lightpanda 1.0`, ~55 MB) |
| **Scrape 5–25 JS pages fast** | `qbrowse fetch-batch <u1> <u2> ...` (or `--file urls.txt`) | Lane 1 (`Lightpanda 1.0` parallel in one process, telemetry disabled) |
| **Captured API site** | `qbrowse api <site> <op> [k=v ...]` | Lane 0 (`api-anything` direct HTTP) |
| **Headless Deep Research (~4 min)** | `qbrowse research "<topic>" --engine notebooklm --mode deep` | Lane 2 (`nlm` / NotebookLM, zero Chrome tabs) |
| **Async Gemini Ultra (Full Suite)** | `qbrowse gemini start "<prompt>" --mode deep-research\|task\|chat\|canvas\|image\|video\|music` | Lane 3 (detached background worker on your isolated profile — runs Deep Research, Task mode, Canvas, image, video, music, Slides/Docs export, and Connectors without blocking; poll/pull with `qbrowse gemini status\|pull <id>`) |
| **Logged-in page** | `qbrowse fetch "<url>" --lane chrome --profile qualixar-work` | Lane 4 (`Patchright` + real Google Chrome, OS keychain and DBSC intact) |
| **Interactive browser action** | `qbrowse exec -- <open\|snapshot -i\|click @eN\|fill @eN "txt">` | Lane 4 (`agent-browser --cdp --pin-tab` attached to your warm profile) |
| **Long-running feed crawl** | `qbrowse crawl "<url>" --checkpoint run.jsonl --max-items 200` | Lane 4 (human-paced, resumable JSONL checkpoint, fail-closed on challenges) |
| **Setup / Health / One-time login** | `qbrowse setup` / `qbrowse doctor` / `qbrowse profile setup qualixar-work` | Auto-downloads SHA-256 verified runtimes, checks all 5 lanes, or opens the isolated Chrome profile for manual sign-in |

## Hard Safety Rules
1. **Never pass automation flags to Google Chrome** (`--enable-automation`, `--headless`, `--use-mock-keychain`) — `qbrowse` blocks these by design so OS keychain decryption and Google DBSC logins remain intact.
2. **Fail-closed on challenges:** If any site shows a login wall, 2FA prompt, or CAPTCHA, `qbrowse` pauses, saves a screenshot and checkpoint, and stops. Never attempt to solve or bypass CAPTCHAs.
3. **Async first for Gemini Ultra:** Use `qbrowse gemini start` so long-running Deep Research or Task jobs run in the background without blocking your active agent session.
4. **Human sign-off before external actions:** Read, research, and draft freely on your own accounts, and always ask the user for explicit approval before clicking Publish, Post, or Send on any external platform. Never run bulk spam or fake engagement.

Full lane details and recovery guide: `references/lanes.md`.
