"""
High-level aisessiontool features:
  - stats:   usage panel (tokens, estimated cost, models, projects, days)
  - grep:    search the full content of conversations
  - export:  export a session to Markdown
  - handoff: continue a session in another tool (Gemini <-> Claude <-> agy)
  - prune:   batch cleanup with preview
  - trash:   trash (deletions can be undone for 30 days)
"""

import json
import os
import re
import shutil
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .config import get_config_dir
from .i18n import _
from .models import TOOL_LABELS, Session
from .pricing import cost_of_usage, fmt_cost, fmt_tokens, session_cost, short_model
from .transcript import apply_insights, iter_events, search_session

TRASH_RETENTION_DAYS = 30


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def parse_ts(value: str) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        pass
    try:
        return datetime.fromtimestamp(float(value) / (1000 if float(value) > 1e11 else 1), tz=timezone.utc)
    except Exception:
        return None


def parse_age(text: str) -> timedelta:
    """'90d', '12w', '6m', '1y', '48h' -> timedelta."""
    m = re.fullmatch(r"\s*(\d+)\s*([hdwmy]?)\s*", (text or "").lower())
    if not m:
        raise ValueError(
            _("Invalid age: '{text}'. Use, for example, 90d, 12w, 6m, 1y or 48h.").format(text=text)
        )
    n, unit = int(m.group(1)), m.group(2) or "d"
    days = {"h": n / 24, "d": n, "w": n * 7, "m": n * 30, "y": n * 365}[unit]
    return timedelta(days=days)


def fmt_bytes(n: int) -> str:
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"


def ensure_insights(session: Session) -> Session:
    """Make sure model/tokens are computed (agy sessions and favorites without cache)."""
    if not session.usage_by_model and not session.model and session.chat_file_path:
        apply_insights(session)
    return session


def slugify(text: str, max_len: int = 50) -> str:
    s = re.sub(r"[^\w\-]+", "-", (text or "").strip().lower(), flags=re.UNICODE).strip("-")
    return (s[:max_len].strip("-")) or "session"


# ---------------------------------------------------------------------------
# 2. Statistics
# ---------------------------------------------------------------------------

def compute_stats(sessions: Iterable[Session], days: Optional[int] = 30) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=days) if days else None
    zero = lambda: {"sessions": 0, "messages": 0, "tokens": 0, "output": 0, "cache_read": 0, "cost": 0.0, "unpriced_tokens": 0}  # noqa: E731
    totals = zero()
    by_tool: Dict[str, Dict[str, Any]] = defaultdict(zero)
    by_model: Dict[str, Dict[str, Any]] = defaultdict(zero)
    by_project: Dict[str, Dict[str, Any]] = defaultdict(zero)
    by_day: Dict[str, Dict[str, Any]] = defaultdict(zero)
    ranked: List[Tuple[float, int, Session]] = []

    for s in sessions:
        dt = parse_ts(s.updated_at or s.created_at)
        if since and (not dt or dt < since):
            continue
        cost, _complete = session_cost(s)
        tok = s.total_tokens
        day = dt.astimezone().strftime("%Y-%m-%d") if dt else "?"
        unpriced = 0
        for model, usage in (s.usage_by_model or {}).items():
            mc = cost_of_usage(model, usage)
            b = by_model[model]
            b["sessions"] += 1
            b["tokens"] += sum(usage.values())
            b["output"] += usage.get("output", 0)
            b["cache_read"] += usage.get("cache_read", 0)
            if mc is None:
                b["unpriced_tokens"] += sum(usage.values())
                unpriced += sum(usage.values())
            else:
                b["cost"] += mc
        for bucket in (totals, by_tool[s.tool_label], by_project[s.project_name or "-"], by_day[day]):
            bucket["sessions"] += 1
            bucket["messages"] += s.message_count
            bucket["tokens"] += tok
            bucket["output"] += s.tokens["output"]
            bucket["cache_read"] += s.tokens["cache_read"]
            bucket["cost"] += cost or 0.0
            bucket["unpriced_tokens"] += unpriced
        ranked.append((cost or 0.0, tok, s))

    # "Who consumed the most" by tokens: works even for models without a registered price.
    ranked.sort(key=lambda x: (x[1], x[0]), reverse=True)
    return {
        "days": days,
        "totals": totals,
        "by_tool": dict(by_tool),
        "by_model": dict(by_model),
        "by_project": dict(by_project),
        "by_day": dict(by_day),
        "top": [(c, t, s) for c, t, s in ranked[:8]],
    }


