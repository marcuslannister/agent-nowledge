#!/usr/bin/env python3
"""agent-nowledge: list old agent conversations from Nowledge Mem and prepare a Claude Code handoff.

Read-only toward Nowledge Mem: it only runs `nmem --json threads list/show`.
Writes only to ~/.local/share/agent-nowledge/ (mode 0700).

  triage.py list                 filter + group threads, write checklist.md, print it
  triage.py prepare <n>          print JSON facts for item <n> (path checks, commands, messages)
  triage.py mark <n> <status>    status: pending | ignored | ready | restored | failed
"""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
DATA = Path(os.environ.get("AGENT_NOWLEDGE_HOME", HOME / ".local/share/agent-nowledge"))
STATE = DATA / "state.json"
CHECKLIST = DATA / "checklist.md"
HANDOFFS = DATA / "handoffs"
STATUSES = ("pending", "ignored", "ready", "restored", "failed")
PAGE = 500

SCAFFOLD_PARTS = ("/scratchpad", "/.grok/worktrees/", "/build/articles/", "/build/agy/")
SCAFFOLD_PREFIXES = ("/private/tmp/claude-", "/tmp/claude-", "/private/tmp/grok-", "/tmp/grok-")
UNCERTAIN_PREFIXES = ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders")
DISPATCH_PREFIXES = ("[swarm]", "<USER_REQUEST>", "<system-reminder", "Complete assignment thoroughly",
                     "/plan ", "[v42 ◊ from ", "# 派工", "# 本次工作方式", "请作为", "请用中文担任",
                     "请严格遵守只读原则", "[运行约束]")
DISPATCH_RE = re.compile(
    r"^(You are (the|a|an) .{0,60}?(reviewer|auditor|researcher|assistant|agent|verifier|engineer|analyst|writer)"
    r"|你是.{0,30}?(员|专家|助手|审|评|裁判|架构师|负责人|写作者|受邀|受委托|gemini|claude|codex|grok))",
    re.IGNORECASE)
DISPATCH_WORDS = ("</SYSTEM_MESSAGE>", "派工", "红队审计", "红队测试", "独立复核", "独立审查", "独立验收",
                  "独立评审", "独立预测试", "只读审查", "非交互式单轮", "检索任务", "调研任务")
SLASH_ONLY = {"/usage", "/help", "/clear", "/compact", "/status", "/logout"}
SELF_MARKERS = ("agent-nowledge", "v42-nowledge", "旧对话恢复助手")
RISKY_FILES = (".claude/settings.json", ".claude/settings.local.json", ".mcp.json", "CLAUDE.md", ".claude/CLAUDE.md")


def nmem(*args):
    out = subprocess.run(["nmem", "--json", *args], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"nmem {' '.join(args)} failed: {out.stderr.strip() or out.stdout.strip()}")
    return json.loads(out.stdout)


def fetch_threads():
    threads, offset = [], 0
    while True:
        page = nmem("threads", "list", "-n", str(PAGE), "--offset", str(offset))
        batch = page.get("threads", [])
        threads += batch
        offset += len(batch)
        if not batch or offset >= page.get("total", 0):
            return threads


def exclusion(t):
    """Return the reason a thread is excluded, or None to keep it."""
    title = (t.get("title") or "").strip()
    ws = t.get("workspace") or ""
    if any(m in title or m in ws for m in SELF_MARKERS):
        return "self"
    # shortcut: `nmem threads list` has no parent/subagent metadata, so headless runs are found by
    # source/path/title only; upgrade if nmem exposes metadata in the list output.
    if (t.get("source") or "").lower() == "antigravity" and not ws:
        return "headless"
    if any(p in ws for p in SCAFFOLD_PARTS) or ws.startswith(SCAFFOLD_PREFIXES):
        return "scaffold"
    if title.startswith(DISPATCH_PREFIXES) or DISPATCH_RE.match(title) or any(w in title for w in DISPATCH_WORDS):
        return "dispatch"
    if (t.get("messages") or 0) < 4 or not title or title.split()[0] in SLASH_ONLY:
        return "short"
    return None


def project_root(ws):
    """Return (group_dir, None) for a usable project, or (None, reason) for the uncertain group."""
    if not ws:
        return None, "no path"
    p = Path(ws)
    if not p.is_absolute():
        return None, "relative path"
    if str(p).startswith(UNCERTAIN_PREFIXES):
        return None, "temp dir"
    if not p.is_dir():
        return None, "missing dir"
    real = p.resolve()
    if real == HOME.resolve() or real == Path("/"):
        return None, "home or root"
    for d in (real, *real.parents):
        if d == HOME.resolve():
            break
        if (d / ".git").exists():
            return d, None
    return real, None


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {"items": {}, "order": []}


