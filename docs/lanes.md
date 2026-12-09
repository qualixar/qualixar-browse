# The Five Lanes — Detailed Reference

## Lane 0: Direct HTTP & API (`lane_http.py`)

- **Engines:** `httpx`, `BeautifulSoup`, `lxml`, and optional `api-anything` CLI passthrough.
- **When it runs:** Default first attempt for `qbrowse fetch <url>`, and explicit `qbrowse api <site> <op> [k=v ...]`.
- **Safety limits:** Enforces `http`/`https` only (`validate_http_url`), streams responses with a 5 MB cap to protect memory against huge binaries, and returns structured JSON with status code, title, and Markdown/text content.

```bash
qbrowse fetch "https://example.com" --lane http --raw
qbrowse api github search_repos q=qualixar-browse
```

---

## Lane 1: Fast Headless JS (`lane_lightpanda.py`)

- **Engine:** `Lightpanda 1.0` headless Zig browser (SHA-256 verified during `qbrowse setup` on supported platforms).
- **Telemetry:** Disabled unconditionally via `LIGHTPANDA_DISABLE_TELEMETRY=true`.
- **When it runs:** Automatically when Lane 0 returns a thin JS shell, explicitly via `--lane lightpanda`, or for parallel batches via `qbrowse fetch-batch`.
- **Batching:** Splits large URL lists into bounded chunks (20 URLs per chunk) inside a single Lightpanda process so memory stays predictable.

```bash
qbrowse fetch "https://react.dev" --lane lightpanda --dump markdown --raw
qbrowse fetch-batch --file urls.txt --dump semantic_tree_text
```

Supported `--dump` formats: `markdown`, `html`, `semantic_tree_text`, `structured_data`.

---

## Lane 2: Headless NotebookLM Research (`lane_notebooklm.py`)

- **Engine:** `nlm` CLI / NotebookLM.
- **When it runs:** `qbrowse research "<query>" --engine notebooklm --mode fast|deep`.
- **Why use it:** Synthesizes 40–50 live web sources in roughly 4 minutes with **zero Chrome windows** and zero RAM overhead on your laptop.
- **Setup:** Install `nlm` and run `nlm login` once. If `qbrowse doctor` reports expired cookies, run `nlm auth refresh`.

```bash
qbrowse research "State of WebGPU browser benchmarks 2026" \
  --engine notebooklm \
  --mode deep \
  --title "WebGPU 2026"
```

---

## Lane 3: Async Gemini Ultra Worker (`lane_gemini.py`)

- **Engine:** Detached Python worker driving an isolated tab in your warm `qualixar-work` Chrome profile via `agent-browser --cdp --json --pin-tab`.
- **Supported modes:** `deep-research`, `task`, `chat`, `canvas`, `image`, `video`, `music`.
- **When it runs:** `qbrowse gemini start "<prompt>" --mode <mode>`.
- **Output:** Returns `job_id` immediately; writes `job.json` and `report.md` under `~/.local/share/qualixar-browse/jobs/<job_id>/`.

See [gemini-ultra-async.md](gemini-ultra-async.md) for the complete state machine and polling workflow.

---

## Lane 4: Persistent Signed-In Chrome & Patchright (`lane_persistent.py` + `profiles.py`)

- **Engine:** Real installed Google Chrome launched cleanly with `--user-data-dir` and `--remote-debugging-port` (zero forbidden automation flags), attached over CDP via `Patchright` or `agent-browser`.
- **When it runs:**
  - `qbrowse profile setup qualixar-work` — opens the isolated profile once so you can sign in manually.
  - `qbrowse fetch "<url>" --lane chrome --profile qualixar-work` — reads an authenticated page.
  - `qbrowse exec -- <agent-browser args>` — runs interactive commands (`open`, `snapshot -i`, `click @e3`, `fill @e5 "hello"`, `screenshot`) on the warm profile.
  - `qbrowse crawl "<url>" --checkpoint run.jsonl --max-items 200` — runs a human-paced, deduplicated, resumable scroll extraction that flushes every round to JSONL and stops immediately on login walls or CAPTCHAs.
