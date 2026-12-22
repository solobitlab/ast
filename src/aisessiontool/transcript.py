"""
Unified reader of the full session history (Gemini CLI, Claude Code and Antigravity).

`iter_events(session)` yields normalized events used by content search (ast grep),
export (ast export), continuing in another tool (ast handoff) and by the insights
(model, tokens, git branch, changed files).

Event (dict):
  kind:   "user" | "assistant" | "tool"
  text:   message text (user/assistant) or tool description
  ts:     ISO timestamp (when available)
  model:  model that produced the answer (assistant)
  tool:   tool name (tool)
  file:   file changed/read by the tool (tool)
  added / removed: lines added/removed (edit tool)
  edit:   True when the tool changes files
"""

import json
import re
from collections import Counter, OrderedDict
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from .i18n import _
from .models import Session

_EDIT_TOOLS_CLAUDE = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
_EDIT_TOOLS_GEMINI = {"write_file", "replace", "edit", "edit_file", "smart_edit", "write_todos_file"}
_CLAUDE_NOISE = (
    "<command-", "<local-command", "<system-reminder>", "<bash-", "<user-prompt-submit-hook>",
    "Caveat:", "[Request interrupted", "This session is being continued",
)


def _lines(text: Any) -> int:
    if not isinstance(text, str) or not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def _event(kind: str, **kw) -> Dict[str, Any]:
    ev = {"kind": kind, "text": "", "ts": "", "model": "", "tool": "", "file": "",
          "added": 0, "removed": 0, "edit": False, "usage": None, "usage_id": "", "branch": ""}
    ev.update(kw)
    return ev


# ---------------------------------------------------------------------------
# Claude Code
# ---------------------------------------------------------------------------

def _claude_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            str(x.get("text", "")) for x in content if isinstance(x, dict) and x.get("type") == "text"
        )
    return ""


def _iter_claude(path: Path) -> Iterator[Dict[str, Any]]:
    with open(path, "rb") as f:
        for raw in f:
            if b'"user"' not in raw and b'"assistant"' not in raw:
                continue
            try:
                d = json.loads(raw)
            except Exception:
                continue
            t = d.get("type")
            ts = str(d.get("timestamp") or "")
            branch = str(d.get("gitBranch") or "")
            if d.get("isSidechain"):
                continue
            msg = d.get("message") or {}
            if not isinstance(msg, dict):
                continue
            if t == "user":
                if d.get("isMeta"):
                    continue
                content = msg.get("content")
                if isinstance(content, list) and any(
                    isinstance(x, dict) and x.get("type") == "tool_result" for x in content
                ):
                    continue
                text = _claude_text(content).strip()
                if text and not text.startswith(_CLAUDE_NOISE):
                    yield _event("user", text=text, ts=ts, branch=branch)
            elif t == "assistant":
                model = str(msg.get("model") or "")
                if model.startswith("<"):
                    model = ""  # synthetic messages
                usage = msg.get("usage") or {}
                if model and isinstance(usage, dict) and usage:
                    yield _event(
                        "usage", model=model, ts=ts, branch=branch,
                        usage_id=str(msg.get("id") or d.get("requestId") or d.get("uuid") or ""),
                        usage={
                            "input": int(usage.get("input_tokens") or 0),
                            "output": int(usage.get("output_tokens") or 0),
                            "cache_read": int(usage.get("cache_read_input_tokens") or 0),
                            "cache_write": int(usage.get("cache_creation_input_tokens") or 0),
                            "reasoning": 0,
                        },
                    )
                for block in msg.get("content") or []:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") == "text" and str(block.get("text", "")).strip():
                        yield _event("assistant", text=str(block["text"]), ts=ts, model=model, branch=branch)
                    elif block.get("type") == "tool_use":
                        name = str(block.get("name") or "")
                        inp = block.get("input") or {}
                        if not isinstance(inp, dict):
                            inp = {}
                        fpath = str(inp.get("file_path") or inp.get("notebook_path") or inp.get("path") or "")
                        added = removed = 0
                        if name == "Edit":
                            added, removed = _lines(inp.get("new_string")), _lines(inp.get("old_string"))
                        elif name == "MultiEdit":
                            for e in inp.get("edits") or []:
                                if isinstance(e, dict):
                                    added += _lines(e.get("new_string"))
                                    removed += _lines(e.get("old_string"))
                        elif name == "Write":
                            added = _lines(inp.get("content"))
                        desc = str(inp.get("description") or inp.get("command") or inp.get("pattern") or fpath or "")
                        yield _event(
                            "tool", tool=name, file=fpath, ts=ts, model=model, branch=branch,
                            text=desc[:200], added=added, removed=removed, edit=name in _EDIT_TOOLS_CLAUDE,
                        )


# ---------------------------------------------------------------------------
# Gemini CLI
# ---------------------------------------------------------------------------

