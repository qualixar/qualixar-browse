"""CLI entry point for Qualixar Browse (`qbrowse`)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from qbrowse import __version__
from qbrowse.connect import connect_agents
from qbrowse.doctor import run_doctor
from qbrowse.job_store import list_jobs, load_job
from qbrowse.lane_gemini import pull_gemini_job, run_gemini_worker, start_gemini_job
from qbrowse.lane_http import call_api_anything
from qbrowse.lane_lightpanda import fetch_lightpanda
from qbrowse.lane_notebooklm import run_notebooklm_research
from qbrowse.lane_persistent import crawl_persistent_scroll
from qbrowse.paths import DEFAULT_PROFILE_NAME
from qbrowse.profiles import launch_profile_chrome, profile_status
from qbrowse.router import smart_fetch
from qbrowse.setup_runtimes import run_setup


def _emit(payload: dict[str, Any], *, raw_text: bool = False) -> int:
    if raw_text:
        text = payload.get("report") or payload.get("content") or json.dumps(payload, indent=2, ensure_ascii=False)
        print(text)
    else:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if payload.get("ok", True) else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="qbrowse",
        description="Qualixar Browse — $0 hybrid browser & Google Ultra research orchestrator.",
    )
    p.add_argument("--version", action="version", version=f"qbrowse {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    # doctor
    d = sub.add_parser("doctor", help="Check all 5 lanes (HTTP, Lightpanda, NotebookLM, Async Gemini, Patchright).")
    d.add_argument("--profile", default=DEFAULT_PROFILE_NAME)

    # setup (zero-prompt cross-platform binary bootstrap for end users & Antigravity Studio)
    st = sub.add_parser("setup", help="Auto-download & verify Lightpanda + agent-browser + Patchright ($0).")
    st.add_argument("--profile", default=DEFAULT_PROFILE_NAME)
    st.add_argument("--skip-lightpanda", action="store_true")
    st.add_argument("--skip-agent-browser", action="store_true")
    st.add_argument("--dry-run", action="store_true")

    # connect (one-command skill/rule installer for Antigravity, Claude Code, Codex, Cursor, Gemini CLI)
    cn = sub.add_parser(
        "connect",
        help="Install Qualixar Browse skill/rules into Antigravity, Claude Code, Codex, Cursor, or Gemini CLI.",
    )
    cn.add_argument(
        "target",
        nargs="?",
        default="detected",
        choices=["detected", "all", "antigravity", "claude", "claude-code", "codex", "cursor", "gemini-cli"],
        help="Agent host to connect (default: detected).",
    )
    cn.add_argument("--dry-run", action="store_true", help="Show planned changes without writing files.")
    cn.add_argument("--uninstall", action="store_true", help="Remove Qualixar Browse skill/rules for the target.")

    # fetch
    f = sub.add_parser("fetch", help="Auto-route a URL through the fastest capable lane (HTTP -> Lightpanda -> Chrome).")
    f.add_argument("url")
    f.add_argument("--lane", choices=["auto", "http", "lightpanda", "obscura", "chrome"], default="auto")
    f.add_argument("--dump", choices=["markdown", "html", "semantic_tree_text", "structured_data"], default="markdown")
    f.add_argument("--profile", default=DEFAULT_PROFILE_NAME)
    f.add_argument("--raw", action="store_true", help="Print extracted text/markdown instead of JSON envelope.")

    # fetch-batch
    fb = sub.add_parser("fetch-batch", help="Fetch multiple URLs in parallel inside one Lightpanda 1.0 process (~55 MB/page).")
    fb.add_argument("urls", nargs="*", help="URLs to fetch (or pass --file).")
    fb.add_argument("--file", help="Text file with one URL per line.")
    fb.add_argument("--dump", choices=["markdown", "html", "semantic_tree_text", "structured_data"], default="markdown")
    fb.add_argument("--max-bytes", type=int, default=40000)

    # api (api-anything passthrough)
    ap = sub.add_parser("api", help="Call a captured site via api-anything (Lane 0 direct HTTP).")
    ap.add_argument("site")
    ap.add_argument("operation")
    ap.add_argument("kv", nargs="*")

    # research (NotebookLM or Async Gemini)
    r = sub.add_parser("research", help="Run Google AI Ultra Deep Research ($0) via NotebookLM or Async Gemini.")
    r.add_argument("query")
    r.add_argument("--engine", choices=["notebooklm", "gemini-deep", "gemini-task"], default="notebooklm")
    r.add_argument("--mode", choices=["fast", "deep"], default="deep", help="NotebookLM mode (fast ~30s | deep ~4m).")
    r.add_argument("--model", choices=["neon", "carbon", "hydrogen", "auto"], default="neon")
    r.add_argument("--title", default=None)
    r.add_argument("--profile", default=DEFAULT_PROFILE_NAME)
    r.add_argument("--cdp-port", type=int, default=None)
    r.add_argument("--max-wait", type=int, default=420)

    # gemini async subcommands
    g = sub.add_parser("gemini", help="Async Gemini Ultra Deep Research & Task Mode bridge.")
    gsub = g.add_subparsers(dest="gcmd", required=True)
    gs = gsub.add_parser("start", help="Fire an async Gemini Ultra job in background and return job_id immediately.")
    gs.add_argument("prompt")
    gs.add_argument(
        "--mode",
        choices=["deep-research", "task", "chat", "canvas", "image", "video", "music"],
        default="deep-research",
    )
    gs.add_argument("--model", choices=["neon", "carbon", "hydrogen", "auto"], default="neon")
    gs.add_argument("--profile", default=DEFAULT_PROFILE_NAME)
    gs.add_argument("--cdp-port", type=int, default=None)
    gs.add_argument("--max-wait", type=int, default=2700)

    gst = gsub.add_parser("status", help="Check status of an async Gemini job.")
    gst.add_argument("job_id")
    gp = gsub.add_parser("pull", help="Read completed Markdown report for a Gemini job.")
    gp.add_argument("job_id")
    gp.add_argument("--raw", action="store_true")
    gsub.add_parser("list", help="List recent qbrowse jobs.")

    # profile management
    pr = sub.add_parser("profile", help="Manage isolated persistent Chrome profiles (default: qualixar-work).")
    prsub = pr.add_subparsers(dest="pcmd", required=True)
    prs = prsub.add_parser("setup", help="Open dedicated Chrome profile once so you can sign in to Google Ultra & social accounts.")
    prs.add_argument("name", nargs="?", default=DEFAULT_PROFILE_NAME)
    prs.add_argument("--url", action="append", default=None)
    prst = prsub.add_parser("status", help="Inspect profile health and active CDP port.")
    prst.add_argument("name", nargs="?", default=DEFAULT_PROFILE_NAME)

    # crawl (Phase 2 ready: human-paced checkpointed persistent reader)
    cr = sub.add_parser("crawl", help="Long-running, human-paced, checkpointed extraction on an authenticated feed.")
    cr.add_argument("url")
    cr.add_argument("--checkpoint", required=True, help="JSONL checkpoint file path (resumes automatically).")
    cr.add_argument("--profile", default=DEFAULT_PROFILE_NAME)
    cr.add_argument("--selector", default="article, a[href*='/p/'], a[href*='/reel/']")
    cr.add_argument("--max-items", type=int, default=100)
    cr.add_argument("--max-minutes", type=float, default=30.0)
    cr.add_argument("--min-delay", type=float, default=2.5)
    cr.add_argument("--max-delay", type=float, default=5.5)

    # exec (interactive agent-browser command against warm qualixar-work profile)
    ex = sub.add_parser(
        "exec",
        help="Run an interactive agent-browser command (open/snapshot/click/fill/eval/screenshot) on the warm persistent profile.",
    )
    ex.add_argument("--profile", default=DEFAULT_PROFILE_NAME)
    ex.add_argument("--no-pin", action="store_true", help="Do not pass --pin-tab.")
    ex.add_argument("--timeout", type=float, default=60.0)
    ex.add_argument("ab_args", nargs=argparse.REMAINDER, help="Arguments forwarded to agent-browser (e.g. -- open https://... or -- snapshot -i).")

    # internal detached worker
    gw = sub.add_parser("_gemini-worker", help=argparse.SUPPRESS)
    gw.add_argument("job_id")

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.cmd == "doctor":
        return _emit(run_doctor(args.profile))

    if args.cmd == "setup":
        return _emit(
            run_setup(
                profile=args.profile,
                with_lightpanda=not args.skip_lightpanda,
                with_agent_browser=not args.skip_agent_browser,
                dry_run=args.dry_run,
            )
        )

    if args.cmd == "connect":
        return _emit(connect_agents(args.target, dry_run=args.dry_run, uninstall=args.uninstall))

    if args.cmd == "fetch":
        return _emit(smart_fetch(args.url, lane=args.lane, dump=args.dump, profile=args.profile), raw_text=args.raw)

    if args.cmd == "fetch-batch":
        urls = list(args.urls)
        if args.file:
            lines = Path(args.file).expanduser().read_text(encoding="utf-8").splitlines()
            urls.extend(ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#"))
        if not urls:
            return _emit({"ok": False, "error": "no_urls_provided"})
        return _emit(fetch_lightpanda(urls, dump=args.dump, max_bytes=args.max_bytes))

    if args.cmd == "api":
        return _emit(call_api_anything(args.site, args.operation, args.kv))

    if args.cmd == "research":
        if args.engine == "notebooklm":
            return _emit(run_notebooklm_research(args.query, mode=args.mode, title=args.title, max_wait=args.max_wait))
        mode = "deep-research" if args.engine == "gemini-deep" else "task"
        return _emit(
            start_gemini_job(
                args.query,
                mode=mode,
                model=args.model,
                profile=args.profile,
                cdp_port=args.cdp_port,
                max_wait_sec=max(args.max_wait, 1800),
            )
        )

    if args.cmd == "gemini":
        if args.gcmd == "start":
            return _emit(
                start_gemini_job(
                    args.prompt,
                    mode=args.mode,
                    model=args.model,
                    profile=args.profile,
                    cdp_port=args.cdp_port,
                    max_wait_sec=args.max_wait,
                )
            )
        if args.gcmd == "status":
            job = load_job(args.job_id)
            return _emit(job if job else {"ok": False, "error": "job_not_found", "job_id": args.job_id})
        if args.gcmd == "pull":
            return _emit(pull_gemini_job(args.job_id), raw_text=args.raw)
        if args.gcmd == "list":
            return _emit({"ok": True, "jobs": list_jobs()})

    if args.cmd == "profile":
        if args.pcmd == "setup":
            urls = args.url or ["https://gemini.google.com/app", "https://studio.youtube.com", "https://www.instagram.com"]
            return _emit(launch_profile_chrome(args.name, start_urls=urls))
        if args.pcmd == "status":
            return _emit({"ok": True, **profile_status(args.name)})

    if args.cmd == "crawl":
        return _emit(
            crawl_persistent_scroll(
                args.url,
                checkpoint_path=args.checkpoint,
                profile=args.profile,
                selector=args.selector,
                max_items=args.max_items,
                max_minutes=args.max_minutes,
                min_delay_sec=args.min_delay,
                max_delay_sec=args.max_delay,
            )
        )

    if args.cmd == "exec":
        from qbrowse.lane_gemini import _ab

        ab_args = list(args.ab_args)
        if ab_args and ab_args[0] == "--":
            ab_args = ab_args[1:]
        if not ab_args:
            return _emit({"ok": False, "error": "no_agent_browser_args_provided"})
        launched = launch_profile_chrome(args.profile)
        if not launched.get("ok"):
            return _emit(launched)
        res = _ab(
            int(launched["cdp_port"]),
            *ab_args,
            timeout=args.timeout,
            pin_tab=not args.no_pin,
            session=f"qbrowse-{args.profile}-{launched['cdp_port']}",
        )
        res["profile"] = args.profile
        res["cdp_port"] = launched["cdp_port"]
        return _emit(res)

    if args.cmd == "_gemini-worker":
        return run_gemini_worker(args.job_id)

    return 1


if __name__ == "__main__":
    sys.exit(main())