def _bar(value: float, max_value: float, width: int = 24) -> str:
    if max_value <= 0:
        return ""
    n = int(round(width * value / max_value))
    return "█" * n + ("▏" if n == 0 and value > 0 else "")


def render_stats(stats: Dict[str, Any]) -> str:
    t = stats["totals"]
    period = _("last {days} days").format(days=stats["days"]) if stats["days"] else _("full history")
    out: List[str] = []
    out.append(_("aisessiontool usage — {period}").format(period=period))
    out.append("=" * 72)
    out.append(
        _("Sessions: {sessions}   Your messages: {messages}   "
          "Tokens: {tokens} (output {output}, cache {cache})").format(
            sessions=t["sessions"], messages=t["messages"], tokens=fmt_tokens(t["tokens"]),
            output=fmt_tokens(t["output"]), cache=fmt_tokens(t["cache_read"]),
        )
    )
    cost_line = _("Estimated cost (API price): US$ {cost}").format(cost=f"{t['cost']:,.2f}")
    if t["unpriced_tokens"]:
        cost_line += "  + " + _("{tokens} tokens from models with no registered price").format(
            tokens=fmt_tokens(t["unpriced_tokens"])
        )
    out.append(cost_line)
    out.append("")

    def table(title: str, rows: Dict[str, Dict[str, Any]], key: str = "tokens", limit: int = 10, label=lambda k: k):
        if not rows:
            return
        items = sorted(rows.items(), key=lambda kv: kv[1][key], reverse=True)[:limit]
        mx = max(v[key] for _unused, v in items) or 1
        out.append(title)
        out.append("-" * 72)
        for k, v in items:
            if v["unpriced_tokens"] and v["cost"] == 0:
                cost = _("no price")
            else:
                cost = f"US$ {v['cost']:,.2f}" + ("+" if v["unpriced_tokens"] else "")
            out.append(
                f"  {label(k)[:24]:<24} {fmt_tokens(v['tokens']):>7}  {cost:>12}  {v['sessions']:>3} sess  {_bar(v[key], mx, 18)}"
            )
        out.append("")

    table(_("By tool"), stats["by_tool"])
    table(_("By model"), stats["by_model"], label=short_model)
    table(_("By project (top 10)"), stats["by_project"])

    days = sorted(stats["by_day"].items())[-14:]
    if days:
        mx = max(v["tokens"] for _unused, v in days) or 1
        out.append(_("By day (last 14 with activity)"))
        out.append("-" * 72)
        for day, v in days:
            out.append(f"  {day}  {fmt_tokens(v['tokens']):>7}  {v['sessions']:>3} sess  {_bar(v['tokens'], mx, 30)}")
        out.append("")

    if stats["top"]:
        out.append(_("Sessions that consumed the most (tokens)"))
        out.append("-" * 72)
        for cost, tok, s in stats["top"]:
            c, complete = session_cost(s)
            out.append(
                f"  [{s.tool_label:<6}] {s.display_name[:30]:<30} {fmt_tokens(tok):>7}  {fmt_cost(c, complete):>12}  {s.short_id}"
            )
        out.append("")
    out.append(_("Costs are estimates based on public API prices (subscription plans are not charged per token)."))
    out.append(_("Adjust/add prices in ~/.aisessiontool/settings.json, key \"pricing\" (see: ast guide)."))
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 4. Content search
# ---------------------------------------------------------------------------

def compile_query(query: str, regex: bool = False, case_sensitive: bool = False) -> "re.Pattern":
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(query if regex else re.escape(query), flags)