def _gemini_user_text(content: Any) -> str:
    if isinstance(content, list):
        text = " ".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
    else:
        text = str(content or "")
    if "</session_context>" in text:
        text = text.split("</session_context>")[-1]
    elif text.strip().startswith("<session_context>"):
        text = ""
    return text.strip()


def _load_gemini_records(path: Path) -> List[Dict[str, Any]]:
    """Rebuild the final messages (the file rewrites the same message and applies $patch)."""
    records: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
    anon = 0
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            msgs: List[Dict[str, Any]] = []
            if d.get("type") in ("user", "gemini", "model"):
                msgs = [d]
            elif isinstance(d.get("$set"), dict) and isinstance(d["$set"].get("messages"), list):
                msgs = [m for m in d["$set"]["messages"] if isinstance(m, dict)]
            elif isinstance(d.get("$patch"), dict):
                for upd in d["$patch"].get("updates") or []:
                    if isinstance(upd, dict) and upd.get("id") in records:
                        rec = records[upd["id"]]
                        if "toolCalls" in upd:
                            known = {tc.get("id"): tc for tc in rec.get("toolCalls") or [] if isinstance(tc, dict)}
                            for tc in upd.get("toolCalls") or []:
                                if isinstance(tc, dict):
                                    known.setdefault(tc.get("id"), {}).update(tc)
                            rec["toolCalls"] = list(known.values())
                        for k, v in upd.items():
                            if k not in ("id", "toolCalls"):
                                rec[k] = v
                continue
            for m in msgs:
                mid = m.get("id")
                if not mid:
                    anon += 1
                    mid = f"__anon_{anon}"
                if mid in records:
                    records[mid].update(m)
                else:
                    records[mid] = dict(m)
    return list(records.values())


def _iter_gemini(path: Path) -> Iterator[Dict[str, Any]]:
    for rec in _load_gemini_records(path):
        t = rec.get("type")
        ts = str(rec.get("timestamp") or "")
        if t == "user":
            text = _gemini_user_text(rec.get("content"))
            if text:
                yield _event("user", text=text, ts=ts)
            continue
        if t not in ("gemini", "model"):
            continue
        model = str(rec.get("model") or "")
        tokens = rec.get("tokens")
        if model and isinstance(tokens, dict):
            cached = int(tokens.get("cached") or 0)
            yield _event(
                "usage", model=model, ts=ts, usage_id=str(rec.get("id") or ""),
                usage={
                    # Gemini's 'input' includes what came from the cache
                    "input": max(int(tokens.get("input") or 0) - cached, 0),
                    "output": int(tokens.get("output") or 0),
                    "cache_read": cached,
                    "cache_write": 0,
                    "reasoning": int(tokens.get("thoughts") or 0),
                },
            )
        content = rec.get("content")
        if isinstance(content, list):
            content = " ".join(str(x.get("text", "")) for x in content if isinstance(x, dict))
        if isinstance(content, str) and content.strip():
            yield _event("assistant", text=content, ts=ts, model=model)
        for tc in rec.get("toolCalls") or []:
            if not isinstance(tc, dict):
                continue
            name = str(tc.get("name") or "")
            args = tc.get("args") or {}
            rd = tc.get("resultDisplay") if isinstance(tc.get("resultDisplay"), dict) else {}
            fpath = str(rd.get("filePath") or (args.get("file_path") if isinstance(args, dict) else "") or "")
            stat = rd.get("diffStat")
            if isinstance(stat, str):
                try:
                    stat = json.loads(stat.replace("'", '"'))
                except Exception:
                    stat = {}
            stat = stat if isinstance(stat, dict) else {}
            desc = str(tc.get("description") or (args.get("command") if isinstance(args, dict) else "") or fpath)
            yield _event(
                "tool", tool=name, file=fpath, ts=str(tc.get("timestamp") or ts), model=model,
                text=desc[:200],
                added=int(stat.get("model_added_lines") or 0),
                removed=int(stat.get("model_removed_lines") or 0),
                edit=name in _EDIT_TOOLS_GEMINI or bool(stat),
            )


# ---------------------------------------------------------------------------
# Antigravity (agy) — less documented format: best effort
# ---------------------------------------------------------------------------

def _agy_transcript(session: Session) -> Optional[Path]:
    from .scanner import get_agy_candidate_dirs
    for base in get_agy_candidate_dirs():
        cand = base / "brain" / session.session_id / ".system_generated" / "logs" / "transcript.jsonl"
        if cand.is_file():
            return cand
    return None


