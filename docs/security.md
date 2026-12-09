# Security & Reliability Contract

Qualixar Browse is engineered under **AI Reliability Engineering** principles: fail closed on ambiguity, verify every external artifact before execution, and never hide security boundaries behind silent fallbacks.

## 1. Supply-Chain Integrity (`setup_runtimes.py`)

- Every runtime download (`agent-browser 0.45.0` across all 5 OS/arch targets and `Lightpanda v1.0.7` on macOS Apple Silicon) is pinned by exact version and SHA-256 digest.
- Downloads verify HTTPS-only redirects, cap response size at 150 MB, and write atomically before setting `0o755` permissions.
- If a SHA-256 digest is missing, empty, or does not match the downloaded bytes, `qbrowse setup` aborts immediately without installing the binary.

## 2. Browser Integrity & Zero Forbidden Flags (`profiles.py`)

Launching Google Chrome with automation flags breaks OS keychain decryption, breaks Google Device Bound Session Credentials (DBSC), and destabilizes persistent sessions. `profiles.py` maintains an explicit `FORBIDDEN_CHROME_FLAGS` list (`--enable-automation`, `--headless`, `--use-mock-keychain`, `--remote-debugging-pipe`) and enforces a post-assembly `ValueError` guard before `subprocess.Popen` ever executes.

`lane_persistent.py` attaches `Patchright` exclusively over CDP (`connect_over_cdp`) to the cleanly launched Chrome process rather than spawning a piped automation binary.

## 3. Input & Path Validation (`paths.py`, `job_store.py`)

- **URL Guard:** `validate_http_url()` rejects non-HTTP(S) schemes (`file://`, `javascript:`, `data:`, `ftp:`) across HTTP, Lightpanda, and Chrome fetch/crawl paths.
- **Job ID Guard:** `job_store.py` validates every `job_id` against a strict alphanumeric/hyphen regex (`^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$`), blocking `..`, `/`, and `\` path traversal on status and pull commands.
- **No Directory Creation on Read:** `load_job()` never creates directories for nonexistent job IDs.

## 4. Fail-Closed Challenge Policy

Qualixar Browse **never** solves, clicks through, or bypasses CAPTCHAs, anti-bot challenges, or two-factor authentication prompts. When a challenge or sign-in wall is detected:
1. Execution stops immediately.
2. Any crawl progress is flushed to its JSONL checkpoint.
3. A diagnostic screenshot (`challenge.png`) is saved locally.
4. A structured JSON status (`needs_human_login` or `challenge_detected`) is returned so the user can handle the check directly in the visible browser window.

## 5. Privacy & Telemetry

- `LIGHTPANDA_DISABLE_TELEMETRY=true` is exported on every Lightpanda invocation.
- `qbrowse` sends zero analytics or usage telemetry anywhere.
- Automation profiles live inside `~/.local/share/qualixar-browse/profiles/` (or `%LOCALAPPDATA%\qualixar-browse\profiles\`) and never read or copy your everyday Chrome profile.
