"""Run one DIGI SIDL agent on a local Ollama model, in its own Claude Code process.

The main session stays on the Claude subscription. The worker gets a cleaned environment and `--bare`, so it never
sees the Claude login, and it may only contact a loopback address.

CLI:
  local_worker.py run <agent> --brief FILE --write PATH [--write PATH ...] [--timeout SECONDS] [--max-turns N]
        PATH is relative to the repo; end a folder with "/". Agents that have the Bash tool may only run pytest.
        -> JSON {"status", "result", "served_model", "actual_tokens", "cache_read_tokens", "peak_context",
                 "duration_ms", "denied", "reason"}
        exit 0 done, 1 partial/blocked/failed, 2 refused (nothing was run)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable
from urllib.parse import urlsplit

from lint_agents import _split_frontmatter
from policy import load_policy, tier_for_agent

ROOT = Path(__file__).resolve().parents[1]
LOOPBACK = {"localhost", "127.0.0.1", "::1"}
SAFE_PATH = re.compile(r"[A-Za-z0-9._/-]+")
STATUS_RE = re.compile(r"^[\s*`#-]*status[\s*`]*:[\s*`]*(done|blocked|partial)[\s*`.]*$", re.IGNORECASE | re.MULTILINE)
# --bare provides only Read, Edit and Bash, whatever --tools asks for (checked 2026-12-24).
WORKER_NOTE = """

# Your tools in this session
You have only Read, Edit and (if your role allows it) Bash. There is no Write, Glob or Grep tool.
- To create a file, call Edit with the new file_path, an empty old_string, and the whole content as new_string.
- Bash runs only `python -m pytest ...`. Never create files, list folders or change anything through Bash.
- Edits work only in the paths your task assigns. If an edit is refused, do not try another way; report it.
- End your reply with one line: status: done, status: blocked or status: partial.
"""


class WorkerError(Exception):
    """The request was refused before anything ran."""


def check_config(policy: dict, agent: str) -> dict:
    cfg = policy.get("local")
    if not cfg:
        raise WorkerError("model-policy.yaml has no 'local' section")
    try:
        tier = tier_for_agent(policy, agent)
    except KeyError as exc:
        raise WorkerError(str(exc)) from exc
    if tier not in cfg["tiers"]:
        raise WorkerError(f"{agent} is {tier} tier, which does not run locally")
    url = urlsplit(cfg["url"])
    if url.scheme != "http" or url.hostname not in LOOPBACK:
        raise WorkerError(f"local url must be a loopback http address, got '{cfg['url']}'")
    return cfg


def worker_env(cfg: dict, base: dict) -> dict:
    env = {k: v for k, v in base.items()
           if not k.upper().startswith(("ANTHROPIC_", "CLAUDE", "OMNIROUTE_"))}
    env.update(ANTHROPIC_BASE_URL=cfg["url"], ANTHROPIC_AUTH_TOKEN="ollama",
               CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1")
    for tier in ("HAIKU", "SONNET", "OPUS"):
        env[f"ANTHROPIC_DEFAULT_{tier}_MODEL"] = cfg["model"]
    return env


def write_rule(path: str) -> str:
    """Permission rule allowing edits to one repo-relative file, or to a folder if it ends in '/'."""
    parts = PurePosixPath(path).parts
    if not SAFE_PATH.fullmatch(path) or path.startswith("/") or not parts or ".." in parts:
        raise WorkerError(f"unsafe write path '{path}'")
    return f"Edit(/{'/'.join(parts)}{'/**' if path.endswith('/') else ''})"


def build_command(claude: str, cfg: dict, tools: list[str], writes: list[str], prompt_file: str, max_turns: int) -> list[str]:
    wanted = {"Edit" if t == "Write" else t for t in tools}
    tools = [t for t in ("Read", "Edit", "Bash") if t in wanted]
    rules = [write_rule(w) for w in writes]
    if "Bash" in tools:
        rules.append("Bash(python -m pytest:*)")
    return [claude, "--bare", "-p", "--model", cfg["model"], "--tools", ",".join(tools),
            "--allowedTools", *rules, "--max-turns", str(max_turns), "--no-session-persistence",
            "--strict-mcp-config", "--append-system-prompt-file", prompt_file,
            "--output-format", "stream-json", "--verbose"]


def _tokens(usage: dict, *names: str) -> int:
    return sum(int(usage.get(n) or 0) for n in names)


def read_stream(lines: Iterable[str], cfg: dict, stop: Callable[[], None]) -> dict:
    """Follow the worker's JSON events. Ollama drops old text silently when the context is full, so stop before that."""
    out = {"status": "failed", "result": "", "served_model": "", "actual_tokens": 0, "cache_read_tokens": 0,
           "peak_context": 0, "duration_ms": 0, "denied": [], "reason": "the worker ended without a result"}
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "assistant":
            msg = ev.get("message") or {}
            usage = msg.get("usage") or {}
            out["served_model"] = msg.get("model") or out["served_model"]
            new = _tokens(usage, "input_tokens", "cache_creation_input_tokens", "output_tokens")
            cached = _tokens(usage, "cache_read_input_tokens")
            out["actual_tokens"] += new
            out["cache_read_tokens"] += cached
            out["peak_context"] = max(out["peak_context"], new + cached)
            if new + cached >= cfg["stop_at_tokens"]:
                stop()
                out.update(status="partial", reason=f"stopped at {new + cached} tokens, near the {cfg['context_tokens']}-token "
                                                    "context limit; split the task into smaller steps")
                return out
        elif ev.get("type") == "result":
            usage = ev.get("usage") or {}
            text = str(ev.get("result") or "")
            found = STATUS_RE.findall(text)
            ok = ev.get("subtype") == "success" and not ev.get("is_error")
            out.update(result=text, duration_ms=int(ev.get("duration_ms") or 0),
                       actual_tokens=_tokens(usage, "input_tokens", "cache_creation_input_tokens", "output_tokens"),
                       cache_read_tokens=_tokens(usage, "cache_read_input_tokens"),
                       served_model=next(iter(ev.get("modelUsage") or {}), out["served_model"]),
                       denied=[d.get("tool_name") for d in ev.get("permission_denials") or []])
            if ok:
                out["status"] = found[-1].lower() if found else "partial"
                out["reason"] = "" if found else "the reply had no clear status line"
            else:
                out.update(status="failed", reason=str(ev.get("subtype")))
            return out
    return out