def grep_sessions(
    sessions: Iterable[Session], query: str, regex: bool = False, case_sensitive: bool = False,
    max_hits_per_session: int = 3,
) -> List[Tuple[Session, List[Dict[str, str]]]]:
    pattern = compile_query(query, regex, case_sensitive)
    results = []
    for s in sessions:
        hits = search_session(s, pattern, max_hits=max_hits_per_session)
        if hits:
            s.search_snippet = f"{hits[0]['role']}: {hits[0]['snippet']}"
            results.append((s, hits))
    return results


# ---------------------------------------------------------------------------
# 5. Markdown export
# ---------------------------------------------------------------------------

def session_header_md(s: Session) -> List[str]:
    ensure_insights(s)
    cost, complete = session_cost(s)
    tok = s.tokens
    lines = [
        f"| {_('Field')} | {_('Value')} |",
        "| :--- | :--- |",
        f"| {_('Tool')} | {s.tool_label} |",
        f"| {_('Session ID')} | `{s.session_id}` |",
        f"| {_('Project')} | `{s.project_dir}` |",
    ]
    if s.git_branch:
        lines.append(f"| {_('Git branch')} | `{s.git_branch}` |")
    lines += [
        f"| {_('Created at')} | {s.created_at} |",
        f"| {_('Updated at')} | {s.updated_at} |",
        f"| {_('Your messages')} | {s.message_count} |",
    ]
    if s.model:
        lines.append(f"| {_('Model')} | {s.model} |")
    if s.total_tokens:
        lines.append(
            "| Tokens | "
            + _("input {input} · output {output} · cache {cache} · reasoning {reasoning}").format(
                input=fmt_tokens(tok["input"]), output=fmt_tokens(tok["output"]),
                cache=fmt_tokens(tok["cache_read"]), reasoning=fmt_tokens(tok["reasoning"]),
            )
            + " |"
        )
        lines.append(f"| {_('Estimated cost')} | {fmt_cost(cost, complete)} |")
    if s.files_touched:
        lines.append(
            f"| {_('Files changed')} | "
            + _("{count} (+{added} / -{removed} lines)").format(
                count=len(s.files_touched), added=s.lines_added, removed=s.lines_removed,
            )
            + " |"
        )
    if s.tags:
        lines.append(f"| Tags | {' '.join(s.tags)} |")
    return lines


def export_markdown(s: Session, include_tools: bool = True, max_chars_per_message: int = 0) -> str:
    out: List[str] = [f"# {s.display_name}", ""]
    out += session_header_md(s)
    if s.description and s.description != s.alias:
        out += ["", "## " + _("Notes"), "", s.description]
    if s.files_touched:
        out += ["", "## " + _("Files changed"), ""]
        out += [f"- `{f}`" for f in s.files_touched[:100]]
    out += ["", "## " + _("Conversation"), ""]
    pending_tools: List[str] = []

    def flush_tools():
        if pending_tools:
            out.append(
                "<details><summary>🔧 "
                + _("{count} tool action(s)").format(count=len(pending_tools))
                + "</summary>\n"
            )
            out.extend(pending_tools)
            out.append("\n</details>\n")
            pending_tools.clear()

    for ev in iter_events(s):
        if ev["kind"] == "tool":
            if include_tools:
                desc = ev["file"] or ev["text"]
                pending_tools.append(f"- `{ev['tool']}` {desc}".rstrip())
            continue
        flush_tools()
        text = ev["text"].strip()
        if max_chars_per_message and len(text) > max_chars_per_message:
            text = text[:max_chars_per_message] + " " + _("…[truncated]")
        when = f" · {ev['ts'][:16].replace('T', ' ')}" if ev.get("ts") else ""
        if ev["kind"] == "user":
            out += [f"### 👤 {_('You')}{when}", "", text, ""]
        else:
            model = f" ({ev['model']})" if ev.get("model") else ""
            out += [f"### 🤖 {s.tool_label}{model}{when}", "", text, ""]
    flush_tools()
    exported = _("Exported by aisessiontool on {date}.").format(date=datetime.now().strftime("%Y-%m-%d %H:%M"))
    out.append(f"\n---\n_{exported}_\n")
    return "\n".join(out)


