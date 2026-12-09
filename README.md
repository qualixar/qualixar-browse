<div align="center">

<img src="https://raw.githubusercontent.com/qualixar/qualixar-browse/main/assets/banner.png" alt="Qualixar Browse: five-lane headless browser and research orchestrator for AI agents" width="100%">

<br><br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/qualixar/qualixar-browse/main/assets/wordmark-dark.svg">
  <img src="https://raw.githubusercontent.com/qualixar/qualixar-browse/main/assets/wordmark-light.svg" alt="Qualixar Browse" width="420">
</picture>

<h3>The $0 five-lane headless browser and Google Ultra research orchestrator for every AI agent.</h3>

<p>
  <b>One command installs <code>qbrowse</code> across Google Antigravity, Claude Code, OpenAI Codex, Cursor, and Gemini CLI.</b><br>
  Static pages return in under half a second over HTTP. JavaScript pages run in parallel inside Lightpanda 1.0 (~55 MB per page).<br>
  Deep research runs headless in NotebookLM or asynchronously in Gemini Ultra while your agent keeps coding.<br>
  Logged-in sites stay signed in through an isolated real Google Chrome profile with zero automation flags.
</p>

<p>
  <a href="https://github.com/qualixar/qualixar-browse/releases/tag/v0.1.0"><img alt="Release" src="https://img.shields.io/github/v/release/qualixar/qualixar-browse?color=F59E0B&label=release"></a>
  <a href="https://github.com/qualixar/qualixar-browse/actions/workflows/ci.yml"><img alt="CI Tests" src="https://img.shields.io/github/actions/workflow/status/qualixar/qualixar-browse/ci.yml?label=tests"></a>
  <a href="https://github.com/qualixar/qualixar-browse/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/qualixar/qualixar-browse?style=flat&logo=github&color=2563EB"></a>
  <a href="https://github.com/qualixar/qualixar-browse/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-0B0F19"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/python-3.11%2B-2563EB">
  <img alt="5 Lanes" src="https://img.shields.io/badge/router-5%20lanes-F59E0B">
  <img alt="Cost $0" src="https://img.shields.io/badge/cost-%240%20local-1E293B">
  <img alt="macOS Linux Windows" src="https://img.shields.io/badge/macOS%20%7C%20Linux%20%7C%20Windows-supported-0B0F19">
</p>

<p>
  <a href="#install-in-one-command">Install</a> ·
  <a href="#30-second-examples">30-Second Examples</a> ·
  <a href="#the-five-lanes">5 Lanes</a> ·
  <a href="#async-gemini-ultra-bridge">Gemini Ultra Async</a> ·
  <a href="#connect-to-your-ai-agent">Antigravity, Claude &amp; Codex</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#fail-closed-security-and-privacy">Security</a> ·
  <a href="#cli-reference">CLI</a> ·
  <a href="#faq">FAQ</a> ·
  <a href="https://github.com/qualixar/qualixar-browse/tree/main/docs">Docs</a>
</p>

