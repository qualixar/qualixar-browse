# Async Gemini Ultra Bridge (Lane 3)

Lane 3 turns `gemini.google.com` into a non-blocking background research and creation worker for your local AI coding agents. Instead of leaving your terminal frozen for 20 minutes while Gemini runs Deep Research, `qbrowse gemini start` returns a `job_id` in under a second and collects the finished report automatically.

## Prerequisites

1. Run `qbrowse setup` (installs verified `agent-browser 0.45.0`).
2. Run `qbrowse profile setup qualixar-work` once and sign in to your Google account at `https://gemini.google.com/app`.
3. Verify `lane3_gemini_async.ready == true` with `qbrowse doctor`.

## Supported Modes

| Flag (`--mode`) | What It Triggers in Gemini |
|---|---|
| `deep-research` | Opens Deep Research, submits prompt, auto-clicks **Start research** when the plan renders, waits for the completed report, and saves `report.md` |
| `task` | Selects Task mode for multi-step Gemini workflows |
| `chat` | Standard Gemini prompt using your selected model tier (`--model neon\|carbon\|hydrogen\|auto`) |
| `canvas` | Opens Gemini Canvas for structured writing, code, or document drafting |
| `image` | Selects Gemini image generation mode |
| `video` | Selects Gemini video generation mode |
| `music` | Selects Gemini music generation mode |

If your Google account tier does not expose a requested tool button, the worker **fails closed** with `error: "tool_not_found"` rather than silently falling back to standard Chat.

## Lifecycle & Commands

```bash
# 1. Start in background (returns immediately)
qbrowse gemini start "Compare open-source AI agent sandboxes in 2026" --mode deep-research

# 2. Check status anytime (also checks worker PID liveness)
qbrowse gemini status <job_id>

# 3. Pull completed Markdown report
qbrowse gemini pull <job_id> --raw

# 4. List recent jobs
qbrowse gemini list
```

## State Machine & Reliability Safeguards

1. **Tab Isolation:** Opens a dedicated tab via `tab new` and closes it in a `finally` block when the job finishes or fails, so your open tabs in `qualixar-work` stay untouched.
2. **Challenge Detection:** Inspects both the current page `origin` and visible body text for `accounts.google.com`, CAPTCHA, or sign-in prompts. If found, writes `challenge.png`, sets `status: "needs_human_login"`, and exits cleanly.
3. **Angular Quill Input Handling:** Gemini's rich-text input ignores pure programmatic value fills until a real keystroke fires, and Material ripple overlays can block raw clicks on the Send button. `lane_gemini.py` uses `fill` → `type " "` → `press Enter` for reliable submission.
4. **Transient Error Recovery:** If Gemini returns `"I seem to be encountering an error"`, the worker retries cleanly once and fails fast if attempt 2 hits the same transient error.
5. **Occluded-Window Extraction:** macOS returns empty `innerText` for Chrome windows hidden behind other apps. The worker extracts structured elements (`h1..h4, p, li, pre, blockquote`) via `.textContent` so reports are captured accurately even when Chrome runs completely in the background.
6. **Atomic Job Artifacts:** All job metadata (`job.json`), logs (`worker.log`), screenshots (`challenge.png`), and outputs (`report.md`) live under `~/.local/share/qualixar-browse/jobs/<job_id>/` and are written via atomic temp-file replacement.