def default_export_path(s: Session, directory: Optional[Path] = None) -> Path:
    base = directory or (get_config_dir() / "exports")
    base.mkdir(parents=True, exist_ok=True)
    return base / f"{slugify(s.display_name)}-{s.short_id}.md"


# ---------------------------------------------------------------------------
# 6. Continue in another tool (handoff)
# ---------------------------------------------------------------------------

# English source text; translated with _() when used.
HANDOFF_PROMPT = (
    "I am continuing work started in another AI tool ({source}). "
    "Read the context file at {file} (goal, decisions, changed files and the latest messages). "
    "Then summarize the current state and the next step in up to 5 lines, and ask whether you may proceed before changing files."
)


def build_handoff_context(s: Session, target_tool: str, last_messages: int = 12, max_chars: int = 2500) -> str:
    ensure_insights(s)
    events = [e for e in iter_events(s) if e["kind"] in ("user", "assistant")]
    first_user = next((e["text"] for e in events if e["kind"] == "user"), s.first_message)
    out: List[str] = [
        "# " + _("Context to continue the session: {name}").format(name=s.display_name),
        "",
        _("Original session in **{source}** (`{session_id}`), continuing in **{target}**.").format(
            source=s.tool_label, session_id=s.session_id,
            target=TOOL_LABELS.get(target_tool, target_tool.upper()),
        ),
        "",
    ]
    out += session_header_md(s)
    out += ["", "## " + _("Initial goal (first message)"), "", first_user[:4000], ""]
    if s.files_touched:
        out += ["## " + _("Files changed in the original session"), ""]
        out += [f"- `{f}`" for f in s.files_touched[:60]]
        out.append("")
    out += ["## " + _("Last {count} messages").format(count=min(last_messages, len(events))), ""]
    for e in events[-last_messages:]:
        text = e["text"].strip()
        if len(text) > max_chars:
            text = text[:max_chars] + " " + _("…[truncated]")
        who = _("User") if e["kind"] == "user" else _("AI ({tool})").format(tool=s.tool_label)
        out += [f"### {who}", "", text, ""]
    out += [
        "## " + _("Instructions"),
        "",
        _("- The project files are in the current directory; check their actual state before acting "
          "(the conversation above may be out of date)."),
        _("- Do not repeat work that is already done; continue from the last message."),
    ]
    return "\n".join(out)


def prepare_handoff(s: Session, target_tool: str) -> Tuple[Path, List[str]]:
    """Write the context file and return (file, command arguments to run in the project directory)."""
    from .launcher import find_executable
    hdir = get_config_dir() / "handoff"
    hdir.mkdir(parents=True, exist_ok=True)
    path = hdir / f"{s.short_id}-to-{target_tool}.md"
    path.write_text(build_handoff_context(s, target_tool), encoding="utf-8")
    prompt = _(HANDOFF_PROMPT).format(source=s.tool_label, file=str(path))
    exe = find_executable(target_tool) or target_tool
    if target_tool == "claude":
        args = [exe, prompt]                 # claude "<prompt>" starts an interactive session
    else:
        args = [exe, "-i", prompt]           # gemini/agy: -i runs the prompt and stays interactive
    return path, args


# ---------------------------------------------------------------------------
# 8. Batch cleanup (prune) and trash
# ---------------------------------------------------------------------------

def select_prune_candidates(
    sessions: Iterable[Session],
    older_than: Optional[timedelta] = None,
    bots: bool = False,
    hidden: bool = False,
    empty: bool = False,
    tool: Optional[str] = None,
    workspace: Optional[str] = None,
    include_saved: bool = False,
) -> List[Session]:
    now = datetime.now(timezone.utc)
    result = []
    for s in sessions:
        if s.is_saved and not include_saved:
            continue
        if tool and s.tool != tool:
            continue
        if workspace and workspace.lower() not in (s.project_name.lower(), *[p.lower() for p in Path(s.project_dir or "/").parts]):
            continue
        criteria = []
        if older_than is not None:
            dt = parse_ts(s.updated_at or s.created_at)
            criteria.append(bool(dt and now - dt >= older_than))
        if bots:
            criteria.append("#bot" in s.tags)
        if hidden:
            criteria.append(s.is_hidden)
        if empty:
            criteria.append(s.message_count <= 1)
        if criteria and all(criteria):
            result.append(s)
    return result


