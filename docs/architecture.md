# Architecture — Qualixar Browse (`qbrowse`)

<p align="center">
  <img src="diagrams/architecture.svg" alt="Qualixar Browse five-lane architecture" width="100%">
</p>

## Core Engineering Thesis

A single browser runtime cannot satisfy every agent browsing requirement simultaneously:

1. **Raw HTTP clients** (`httpx`, `curl`) finish in milliseconds with negligible memory, yet return blank shells on client-rendered single-page apps.
2. **Lightweight headless JS engines** (`Lightpanda 1.0`, written in Zig) render public JavaScript pages in parallel at roughly 55 MB per page, yet do not pass hardware-bound Google sign-in checks or OS keychain cookie decryption.
3. **Full Google Chrome** preserves real logins, OS keychain storage, and Device Bound Session Credentials (DBSC), yet booting it for every public documentation read wastes memory and wall-clock time.
4. **Long-running AI research interfaces** (NotebookLM and Gemini Deep Research) take anywhere from 4 minutes to 45 minutes — blocking an active coding agent while waiting for them kills productivity.

Qualixar Browse resolves this tension with a **five-lane local router** behind one deterministic CLI (`qbrowse`). Every call enters at the cheapest, fastest lane capable of completing the request and escalates cleanly only when needed.

## Architecture Decision Records

### ADR-001: Strictly `$0` Local Execution
Every core dependency and runtime is free and runs on the user's own hardware. No cloud browser proxies, no paid stealth browser subscriptions, and no mandatory API keys. Users who already have a Google AI subscription can optionally tap NotebookLM (Lane 2) and Gemini web modes (Lane 3) through their own browser session.

### ADR-002: Auto-Escalating Fetch Router (`Lane 0 → Lane 1 → Lane 4`)
`qbrowse fetch <url>` validates that the URL uses `http://` or `https://` (`validate_http_url`), checks whether the request requires an authenticated profile, and executes:
- **Lane 0 (`lane_http.py`):** Streams up to 5 MB over `httpx`, strips boilerplate with `BeautifulSoup`/`lxml`, and checks if extracted text passes the content-density threshold.
- **Lane 1 (`lane_lightpanda.py`):** If Lane 0 sees an empty SPA shell or thin JS hydration response (and Lightpanda is installed), escalates automatically to `Lightpanda 1.0` with `LIGHTPANDA_DISABLE_TELEMETRY=true`.
- **Lane 4 (`lane_persistent.py`):** Used explicitly via `--lane chrome` or when authenticated reads/crawls are required.

### ADR-003: Isolated Real Chrome Profiles Without Forbidden Flags
Chrome 136+ blocks remote debugging on the default user profile, and automation flags (`--enable-automation`, `--headless`, `--use-mock-keychain`, `--remote-debugging-pipe`) break OS keychain decryption and Google DBSC. `profiles.py` therefore:
- Stores isolated profiles under `~/.local/share/qualixar-browse/profiles/<name>/` (or `%LOCALAPPDATA%\qualixar-browse\profiles\<name>\` on Windows).
- Acquires an exclusive file lock (`fcntl.flock` on POSIX) around Chrome startup so concurrent calls do not race on ports or profile state.
- Verifies active CDP endpoints by checking the JSON `"Browser"` field at `/json/version`.
- Runs a post-assembly guard that raises `ValueError` if any forbidden flag ever appears in the launch command.

### ADR-004: Detached Async Gemini Worker (`Lane 3`)
`qbrowse gemini start` creates an atomic job directory under `~/.local/share/qualixar-browse/jobs/<job_id>/`, spawns `qbrowse _gemini-worker <job_id>` detached (`start_new_session=True`, `stdin=DEVNULL`), and immediately returns `job_id` to the calling agent. The worker:
- Opens a fresh tab (`tab new`) against the warm Chrome CDP port with `--idle-timeout 10m` and closes that tab inside a `finally` block.
- Checks `origin` and visible body text for login walls or CAPTCHAs before acting.
- Selects the requested tool mode fail-closed (`tool_not_found` if unavailable).
- Extracts finished reports from structured DOM blocks via `.textContent` so backgrounded macOS Chrome windows never yield blank strings.
- Writes `report.md` and `job.json` atomically using `tempfile.mkstemp` + `os.replace`.

### ADR-005: Cross-Agent Single Binary + Bundled Skills
Instead of forcing users to configure separate browser MCP servers per coding agent, `qbrowse` installs once to `~/.local/bin/qbrowse` and connects into Google Antigravity, Claude Code, OpenAI Codex, Cursor, and Gemini CLI via `qbrowse connect` or native plugin marketplaces.