def kill_tree(proc: subprocess.Popen) -> None:
    """Stop the worker and any test run it started; on Windows, killing only the parent leaves its children running."""
    if proc.poll() is None and os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    if proc.poll() is None:
        proc.kill()


def find_claude() -> str:
    found = shutil.which("claude")
    if not found:
        raise WorkerError("claude was not found on PATH")
    # On Windows, npm installs a .cmd wrapper that mangles some arguments; use the program it calls.
    exe = Path(found).parent / "node_modules" / "@anthropic-ai" / "claude-code" / "bin" / "claude.exe"
    return str(exe) if exe.exists() else found


def run(agent: str, brief: Path, writes: list[str], timeout: int, max_turns: int) -> dict:
    cfg = check_config(load_policy(), agent)
    fm, body = _split_frontmatter((ROOT / ".claude" / "agents" / f"{agent}.md").read_text(encoding="utf-8"))
    tools = [t.strip() for t in str((fm or {}).get("tools") or "").split(",") if t.strip()]
    task = Path(brief).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:  # a leftover child may hold err.txt open
        prompt = Path(tmp) / "prompt.md"
        # --bare skips CLAUDE.md, so the project rules are passed explicitly.
        prompt.write_text(body + "\n\n# Project rules (CLAUDE.md)\n" + (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
                          + WORKER_NOTE,
                          encoding="utf-8")
        cmd = build_command(find_claude(), cfg, tools, writes, str(prompt), max_turns)
        with (Path(tmp) / "err.txt").open("w+", encoding="utf-8", errors="replace") as err:
            started = time.monotonic()
            proc = subprocess.Popen(cmd, cwd=ROOT, env=worker_env(cfg, dict(os.environ)), stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=err, text=True, encoding="utf-8", errors="replace")
            timed_out = threading.Event()
            timer = threading.Timer(timeout, lambda: (timed_out.set(), kill_tree(proc)))
            timer.start()
            try:
                try:
                    proc.stdin.write(task)
                    proc.stdin.close()
                except OSError:
                    pass  # the worker already exited; its error is reported below
                out = read_stream(proc.stdout, cfg, lambda: kill_tree(proc))
            finally:
                timer.cancel()
                kill_tree(proc)
                proc.wait()
            out["duration_ms"] = out["duration_ms"] or int((time.monotonic() - started) * 1000)
            if timed_out.is_set():
                out.update(status="partial", reason=f"timed out after {timeout}s")
            elif out["status"] == "failed":
                err.seek(0)
                out["reason"] = f"{out['reason']}: {err.read()[-500:].strip()}"
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run one agent on the local Ollama model.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("agent")
    r.add_argument("--brief", required=True, type=Path)
    r.add_argument("--write", required=True, action="append")
    r.add_argument("--timeout", type=int, default=3600)
    r.add_argument("--max-turns", type=int, default=40)
    a = ap.parse_args(argv)
    try:
        out = run(a.agent, a.brief, a.write, a.timeout, a.max_turns)
    except (WorkerError, OSError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, indent=2))
    return 0 if out["status"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
