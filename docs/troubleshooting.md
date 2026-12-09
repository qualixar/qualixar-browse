# Troubleshooting

## `qbrowse doctor` shows `lane2_notebooklm` not ready or expired

NotebookLM cookies refresh periodically. Refresh them directly:

```bash
nlm auth refresh
```

If that prompts for sign-in, run `nlm login` once and re-run `qbrowse doctor`.

---

## `lane3_gemini_async` or `lane4_persistent_patchright` reports `needs_human_login`

Your isolated Chrome profile is not signed in yet, or Google requested a fresh sign-in / 2FA check. Open the profile manually:

```bash
qbrowse profile setup qualixar-work
```

Sign in directly in the Chrome window that opens, inspect `~/.local/share/qualixar-browse/jobs/<job_id>/challenge.png` if a job paused, and re-run your command.

---

## `qbrowse setup` skips Lightpanda on Linux or Windows

Pinned SHA-256 auto-download for `Lightpanda v1.0.7` currently ships for macOS Apple Silicon (`darwin-arm64`), and `qbrowse setup` fails closed instead of downloading unverified binaries. On Linux or Windows:
- Lanes 0 (HTTP), 2 (NotebookLM), 3 (Async Gemini), and 4 (Persistent Chrome + Patchright) all work out of the box.
- If you install a verified `lightpanda` binary on your `PATH`, `qbrowse doctor` detects and enables Lane 1 automatically.

---

## `qbrowse` command not found right after `install.sh`

Add `~/.local/bin` to your shell profile (`~/.zshrc` or `~/.bashrc`) and open a new terminal:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

On Windows PowerShell, open a new terminal window or add `%USERPROFILE%\.local\bin` to your user `Path`.

---

## Gemini job returns `tool_not_found`

`qbrowse` intentionally fails closed when a requested Gemini mode (`deep-research`, `task`, `canvas`, `video`, `music`) is not visible in your signed-in Gemini account UI. Verify the mode is available in your Google account plan at `https://gemini.google.com/app`, or use `--mode chat`.

---

## Resetting a stuck Chrome profile lock

If your machine rebooted mid-launch, check profile status first:

```bash
qbrowse profile status qualixar-work
```

Close any idle `qualixar-work` Chrome window cleanly and re-run `qbrowse profile setup qualixar-work`.
