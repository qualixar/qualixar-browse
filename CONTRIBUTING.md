# Contributing to Qualixar Browse

Thank you for helping make local AI agent browsing faster and more reliable.

## Local Development Setup

```bash
git clone https://github.com/qualixar/qualixar-browse.git
cd qualixar-browse
python3 -m venv .venv
source .venv/bin/activate
pip install -e . pytest
pytest -q
```

## Guidelines

1. **Keep the `$0` local guarantee:** Core lanes must never require paid API keys, paid browser clouds, or proprietary runtime licenses.
2. **Fail closed on security boundaries:** Never introduce CAPTCHA bypasses, unverified binary downloads (missing SHA-256 digests), or forbidden Chrome automation flags (`--enable-automation`, `--headless`, `--use-mock-keychain`, `--remote-debugging-pipe`).
3. **Add tests for every change:** Run `pytest -q` and `sh -n install.sh` before opening a pull request.
4. **Adding platform SHA-256 digests:** When submitting new `Lightpanda` or `agent-browser` binary checksums for Linux or Windows in `src/qbrowse/setup_runtimes.py`, include the upstream release URL and verification command in your PR description.

## Pull Requests

Keep PRs focused, explain the problem and verification steps clearly, and link any related issue.