**⭐ If Qualixar Browse saves your agents hours of slow Chrome tabs, [star the repo](https://github.com/qualixar/qualixar-browse/stargazers).**

</div>

---

Every AI agent hits the same browser wall. Opening full Chrome for every web read burns gigabytes of memory and stalls your terminal for 20 seconds per page. Switching to a tiny headless engine fixes speed, then breaks immediately on Google sign-in, YouTube Studio, or authenticated social feeds. Paid cloud stealth browsers solve part of that gap by charging monthly subscriptions and routing your private cookies through someone else's servers.

**Qualixar Browse (`qbrowse`) stops treating browsing as one tool.** It routes every request through five local `$0` lanes, starting with the fastest engine that can finish the job and escalating only when JavaScript rendering, deep research, or a real signed-in browser session is genuinely required. Your cookies stay on your machine, every downloaded binary is SHA-256 verified, and every lane fails closed on CAPTCHAs or 2FA instead of guessing or looping.

This is **AI Reliability Engineering** applied to agent browsing: deterministic routing, bounded resource limits, verifiable local artifacts, and zero silent failures.

## Install in one command

### Option 1: Let your AI agent install it (easiest)

Paste this single line into **Google Antigravity**, **Claude Code**, **OpenAI Codex**, or **Cursor**:

```text
Install Qualixar Browse for me: follow https://github.com/qualixar/qualixar-browse/blob/main/SETUP.md step by step, run qbrowse doctor, and tell me in plain words what works.
```

The agent reads [SETUP.md](https://github.com/qualixar/qualixar-browse/blob/main/SETUP.md), installs `qbrowse`, verifies all downloaded runtimes, connects your active agent automatically, and reports what is ready.

### Option 2: One line in Terminal (macOS and Linux)

Requires no pre-installed Python, Node, or admin password. Installs inside your home folder at `$0`:

```bash
curl -LsSf https://raw.githubusercontent.com/qualixar/qualixar-browse/main/install.sh | sh
```

### Option 3: One line in PowerShell (Windows)

```powershell
irm https://raw.githubusercontent.com/qualixar/qualixar-browse/main/install.ps1 | iex
```

What the installer does in four clean steps:
1. Installs [uv](https://docs.astral.sh/uv/) if missing (pinned version, user-local).
2. Installs `qualixar-browse` as an isolated Python 3.12 tool.
3. Runs `qbrowse setup` to download SHA-256 verified `Lightpanda 1.0` (on supported platforms) and `agent-browser 0.45.0`.
4. Runs `qbrowse connect detected` so your installed AI agents load the `qualixar-browse` skill right away.

### Option 4: Direct install with `uv` (for developers)

```bash
uv tool install --python 3.12 --force git+https://github.com/qualixar/qualixar-browse.git@v0.1.0
qbrowse setup
qbrowse connect detected
```

## Connect to your AI agent

Once `qbrowse` is installed, connect one host or every host on your machine with a single command:

| AI Agent / Host | Native Plugin or One-Command Connect | What Gets Installed |
|---|---|---|
| **Google Antigravity** | `qbrowse connect antigravity` (or `agy plugin install ./plugin`) | `qualixar-browse` skill in `~/.gemini/config/skills/` and `~/.agents/skills/` |
| **Claude Code** | `claude plugin marketplace add qualixar/qualixar-browse`<br>`claude plugin install qualixar-browse@qualixar-browse` *(or `qbrowse connect claude`)* | Native Claude Code marketplace plugin + skill in `~/.claude/skills/qualixar-browse` |
| **OpenAI Codex** | `codex plugin marketplace add qualixar/qualixar-browse`<br>`codex plugin add qualixar-browse@qualixar-browse` *(or `qbrowse connect codex`)* | Native Codex marketplace plugin + skill in `~/.codex/skills/qualixar-browse` |
| **Cursor** | `qbrowse connect cursor` | Always-apply rule at `~/.cursor/rules/qualixar-browse.mdc` |
| **Gemini CLI** | `qbrowse connect gemini-cli` | Skill in `~/.gemini/skills/qualixar-browse` |
| **Every agent at once** | `qbrowse connect all` | All targets above in one pass (supports `--dry-run` and `--uninstall`) |

Restart your agent after connecting, then ask: *"Run `qbrowse doctor` and fetch these docs in parallel."*

## 30-second examples

Check all five lanes on your machine:

```bash
qbrowse doctor
```

Fetch any public URL through the fastest capable lane (HTTP first, escalating automatically to Lightpanda 1.0 if the page needs JavaScript):

```bash
qbrowse fetch "https://docs.astral.sh/uv/" --raw
```

Fetch ten JavaScript-heavy pages in parallel inside a single Lightpanda process:

```bash
qbrowse fetch-batch \
  https://news.ycombinator.com \
  https://github.com/trending \
  https://lightpanda.io \
  --dump markdown
```

Run headless Deep Research through NotebookLM with zero Chrome windows open:

```bash
qbrowse research "Compare local SQLite vector extensions in 2026" \
  --engine notebooklm \
  --mode deep
```

Fire an asynchronous Gemini Ultra Deep Research job in the background and keep working while it runs:

```bash
qbrowse gemini start "Audit open-source headless browser engines on Apple Silicon" --mode deep-research
# Returns immediately with a job_id, e.g. gemini-20261209-091648-83f314

qbrowse gemini status gemini-20261209-091648-83f314
qbrowse gemini pull gemini-20261209-091648-83f314 --raw > research-report.md
```

Run a resumable, human-paced extraction crawl on a signed-in feed:

```bash
qbrowse crawl "https://example.com/saved" \
  --checkpoint ./saved-items.jsonl \
  --profile qualixar-work \
  --max-items 200
```

## The five lanes

No single browser engine wins every workload. `qbrowse` picks the lane that matches the job:

| Lane | Engine (`$0` Local) | Typical Speed & Footprint | Best For |
|---|---|---|---|
| **Lane 0 — Direct HTTP & API** | `httpx` + `BeautifulSoup`/`lxml` + optional `api-anything` | `< 0.5 s`, `0 MB` browser RAM | Documentation, static pages, JSON endpoints, feeds, captured site APIs |
| **Lane 1 — Fast Headless JS** | `Lightpanda 1.0` (`LIGHTPANDA_DISABLE_TELEMETRY=true`) | `~55 MB` per page, parallel batches in one process | Public JavaScript SPAs, docs sites, multi-URL research scraping |
| **Lane 2 — Headless Ultra Research** | NotebookLM (`nlm` CLI) | `~30 s` fast / `~4 min` deep, zero Chrome tabs | Autonomous multi-source research using your own NotebookLM account |
| **Lane 3 — Async Gemini Ultra** | Detached background worker over isolated Chrome + `agent-browser --cdp` | Non-blocking background execution (`30 s` chat to `60 min` Deep Research) | Gemini Deep Research, Task mode, Canvas, Image, Video, Music, Slides/Docs export |
| **Lane 4 — Persistent Chrome** | `Patchright` over CDP + real installed Google Chrome | One warm isolated profile window, zero automation flags | Logged-in reads (Gmail, YouTube Studio, social feeds), interactive `exec`, resumable `crawl` |

### Why five lanes beat a single browser

- **Speed where you read most:** Over 70% of agent web lookups are public docs, changelogs, or GitHub pages. Lane 0 returns clean Markdown in milliseconds without booting a browser.
- **Parallel JS without RAM explosions:** When a page requires JavaScript, Lane 1 (`Lightpanda 1.0`) executes JS and returns clean Markdown or semantic text at a fraction of Chromium's memory cost.
- **Sessions that stay logged in:** Modern Google sign-in ties cookies to your OS keychain and hardware-backed Device Bound Session Credentials (DBSC). Headless Chromium and Playwright automation flags break those tokens. Lane 4 launches your real installed Google Chrome against an isolated `--user-data-dir` (`qualixar-work`) with zero forbidden automation flags, so you sign in once manually and stay signed in across restarts.
- **Zero wasted Google AI Ultra quota:** Long Deep Research runs in Gemini can take 10 to 45 minutes. Lane 3 runs them in a detached background worker on a dedicated tab and writes `report.md` atomically to disk when finished, leaving your coding agent free to keep shipping.

## Architecture

<p align="center">
  <img src="https://raw.githubusercontent.com/qualixar/qualixar-browse/main/docs/diagrams/architecture.svg" alt="Qualixar Browse five-lane architecture diagram showing AI agents, the smart router, five local lanes, and local artifacts" width="100%">
</p>

Deep technical walkthrough: [docs/architecture.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/architecture.md) and [docs/lanes.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/lanes.md).

## Async Gemini Ultra bridge

If you already pay for a Google AI subscription, `qbrowse` lets your local agents trigger Gemini's web capabilities without blocking your terminal or pasting text back and forth by hand:

```bash
# Deep Research (auto-clicks "Start research", waits for full report, saves report.md)
qbrowse gemini start "Compare Postgres 17 vs SQLite WAL under agent concurrency" --mode deep-research

# Task mode, Canvas, Chat, Image, Video, or Music
qbrowse gemini start "Draft an executive summary slide outline from these notes" --mode canvas
qbrowse gemini start "Summarize this technical spec in 5 bullets" --mode chat
```

How the background worker stays reliable:
- **Isolated tab lifecycle:** Opens a fresh tab via `agent-browser`, sets `--idle-timeout 10m` so no orphan daemon lingers, and closes its tab cleanly in a `finally` block.
- **Background-safe extraction:** Reads structured DOM blocks via `.textContent` instead of `innerText`, so reports extract accurately even when Chrome is minimized or occluded on macOS.
- **Fail-closed mode selection:** If a requested Gemini tool button is missing in your account tier, the worker stops with `tool_not_found` instead of silently downgrading your job to standard Chat.
- **Atomic job store:** Writes `job.json` and `report.md` via temp-file replace under `~/.local/share/qualixar-browse/jobs/<job_id>/` and verifies worker PID liveness on status checks.

Full guide: [docs/gemini-ultra-async.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/gemini-ultra-async.md).

## Fail-closed security and privacy

Qualixar Browse is built around strict local-first reliability guarantees:

1. **SHA-256 verified binary downloads:** `qbrowse setup` enforces HTTPS-only redirects, enforces a 150 MB size cap, and refuses to install any binary whose SHA-256 digest is missing or mismatched.
2. **Forbidden Chrome flag guard:** `profiles.py` raises a hard error if any forbidden flag (`--enable-automation`, `--headless`, `--use-mock-keychain`, `--remote-debugging-pipe`) ever enters the Chrome launch vector.
3. **Never bypasses CAPTCHAs or 2FA:** If a login wall, 2FA prompt, or bot challenge appears on any site, `qbrowse` pauses immediately, writes `challenge.png` plus the JSONL checkpoint, and hands control back to a human.
4. **Strict URL and path validation:** Rejects `file://`, `javascript:`, and `data:` schemes before any network or browser call, and validates `job_id` strings with a strict regex to prevent path traversal.
5. **Zero telemetry and isolated profiles:** Sets `LIGHTPANDA_DISABLE_TELEMETRY=true` on every Lightpanda call, keeps your automation profile completely separate from your personal Chrome profile, and never reads or prints credential files.
6. **File-locked profile startup:** Uses an exclusive OS lock around Chrome profile startup so concurrent agent calls never corrupt profile state or race on CDP port selection.

Full threat model and security policy: [docs/security.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/security.md) and [SECURITY.md](https://github.com/qualixar/qualixar-browse/blob/main/SECURITY.md).

## CLI reference

| Command | Purpose |
|---|---|
| `qbrowse doctor` | Inspect all five lanes, binaries, Chrome profile status, and readiness |
| `qbrowse setup [--dry-run]` | Download and SHA-256 verify local browser runtimes (`$0`) |
| `qbrowse connect [detected\|all\|antigravity\|claude\|codex\|cursor\|gemini-cli]` | Install or remove the `qualixar-browse` skill/rule in one command |
| `qbrowse fetch <url> [--lane auto\|http\|lightpanda\|chrome] [--raw]` | Fetch one URL via the fastest capable lane |
| `qbrowse fetch-batch <urls...> [--file urls.txt]` | Fetch multiple JS-rendered pages in parallel in one Lightpanda process |
| `qbrowse api <site> <operation> [k=v ...]` | Call a captured site directly over HTTP via `api-anything` |
| `qbrowse research "<query>" --engine notebooklm --mode fast\|deep` | Run headless NotebookLM research (or `gemini-deep` / `gemini-task`) |
| `qbrowse gemini start "<prompt>" --mode <mode>` | Launch a detached background Gemini job and return `job_id` immediately |
| `qbrowse gemini status\|pull\|list [job_id]` | Check progress, read Markdown `report.md`, or list recent jobs |
| `qbrowse profile setup\|status [name]` | Open your isolated Chrome profile once for manual sign-in, or inspect CDP health |
| `qbrowse exec -- <agent-browser args...>` | Run interactive commands (`open`, `snapshot -i`, `click`, `fill`) against the warm profile |
| `qbrowse crawl <url> --checkpoint run.jsonl` | Run a resumable, human-paced extraction crawl on a signed-in feed |

## Platform support

| Capability | macOS (Apple Silicon) | macOS (Intel) | Linux (x64 / arm64) | Windows (x64 / arm64) |
|---|---|---|---|---|
| **Lane 0 (Direct HTTP & API)** | Yes | Yes | Yes | Yes |
| **Lane 1 (Lightpanda 1.0)** | Auto-installed (SHA-256 pinned) | Optional (bring local binary) | Optional (bring local binary) | Optional (auto-falls back to HTTP/Chrome) |
| **Lane 2 (NotebookLM headless)** | Yes (with `nlm`) | Yes (with `nlm`) | Yes (with `nlm`) | Yes (with `nlm`) |
| **Lane 3 (Async Gemini Ultra)** | Yes | Yes | Yes | Yes |
| **Lane 4 (Persistent Chrome + Patchright)** | Yes | Yes | Yes | Yes |
| **One-command installer** | `install.sh` | `install.sh` | `install.sh` | `install.ps1` |

## Part of the Qualixar ecosystem

Qualixar Browse plugs directly into Qualixar's open-source **AI Reliability Engineering** stack:

- **[Antigravity Studio](https://github.com/qualixar/antigravity-studio):** Verified AI film, movie, and Shorts studio with Cast Lock and 7 fail-closed gates — uses `qualixar-browse` for fast pre-production research and web scraping via `qbrowse_bridge`.
- **[SuperLocalMemory](https://github.com/qualixar/superlocalmemory):** Local-first governed memory brain for AI agents — pair with `qbrowse` to persist extracted research reports cleanly across every coding agent.
- **[brief2mp4](https://github.com/qualixar/brief2mp4):** Write a brief, render a checked MP4 explainer or documentary locally.

## FAQ

<details>
<summary><b>Does Qualixar Browse cost anything or require paid API keys?</b></summary>

No. Every lane runs locally at `$0` using free, open-source binaries (`httpx`, `Lightpanda 1.0`, `agent-browser`, `Patchright`) plus your own installed Chrome and existing Google account if you choose to use NotebookLM or Gemini Ultra.
</details>

<details>
<summary><b>Does it touch my everyday Google Chrome profile or steal my cookies?</b></summary>

No. `qbrowse` creates a dedicated profile directory (`~/.local/share/qualixar-browse/profiles/qualixar-work`, or `%LOCALAPPDATA%\qualixar-browse\profiles\qualixar-work` on Windows). Your personal Chrome profile is never opened, copied, or modified.
</details>

<details>
<summary><b>Why not just use Playwright headless Chromium for everything?</b></summary>

Two reasons: speed and session durability. Booting headless Chromium for ten public documentation URLs wastes hundreds of megabytes of RAM and tens of seconds compared to HTTP or Lightpanda 1.0. On the authenticated side, Playwright's default Chromium automation flags trigger Google sign-in rejections and break OS keychain cookie storage, whereas Lane 4 launches your real installed Chrome over CDP with zero forbidden flags.
</details>

<details>
<summary><b>Can I use Qualixar Browse without Google Gemini or NotebookLM?</b></summary>

Yes. Lanes 0, 1, and 4 work with zero Google account: fast HTTP fetching, parallel Lightpanda 1.0 JS scraping, interactive `qbrowse exec`, and resumable `qbrowse crawl` all run independently.
</details>

<details>
<summary><b>What happens when a website shows a CAPTCHA or 2FA prompt?</b></summary>

`qbrowse` stops immediately, saves a screenshot (`challenge.png`) and any crawl checkpoint to disk, and returns a `needs_human_login` or `challenge_detected` status. It never tries to solve or bypass bot checks.
</details>

## Documentation

- [docs/README.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/README.md) — Full documentation index
- [SETUP.md](https://github.com/qualixar/qualixar-browse/blob/main/SETUP.md) — Step-by-step setup guide for AI agents and humans
- [docs/architecture.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/architecture.md) — Five-lane routing architecture and design decisions
- [docs/lanes.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/lanes.md) — Deep dive into every lane, flags, and performance profiles
- [docs/gemini-ultra-async.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/gemini-ultra-async.md) — Async Gemini Ultra worker state machine and modes
- [docs/security.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/security.md) — Threat model, SHA-256 verification, and fail-closed guardrails
- [docs/troubleshooting.md](https://github.com/qualixar/qualixar-browse/blob/main/docs/troubleshooting.md) — Common errors and recovery commands
- [llms.txt](https://github.com/qualixar/qualixar-browse/blob/main/llms.txt) & [llms-full.txt](https://github.com/qualixar/qualixar-browse/blob/main/llms-full.txt) — Machine-readable index for AI agents and search crawlers
- [CHANGELOG.md](https://github.com/qualixar/qualixar-browse/blob/main/CHANGELOG.md) — Release history

## Contributing & License

Contributions, bug reports, and platform SHA-256 digest additions are welcome. See [CONTRIBUTING.md](https://github.com/qualixar/qualixar-browse/blob/main/CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](https://github.com/qualixar/qualixar-browse/blob/main/CODE_OF_CONDUCT.md).

Released under the [MIT License](https://github.com/qualixar/qualixar-browse/blob/main/LICENSE) by **Varun Pratap Bhardwaj** ([Qualixar](https://qualixar.com)).
