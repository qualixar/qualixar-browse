# SETUP.md — Agent-Guided Setup for Qualixar Browse (`qbrowse`)

> Follow this file step by step when a user pastes:
> **"Install Qualixar Browse for me: follow https://github.com/qualixar/qualixar-browse/blob/main/SETUP.md step by step, run qbrowse doctor, and tell me in plain words what works."**
> Explain each step in one short sentence. Ask before installing anything. Never run commands that require an administrator password on the user's behalf.

## Step 1: Install the CLI and verified runtimes

Use the one-line installer for the user's operating system. Everything installs inside the user's home folder at `$0` with zero telemetry and no administrator password. It installs `uv` if missing, installs `qbrowse`, downloads SHA-256 verified browser runtimes (`Lightpanda 1.0` where supported + `agent-browser 0.45.0`), and connects detected AI agents automatically.

**macOS and Linux:**

```bash
curl -LsSf https://raw.githubusercontent.com/qualixar/qualixar-browse/main/install.sh | sh
```

**Windows (PowerShell):**

```powershell
irm https://raw.githubusercontent.com/qualixar/qualixar-browse/main/install.ps1 | iex
```

Ask the user before running the installer. If `uv` is already installed and the user prefers installing directly without the shell script:

```bash
uv tool install --python 3.12 --force git+https://github.com/qualixar/qualixar-browse.git@v0.1.0
qbrowse setup
qbrowse connect detected
```

## Step 2: Verify all five lanes

Run the health check and read the plain-English summary back to the user:

```bash
qbrowse doctor
```

- **Lane 0 (Direct HTTP)** and **Lane 1 (Lightpanda 1.0 on supported platforms)** work immediately with zero sign-in.
- **Lane 2 (NotebookLM headless)** works once the user installs `nlm` and runs `nlm login` themselves.
- **Lane 3 (Async Gemini Ultra)** and **Lane 4 (Persistent Chrome / Patchright)** work once the user signs in manually to their isolated profile in Step 4.

Run a quick public smoke test to prove Lane 0/1 works end to end:

```bash
qbrowse fetch https://example.com --raw
```

## Step 3: Connect to the user's AI agent

The installer runs `qbrowse connect detected` automatically. If the user wants to connect a specific agent or all of them:

| Agent | Command |
|---|---|
| **Google Antigravity** | `qbrowse connect antigravity` (or `agy plugin install ./plugin`) |
| **Claude Code** | `claude plugin marketplace add qualixar/qualixar-browse` then `claude plugin install qualixar-browse@qualixar-browse` (or `qbrowse connect claude`) |
| **OpenAI Codex** | `codex plugin marketplace add qualixar/qualixar-browse` then `codex plugin add qualixar-browse@qualixar-browse` (or `qbrowse connect codex`) |
| **Cursor** | `qbrowse connect cursor` |
| **Gemini CLI** | `qbrowse connect gemini-cli` |
| **Every agent at once** | `qbrowse connect all` |

Ask the user to restart their agent host so the newly installed `qualixar-browse` skill loads.

## Step 4 (Optional): One-time manual sign-in for Gemini Ultra and logged-in sites

Only do this if the user wants **Lane 3 (Async Gemini Ultra)** or **Lane 4 (Logged-in Chrome reads/crawls)**. Tell the user to run this command so an isolated Google Chrome window opens cleanly (separate from their everyday Chrome):

```bash
qbrowse profile setup qualixar-work
```

Let the user sign in themselves inside that Chrome window (Google account, Gemini, YouTube Studio, or any site they want to read). Never ask for or type passwords, cookies, or 2FA codes.

## Safety Rules for Setup Agents

- Never type passwords, API keys, or one-time verification codes for the user.
- Never bypass CAPTCHAs, login walls, or anti-bot checks.
- Never publish, post, or send messages on the user's external accounts without explicit approval.
- Report any `qbrowse doctor` warnings verbatim with the exact next step.
