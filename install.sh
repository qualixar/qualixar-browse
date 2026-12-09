#!/bin/sh
# Qualixar Browse (qbrowse) installer for macOS and Linux.
# No prerequisites: needs only curl or wget. Runs inside your own home folder (no sudo).
#
#   curl -LsSf https://raw.githubusercontent.com/qualixar/qualixar-browse/main/install.sh | sh
#   sh install.sh --target all       # connect every supported agent skill
#   sh install.sh --skip-connect     # install CLI + runtimes only
#
# What it does:
#   1. Installs `uv` if missing (pinned version)
#   2. Installs `qualixar-browse` as an isolated Python 3.12 tool via `uv`
#   3. Runs `qbrowse setup` (SHA-256 verified Lightpanda + agent-browser runtimes, $0)
#   4. Runs `qbrowse connect detected` to wire Antigravity, Claude Code, Codex, Cursor, and Gemini CLI
# Re-running is safe and upgrades in place. Zero telemetry.

QBROWSE_REF="${QBROWSE_REF:-v0.1.0}"
QBROWSE_REPO="${QBROWSE_REPO:-https://github.com/qualixar/qualixar-browse.git}"
UV_VERSION="${UV_VERSION:-0.13.12}"
CONNECT_TARGET="detected"
SKIP_CONNECT=0

set -eu
# shellcheck disable=SC3040
(set -o pipefail) 2>/dev/null && set -o pipefail

while [ $# -gt 0 ]; do
  case "$1" in
    --target)
      shift
      [ $# -gt 0 ] || { printf 'Missing value for --target\n' >&2; exit 1; }
      CONNECT_TARGET="$1"
      ;;
    --skip-connect)
      SKIP_CONNECT=1
      ;;
    --ref)
      shift
      [ $# -gt 0 ] || { printf 'Missing value for --ref\n' >&2; exit 1; }
      QBROWSE_REF="$1"
      ;;
    *)
      printf 'Unknown option: %s\n' "$1" >&2
      exit 1
      ;;
  esac
  shift
done

REPORTED=0
say() { printf '%s\n' "$*"; }

fail() {
  REPORTED=1
  say ""
  say "Install stopped: $1"
  say "Next step: $2"
  exit 1
}

on_exit() {
  code=$?
  if [ "$code" -ne 0 ] && [ "$REPORTED" -eq 0 ]; then
    say ""
    say "Install stopped unexpectedly (exit code $code)."
    say "Next step: re-run the installer or open an issue at https://github.com/qualixar/qualixar-browse/issues"
  fi
}
trap on_exit EXIT

case "$QBROWSE_REF$UV_VERSION" in
  *[!0-9A-Za-z._/-]*) fail "QBROWSE_REF or UV_VERSION contains invalid characters." \
    "Use a plain git tag or branch such as v0.1.0 or main." ;;
esac

PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
export PATH

find_uv() {
  if command -v uv >/dev/null 2>&1; then command -v uv; return 0; fi
  for candidate in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv"; do
    if [ -x "$candidate" ]; then printf '%s\n' "$candidate"; return 0; fi
  done
  return 1
}

say "Qualixar Browse installer ($QBROWSE_REF)"
say "Installs inside your home folder at \$0. No administrator password required."
say ""

# Step 1: uv
say "Step 1 of 4: checking uv..."
if UV_BIN="$(find_uv)"; then
  say "  uv is already installed."
else
  say "  Installing uv $UV_VERSION from astral.sh..."
  UV_URL="https://astral.sh/uv/${UV_VERSION}/install.sh"
  if command -v curl >/dev/null 2>&1; then
    curl -LsSf "$UV_URL" | sh || fail "could not install uv." "Check your internet connection and retry."
  elif command -v wget >/dev/null 2>&1; then
    wget -qO- "$UV_URL" | sh || fail "could not install uv." "Check your internet connection and retry."
  else
    fail "neither curl nor wget is installed." "Install curl and run this installer again."
  fi
  UV_BIN="$(find_uv)" || fail "uv was installed but not found on PATH." "Open a new terminal and run again."
fi

# Step 2: qualixar-browse CLI
say ""
say "Step 2 of 4: installing qualixar-browse ($QBROWSE_REF)..."
INSTALL_SPEC="git+${QBROWSE_REPO}@${QBROWSE_REF}"
"$UV_BIN" tool install --python 3.12 --force "$INSTALL_SPEC" ||
  fail "uv could not install qualixar-browse from $INSTALL_SPEC." \
    "Check that git is installed and https://github.com/qualixar/qualixar-browse is reachable."

QBROWSE_BIN="$HOME/.local/bin/qbrowse"
if ! [ -x "$QBROWSE_BIN" ]; then
  QBROWSE_BIN="$(command -v qbrowse 2>/dev/null || true)"
fi
[ -n "$QBROWSE_BIN" ] || fail "qbrowse binary not found after install." "Ensure \$HOME/.local/bin is in your PATH."

# Step 3: download verified runtimes
say ""
say "Step 3 of 4: downloading SHA-256 verified runtimes (Lightpanda + agent-browser)..."
"$QBROWSE_BIN" setup || say "  Warning: some optional runtimes reported warnings; check 'qbrowse doctor'."

# Step 4: connect detected AI agents
say ""
if [ "$SKIP_CONNECT" -eq 1 ]; then
  say "Step 4 of 4: skipping agent connection (--skip-connect)."
else
  say "Step 4 of 4: connecting AI agents ($CONNECT_TARGET)..."
  "$QBROWSE_BIN" connect "$CONNECT_TARGET" || say "  Warning: agent connect returned warnings; run 'qbrowse connect all'."
fi

say ""
say "Qualixar Browse is installed!"
say "  Run health check:  qbrowse doctor"
say "  Fast public fetch: qbrowse fetch https://example.com --raw"
say "  One-time login:    qbrowse profile setup qualixar-work"
say "  Connect all tools: qbrowse connect all"
