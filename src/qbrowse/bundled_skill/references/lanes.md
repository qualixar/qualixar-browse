# Qualixar Browse (`qbrowse`) — Lane Reference & Recovery Playbook

## 1. Profile Isolation (`qualixar-work`)
- Stored at `~/.local/share/qualixar-browse/profiles/qualixar-work` (or `%LOCALAPPDATA%\qualixar-browse\profiles\qualixar-work` on Windows).
- Completely separate from your everyday Chrome profile and any other automation profile.
- Sign in **once** manually via `qbrowse profile setup qualixar-work` using your own Google account and any sites you want your agents to read.
- Because `qbrowse` launches real installed Google Chrome with zero automation flags, OS keychain decryption and Google's Device Bound Session Credentials (DBSC) stay intact across restarts.

## 2. Async Gemini Ultra State Machine (Lane 3)
`qbrowse gemini start "<prompt>" --mode deep-research|task|chat|canvas|image|video|music` spawns a detached background worker that:
1. Attaches to your warm Chrome profile via `agent-browser --cdp <port> --json --pin-tab` on an isolated tab (`tab new`, `--idle-timeout 10m`).
2. Checks fail-closed for `accounts.google.com`, CAPTCHA, or login walls — if detected, sets `status: "needs_human_login"`, saves `challenge.png`, and exits without retrying.
3. Selects the requested mode (or fails closed with `tool_not_found` rather than silently downgrading), fills the prompt, and submits cleanly.
4. Auto-recovers once if Gemini returns a transient error, and auto-clicks **Start research** when a Deep Research plan appears.
5. Atomically writes the extracted report and source links to `~/.local/share/qualixar-browse/jobs/<job_id>/report.md` and cleans up its tab.

## 3. Long-Running Checkpointed Crawls (Lane 4)
`qbrowse crawl "<url>" --checkpoint ./items.jsonl --max-items 200 --max-minutes 60`
- Attaches to your isolated Chrome profile over CDP via `Patchright` (zero forbidden flags).
- Deduplicates items and flushes JSONL to disk after every scroll round so interruptions never lose data.
- Re-running the same command resumes cleanly from the checkpoint.
- Strictly read and extract only.

## 4. Antigravity Studio Integration
`qbrowse` integrates directly with [Antigravity Studio](https://github.com/qualixar/antigravity-studio) via `antigravity_studio.browser.qbrowse_bridge` and shares the same verified `agent-browser` binary.
