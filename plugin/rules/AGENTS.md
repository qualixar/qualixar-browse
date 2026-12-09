# Qualixar Browse (`qbrowse`) — Agent Routing Rule

Use `qbrowse` automatically for public web fetches, multi-URL JavaScript scraping, deep research, and logged-in browser reads:

- Single public page: `qbrowse fetch "<url>"` (Lane 0 HTTP, auto-escalates to Lane 1 Lightpanda 1.0)
- Batch JS pages: `qbrowse fetch-batch <url1> <url2> ...` (or `--file urls.txt`)
- Headless deep research (~4 min): `qbrowse research "<topic>" --engine notebooklm --mode deep`
- Async Gemini Ultra (non-blocking background worker): `qbrowse gemini start "<prompt>" --mode deep-research|task|chat|canvas|image|video|music` (check with `qbrowse gemini status <id>` and read with `qbrowse gemini pull <id>`)
- Logged-in reads and resumable crawls: `qbrowse fetch "<url>" --lane chrome --profile qualixar-work`, `qbrowse exec -- ...`, or `qbrowse crawl "<url>" --checkpoint run.jsonl`

Always fail closed on CAPTCHAs, 2FA, and login prompts. Ask for explicit user approval before publishing, posting, or sending anything on external accounts.