def _iter_agy(session: Session) -> Iterator[Dict[str, Any]]:
    path = _agy_transcript(session)
    if path:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                t = str(d.get("type") or "")
                ts = str(d.get("created_at") or d.get("timestamp") or "")
                content = d.get("content") or d.get("text") or d.get("response") or ""
                if not isinstance(content, str):
                    content = json.dumps(content, ensure_ascii=False)
                if t == "USER_INPUT":
                    m = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", content, re.S)
                    text = (m.group(1) if m else content).strip()
                    if text:
                        yield _event("user", text=text, ts=ts)
                elif any(k in t for k in ("RESPONSE", "MODEL", "PLANNER", "ASSISTANT")) and content.strip():
                    yield _event("assistant", text=content, ts=ts, model=str(d.get("model") or ""))
        return
    # No transcript: use the prompts recorded in history.jsonl
    from .scanner import get_agy_candidate_dirs
    for base in get_agy_candidate_dirs():
        hist = base / "history.jsonl"
        if not hist.is_file():
            continue
        with open(hist, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("conversationId") == session.session_id and d.get("type") != "slash_command":
                    text = str(d.get("display") or "").strip()
                    if text and not text.startswith("/"):
                        yield _event("user", text=text, ts=str(d.get("timestamp") or ""))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def iter_events(session: Session, include_usage: bool = False) -> Iterator[Dict[str, Any]]:
    """Conversation events in order. `include_usage` includes internal token usage events."""
    tool = (session.tool or "").lower()
    path = Path(session.chat_file_path) if session.chat_file_path else None
    try:
        if path and path.is_file() and "/projects/" in path.as_posix() and path.suffix == ".jsonl" and _looks_claude(path):
            gen = _iter_claude(path)
        elif path and path.is_file() and path.name.startswith("session-") and path.suffix == ".jsonl":
            gen = _iter_gemini(path)
        elif tool == "agy" or (path and "antigravity" in path.as_posix().lower()):
            gen = _iter_agy(session)
        elif path and path.is_file():
            gen = _iter_claude(path) if _looks_claude(path) else _iter_gemini(path)
        else:
            return
        for ev in gen:
            if ev["kind"] == "usage" and not include_usage:
                continue
            yield ev
    except Exception:
        return


def _looks_claude(path: Path) -> bool:
    try:
        from .scanner import get_claude_dir
        path.resolve().relative_to(get_claude_dir().resolve())
        return True
    except Exception:
        return False


def compute_insights(session: Session) -> Dict[str, Any]:
    """Main model, tokens per model (no duplicates), branch, changed files and lines."""
    usage_by_id: Dict[str, Any] = {}
    model_counter: Counter = Counter()
    branch = ""
    files: "OrderedDict[str, None]" = OrderedDict()
    added = removed = 0
    anon = 0
    for ev in iter_events(session, include_usage=True):
        if ev.get("branch"):
            branch = ev["branch"]
        if ev["kind"] == "usage":
            key = ev["usage_id"]
            if not key:
                anon += 1
                key = f"__{anon}"
            usage_by_id[key] = (ev["model"], ev["usage"])  # the last occurrence wins
        elif ev["kind"] == "assistant" and ev.get("model"):
            model_counter[ev["model"]] += 1
        elif ev["kind"] == "tool" and ev.get("edit"):
            if ev.get("file"):
                files[ev["file"]] = None
            added += int(ev.get("added") or 0)
            removed += int(ev.get("removed") or 0)

    usage_by_model: Dict[str, Dict[str, int]] = {}
    for model, usage in usage_by_id.values():
        agg = usage_by_model.setdefault(model, {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "reasoning": 0})
        for k in agg:
            agg[k] += int(usage.get(k, 0) or 0)
        model_counter[model] += 0
    main_model = ""
    if usage_by_model:
        main_model = max(usage_by_model, key=lambda m: usage_by_model[m]["output"] + usage_by_model[m]["input"])
    elif model_counter:
        main_model = model_counter.most_common(1)[0][0]
    return {
        "model": main_model,
        "usage_by_model": usage_by_model,
        "git_branch": branch,
        "files_touched": list(files.keys())[:200],
        "lines_added": added,
        "lines_removed": removed,
    }


def apply_insights(session: Session) -> Session:
    try:
        info = compute_insights(session)
    except Exception:
        return session
    session.model = info["model"]
    session.usage_by_model = info["usage_by_model"]
    session.git_branch = info["git_branch"] or session.git_branch
    session.files_touched = info["files_touched"]
    session.lines_added = info["lines_added"]
    session.lines_removed = info["lines_removed"]
    return session


def search_session(session: Session, pattern: "re.Pattern", max_hits: int = 3, context: int = 70) -> List[Dict[str, str]]:
    """Conversation snippets that match `pattern` (content search)."""
    hits: List[Dict[str, str]] = []
    for ev in iter_events(session):
        if ev["kind"] not in ("user", "assistant"):
            continue
        text = ev["text"]
        m = pattern.search(text)
        if not m:
            continue
        start = max(m.start() - context, 0)
        end = min(m.end() + context, len(text))
        snippet = " ".join(text[start:end].split())
        if any(h["snippet"].strip("…") == snippet for h in hits):
            continue  # same message rewritten (common in Gemini CLI)
        hits.append({
            "role": _("You") if ev["kind"] == "user" else _("AI"),
            "snippet": ("…" if start > 0 else "") + snippet + ("…" if end < len(text) else ""),
            "match": m.group(0),
            "ts": ev.get("ts", ""),
        })
        if len(hits) >= max_hits:
            break
    return hits