def save_state(state):
    DATA.mkdir(parents=True, exist_ok=True)
    DATA.chmod(0o700)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    tmp.replace(STATE)


def cmd_list():
    state = load_state()
    kept, counts, groups, uncertain = [], {}, {}, []
    for t in fetch_threads():
        reason = exclusion(t)
        if reason:
            counts[reason] = counts.get(reason, 0) + 1
            continue
        root, why = project_root(t.get("workspace"))
        t["_why"] = why
        (groups.setdefault(str(root), []) if root else uncertain).append(t)
    # nmem lists newest first; keep that order inside each group, groups by their newest thread.
    ordered = list(groups.items()) + ([("Uncertain directory", uncertain)] if uncertain else [])
    lines, order, n = [], [], 0
    for group, ts in ordered:
        lines.append(f"\n## {group} ({len(ts)})\n")
        for t in ts:
            n += 1
            tid = t["thread_id"]
            item = state["items"].setdefault(tid, {"status": "pending"})
            item.update(workspace=t.get("workspace"), source=t.get("source"), title=t.get("title"))
            order.append(tid)
            box = "x" if item["status"] in ("ignored", "restored") else " "
            extra = f" · {t['_why']}: {t.get('workspace') or '-'}" if t["_why"] else ""
            lines.append(f"- [{box}] #{n} · {t.get('created_at')} · {t.get('source')} · {t.get('messages')} msgs"
                         f" · {item['status']} · {t.get('title')}{extra}")
    state["order"] = order
    save_state(state)
    summary = f"# agent-nowledge checklist\n\nKept {n}. Excluded: " + (
        ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "none") + "\n"
    CHECKLIST.write_text(summary + "\n".join(lines) + "\n")
    print(CHECKLIST.read_text())
    print(f"(saved to {CHECKLIST})")


def item_by_number(state, n):
    try:
        return state["order"][int(n) - 1]
    except (ValueError, IndexError):
        sys.exit(f"no item #{n}; run `list` first")


def native_session(tid, source):
    """Return the Claude Code session id if its local JSONL still exists."""
    if (source or "").lower() != "claude-code":
        return None
    sid = tid.removeprefix("claude-code-")
    if not re.fullmatch(r"[0-9a-f-]{36}", sid):
        return None
    return sid if any((HOME / ".claude/projects").glob(f"*/{sid}.jsonl")) else None


def cmd_prepare(n):
    state = load_state()
    tid = item_by_number(state, n)
    item = state["items"][tid]
    ws = item.get("workspace")
    path = Path(ws).resolve() if ws and Path(ws).is_absolute() and Path(ws).is_dir() else None
    HANDOFFS.mkdir(parents=True, exist_ok=True)
    handoff = HANDOFFS / f"{re.sub(r'[^A-Za-z0-9_-]', '_', tid)}.md"
    sid = native_session(tid, item.get("source"))
    cd = f"cd -- {shlex.quote(str(path))} && " if path else ""
    thread = nmem("threads", "show", tid, "-n", "200", "--content-limit", "1500")
    print(json.dumps({
        "n": int(n), "thread_id": tid, "title": item.get("title"), "source": item.get("source"),
        "workspace": ws, "path_ok": bool(path),
        "risky_files": [f for f in RISKY_FILES if path and (path / f).exists()],
        "handoff_file": str(handoff),
        "resume_cmd": f"{cd}claude --resume {sid}" if sid else None,
        "start_cmd": f"{cd}claude {shlex.quote(f'Read {handoff} and continue that work.')}",
        "messages": [{"role": m.get("role"), "content": m.get("content")} for m in thread.get("messages", [])],
    }, ensure_ascii=False, indent=1))


def cmd_mark(n, status):
    if status not in STATUSES:
        sys.exit(f"status must be one of {', '.join(STATUSES)}")
    state = load_state()
    state["items"][item_by_number(state, n)]["status"] = status
    save_state(state)
    print(f"#{n} -> {status}")


def main(argv):
    if argv[:1] == ["list"]:
        cmd_list()
    elif argv[:1] == ["prepare"] and len(argv) == 2:
        cmd_prepare(argv[1])
    elif argv[:1] == ["mark"] and len(argv) == 3:
        cmd_mark(argv[1], argv[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