def _trash_root() -> Path:
    root = get_config_dir() / "trash"
    root.mkdir(parents=True, exist_ok=True)
    return root


def move_to_trash(session: Session, paths: List[Path]) -> Tuple[List[str], List[str]]:
    """Move the session files to the trash, keeping a manifest for restoring them."""
    entry = _trash_root() / f"{int(time.time())}-{session.session_id}"
    entry.mkdir(parents=True, exist_ok=True)
    moved, errors = [], []
    manifest = {"session": session.to_dict(), "deleted_at": datetime.now(timezone.utc).isoformat(), "items": []}
    for i, p in enumerate(paths):
        dest = entry / f"{i:03d}-{p.name}"
        try:
            shutil.move(str(p), str(dest))
            manifest["items"].append({"original": str(p), "stored": dest.name})
            moved.append(str(p))
        except Exception as e:
            errors.append(_("Error moving {path} to the trash: {error}").format(path=p, error=e))
    (entry / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return moved, errors


def list_trash() -> List[Dict[str, Any]]:
    items = []
    for entry in sorted(_trash_root().iterdir(), reverse=True):
        mf = entry / "manifest.json"
        if not mf.is_file():
            continue
        try:
            data = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            continue
        size = sum(f.stat().st_size for f in entry.rglob("*") if f.is_file())
        sess = Session.from_dict(data.get("session") or {})
        items.append({"entry": entry, "session": sess, "deleted_at": data.get("deleted_at", ""),
                      "items": data.get("items", []), "size": size})
    return items


def restore_from_trash(query: str) -> Tuple[bool, str]:
    q = (query or "").strip().lower()
    for item in list_trash():
        s = item["session"]
        if s.session_id.lower().startswith(q) or (s.alias and s.alias.lower() == q):
            entry = item["entry"]
            restored, errors = 0, []
            for it in item["items"]:
                src = entry / it["stored"]
                dst = Path(it["original"])
                if dst.exists():
                    errors.append(_("Already exists: {path}").format(path=dst))
                    continue
                try:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(src), str(dst))
                    restored += 1
                except Exception as e:
                    errors.append(f"{dst}: {e}")
            if s.is_saved:
                from .config import save_session
                save_session(s)
            if not errors:
                shutil.rmtree(entry, ignore_errors=True)
            msg = _("Session '{name}' ({short_id}) restored ({count} item(s)).").format(
                name=s.display_name, short_id=s.short_id, count=restored,
            )
            return (not errors), msg + ("" if not errors else " " + _("Warnings:") + " " + "; ".join(errors))
    return False, _("Nothing in the trash matches '{query}'. See with: ast trash").format(query=query)


def empty_trash(older_than_days: Optional[int] = None) -> Tuple[int, int]:
    """Empty the trash (or only items older than N days). Returns (items, bytes)."""
    count, freed = 0, 0
    limit = datetime.now(timezone.utc) - timedelta(days=older_than_days) if older_than_days is not None else None
    for item in list_trash():
        dt = parse_ts(item["deleted_at"])
        if limit and dt and dt > limit:
            continue
        freed += item["size"]
        shutil.rmtree(item["entry"], ignore_errors=True)
        count += 1
    return count, freed


def auto_purge_trash() -> None:
    """Remove trash items older than TRASH_RETENTION_DAYS (called at startup)."""
    try:
        root = get_config_dir() / "trash"
        if root.is_dir() and any(root.iterdir()):
            empty_trash(TRASH_RETENTION_DAYS)
    except Exception:
        pass
