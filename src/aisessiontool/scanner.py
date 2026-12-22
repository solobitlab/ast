"""
Smart session scanner for aisessiontool.
Scans the disk (~/.gemini/tmp/), correlates with projects.json and extracts
enriched metadata from each conversation, very fast and cross-platform.
"""

import glob
import json
import os
import platform
import re
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import unquote, urlparse

from .config import (
    DEFAULT_BOT_KEYWORDS,
    compute_is_hidden,
    delete_saved_session,
    get_shown_sessions,
    get_config_dir,
    get_hidden_sessions,
    is_session_hidden,
    is_workspace_hidden,
    load_saved_sessions,
    load_settings,
    unhide_session,
)
from .i18n import _
from .models import Session

# v2: the cache keeps only what was read from disk (no merged favorite metadata).
CACHE_VERSION = 3  # v3: includes model, tokens, branch and changed files
_CACHE_VERSION_KEY = "__cache_version__"

# Session IDs accepted for disk operations (prevents path traversal and glob wildcards).
_SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _load_session_cache() -> Dict[str, Any]:
    """Load the metadata cache of indexed sessions (discards old formats)."""
    cache_file = get_config_dir() / "sessions_cache.json"
    if cache_file.is_file():
        try:
            with open(cache_file, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get(_CACHE_VERSION_KEY) == CACHE_VERSION:
                return data
        except Exception:
            pass
    return {_CACHE_VERSION_KEY: CACHE_VERSION}


def _save_session_cache(cache: Dict[str, Any]) -> None:
    """Save the metadata cache atomically to disk, dropping entries of deleted files."""
    cache_file = get_config_dir() / "sessions_cache.json"
    for key in [k for k in cache if k != _CACHE_VERSION_KEY]:
        if not os.path.exists(key):
            cache.pop(key, None)
    cache[_CACHE_VERSION_KEY] = CACHE_VERSION
    try:
        tmp_file = cache_file.with_suffix(".tmp")
        with open(tmp_file, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        tmp_file.replace(cache_file)
    except Exception:
        pass


def _norm_path(p: str) -> str:
    """Normalize directory paths for cross-platform comparison (case-insensitive on Windows)."""
    if not p:
        return ""
    try:
        return os.path.normcase(os.path.normpath(str(Path(p).resolve())))
    except Exception:
        return os.path.normcase(os.path.normpath(p))


def uri_to_path(uri: str) -> str:
    """
    Convert a 'file://' URI (Linux, macOS or Windows) into a native system path.
    Examples:
      - file:///Users/willian/project -> /Users/willian/project
      - file:///c:/Users/willian/proj -> C:\\Users\\willian\\proj (on Windows)
      - file:///c%3A/Users/willian/proj -> C:\\Users\\willian\\proj
    """
    if not uri:
        return ""
    uri_str = uri.strip()
    if not uri_str.startswith("file://"):
        return uri_str

    parsed = urlparse(uri_str)
    raw_path = unquote(parsed.path or "")

    # In file:// URIs on Windows, the path comes as /C:/Users/... or /c:/Users/...
    if re.match(r"^/[a-zA-Z]:[/\\]", raw_path):
        raw_path = raw_path[1:]
        if platform.system().lower() == "windows":
            raw_path = raw_path.replace("/", "\\")

    return raw_path


def get_gemini_dir() -> Path:
    """Return the Gemini base directory (~/.gemini), cross-platform."""
    return Path.home() / ".gemini"


def get_claude_dir() -> Path:
    """Claude Code base directory (honors CLAUDE_CONFIG_DIR; default ~/.claude on every platform)."""
    custom = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    if custom:
        return Path(custom).expanduser()
    return Path.home() / ".claude"


def get_agy_candidate_dirs() -> List[Path]:
    """Possible Antigravity (agy) data directories on Linux, macOS and Windows."""
    dirs = [
        Path.home() / ".gemini" / "antigravity-cli",
        Path.home() / ".gemini" / "antigravity",
        Path.home() / "Library" / "Application Support" / "Antigravity",
        Path.home() / ".antigravity",
    ]
    if os.environ.get("APPDATA"):
        dirs.append(Path(os.environ["APPDATA"]) / "Antigravity")
    if os.environ.get("LOCALAPPDATA"):
        dirs.append(Path(os.environ["LOCALAPPDATA"]) / "Antigravity")
    if os.environ.get("USERPROFILE"):
        dirs.append(Path(os.environ["USERPROFILE"]) / ".gemini" / "antigravity-cli")
    unique: List[Path] = []
    seen: Set[str] = set()
    for d in dirs:
        key = _norm_path(str(d))
        if key not in seen:
            seen.add(key)
            unique.append(d)
    return unique


def apply_saved_metadata(sess: Session, saved_sessions: Dict[str, Session]) -> Session:
    """Overlay the user metadata (alias, tags, tool, folder) on a session read from disk."""
    saved = saved_sessions.get(sess.session_id)
    if not saved:
        sess.is_saved = False
        return sess
    tags = list(saved.tags or [])
    if "#bot" in (sess.tags or []) and "#bot" not in tags:
        tags.append("#bot")
    sess.alias = saved.alias or sess.alias
    sess.description = saved.description or sess.description
    sess.tags = tags
    sess.tool = saved.tool or sess.tool
    sess.project_dir = saved.project_dir or sess.project_dir
    sess.project_name = saved.project_name or sess.project_name
    sess.created_at = sess.created_at or saved.created_at
    sess.is_saved = True
    return sess


def get_projects_map() -> Tuple[Dict[str, str], Dict[str, str]]:
    """
    Return two dictionaries built from ~/.gemini/projects.json:
    1. path_to_slug: { '/path/to/project': 'slug-1' }
    2. slug_to_path: { 'slug-1': '/path/to/project' }
    """
    pfile = get_gemini_dir() / "projects.json"
    path_to_slug: Dict[str, str] = {}
    slug_to_path: Dict[str, str] = {}

    if pfile.is_file():
        try:
            with open(pfile, "r", encoding="utf-8") as f:
                data = json.load(f)
            projects = data.get("projects", {})
            for pdir, slug in projects.items():
                pdir_clean = str(Path(pdir).resolve())
                path_to_slug[pdir_clean] = slug
                slug_to_path[slug] = pdir_clean
        except Exception:
            pass

    return path_to_slug, slug_to_path


def resolve_project_dir_for_slug(slug: str, slug_to_path: Dict[str, str]) -> str:
    """Resolve the project directory from the slug."""
    if slug in slug_to_path:
        return slug_to_path[slug]

    # Check for .project_root in history/<slug>
    root_file = get_gemini_dir() / "history" / slug / ".project_root"
    if root_file.is_file():
        try:
            txt = root_file.read_text(encoding="utf-8").strip()
            if txt and Path(txt).is_dir():
                return txt
        except Exception:
            pass

    return str(Path.home())


def extract_workspace_from_text(text: str) -> Optional[str]:
    """Extract the Workspace Directories path from a <session_context> block."""
    match = re.search(r"-\s+\*\*Workspace Directories:\*\*\s*\n\s*-\s+([^\n]+)", text)
    if match:
        candidate = match.group(1).strip()
        if candidate and Path(candidate).is_dir():
            return candidate
    return None


def is_bot_session(
    project_name: str = "",
    project_dir: str = "",
    prompt_text: str = "",
    bot_workspaces: Optional[List[str]] = None,
    bot_keywords: Optional[List[str]] = None,
) -> bool:
    """
    Thoroughly determine whether a session belongs to a bot or automated process,
    checking the workspace name, parts of the directory path or keywords in the prompts.
    """
    settings = load_settings()
    workspaces = bot_workspaces or settings.get("bot_workspaces", [])
    keywords = bot_keywords or settings.get("bot_keywords", DEFAULT_BOT_KEYWORDS)

    pname_lower = (project_name or "").lower().strip()
    pdir_lower = (project_dir or "").lower().strip()

    # 1. Check exact or partial match with automated workspace names
    for ws in workspaces:
        ws_lower = ws.lower().strip()
        if not ws_lower:
            continue
        if ws_lower == pname_lower:
            return True
        if f"_{ws_lower}" in pname_lower or f"{ws_lower}_" in pname_lower:
            return True
        if f"-{ws_lower}" in pname_lower or f"{ws_lower}-" in pname_lower:
            return True
        if ws_lower in pname_lower:
            return True
        if project_dir:
            try:
                parts = [p.lower() for p in Path(project_dir).parts]
                if ws_lower in parts:
                    return True
            except Exception:
                pass
        if ws_lower in pdir_lower:
            return True

    # 2. Check keywords in the prompt
    if prompt_text:
        text_lower = prompt_text.lower()
        for kw in keywords:
            if kw.lower().strip() in text_lower:
                return True

    return False


def is_automated_prompt(text: str) -> bool:
    """Detect whether a message was generated automatically by crons, benchmark scripts or headless agents."""
    return is_bot_session(prompt_text=text)


def parse_session_file(
    file_path: Path,
    slug: str,
    slug_to_path: Dict[str, str],
    saved_sessions: Dict[str, Session],
) -> Optional[Session]:
    """Read the .jsonl chat file surgically and extract the essential metadata."""
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            first_line = f.readline()
            if not first_line:
                return None
            try:
                header = json.loads(first_line)
            except Exception:
                return None

            session_id = header.get("sessionId", "")
            if not session_id:
                # Try to extract it from the file name: session-YYYY-MM-DDTHH-MM-<short_id>.jsonl
                match = re.search(r"session-.*?([a-f0-9]{8,})\.jsonl$", file_path.name)
                if match:
                    session_id = match.group(1)
                else:
                    return None

            start_time = header.get("startTime", "")
            last_updated = header.get("lastUpdated", start_time)

            project_dir = slug_to_path.get(slug, "")
            first_user_msg = ""
            last_user_msg = ""
            total_messages = 0
            is_automated = False
            detected_tool = "gemini"

            # Read additional messages to get the first interactions and the workspace path
            for i, line in enumerate(f):
                if i > 50 or (total_messages >= 2 and project_dir and i > 15):
                    break
                line_str = line.strip()
                if not line_str:
                    continue
                # Fast path: skip lines that are neither user messages nor context
                if not ('"type":"user"' in line_str or '"type": "user"' in line_str or 'session_context' in line_str or 'messages' in line_str):
                    continue
                try:
                    d = json.loads(line_str)
                except Exception:
                    continue

                # Extract user messages
                user_msgs = []
                if d.get("type") == "user":
                    user_msgs.append(d)
                elif "$set" in d and "messages" in d["$set"]:
                    user_msgs.extend([
                        m for m in d["$set"]["messages"]
                        if isinstance(m, dict) and m.get("type") == "user"
                    ])

                for m in user_msgs:
                    total_messages += 1
                    content = m.get("content", "")
                    if isinstance(content, list):
                        content = " ".join(
                            x.get("text", "") for x in content if isinstance(x, dict)
                        )
                    cnt_str = str(content).strip()

                    # Look for the workspace directory if not resolved yet
                    if not project_dir and "<session_context>" in cnt_str:
                        ws = extract_workspace_from_text(cnt_str)
                        if ws:
                            project_dir = ws

                    # Strip the initial context wrapper to get the user's intent
                    cleaned = cnt_str
                    if "</session_context>" in cleaned:
                        cleaned = cleaned.split("</session_context>")[-1].strip()
                    elif cleaned.startswith("<session_context>"):
                        cleaned = ""

                    if cleaned:
                        if not first_user_msg:
                            first_user_msg = cleaned.replace("\n", " ")[:120]
                            if is_automated_prompt(cleaned):
                                is_automated = True
                        last_user_msg = cleaned.replace("\n", " ")[:120]

            if not project_dir:
                project_dir = resolve_project_dir_for_slug(slug, slug_to_path)

            proj_path = Path(project_dir)
            project_name = proj_path.name or slug

            # Thorough bot check by workspace, directory or prompt
            if is_bot_session(project_name=project_name, project_dir=project_dir, prompt_text=first_user_msg or last_user_msg):
                is_automated = True

            # If it is already a saved/favorite session, merge with the registered metadata
            saved = saved_sessions.get(session_id)
            if saved:
                saved_tags = list(saved.tags or [])
                if is_automated and "#bot" not in saved_tags:
                    saved_tags.append("#bot")
                sess = Session(
                    session_id=session_id,
                    tool=saved.tool or detected_tool,
                    alias=saved.alias,
                    description=saved.description,
                    project_dir=saved.project_dir or project_dir,
                    project_name=saved.project_name or project_name,
                    tags=saved_tags,
                    created_at=saved.created_at or start_time,
                    updated_at=last_updated or saved.updated_at,
                    is_saved=True,
                    message_count=total_messages or saved.message_count,
                    first_message=first_user_msg or saved.first_message,
                    last_message=last_user_msg or saved.last_message,
                    chat_file_path=str(file_path),
                )
            else:
                sess = Session(
                    session_id=session_id,
                    tool=detected_tool,
                    alias="",
                    description="",
                    project_dir=project_dir,
                    project_name=project_name,
                    tags=["#bot"] if is_automated else [],
                    created_at=start_time,
                    updated_at=last_updated,
                    is_saved=False,
                    message_count=total_messages,
                    first_message=first_user_msg,
                    last_message=last_user_msg,
                    chat_file_path=str(file_path),
                )

            return sess
    except Exception:
        return None


def scan_agy_sessions(
    filter_bots: bool = False,
    current_dir_only: bool = False,
    limit: int = 100,
) -> List[Session]:
    """
    Scan native Antigravity (agy) conversations on every platform:
    - Linux: ~/.gemini/antigravity-cli or ~/.antigravity
    - macOS: ~/.gemini/antigravity-cli or ~/Library/Application Support/Antigravity
    - Windows: %USERPROFILE%\\.gemini\\antigravity-cli, %APPDATA%\\Antigravity or %LOCALAPPDATA%\\Antigravity
    """
    candidates_dirs = get_agy_candidate_dirs()

    # Deduplicate valid directories, keeping the order
    valid_dirs: List[Path] = []
    seen_dirs: Set[str] = set()
    for d in candidates_dirs:
        try:
            if not d.is_dir():
                continue
            has_agy_data = (
                (d / "conversations").is_dir()
                or (d / "brain").is_dir()
                or (d / "conversation_summaries.db").is_file()
            )
            if not has_agy_data:
                continue
            norm_d = _norm_path(str(d))
            if norm_d not in seen_dirs:
                seen_dirs.add(norm_d)
                valid_dirs.append(d)
        except Exception:
            continue

    if not valid_dirs:
        return []

    pwd_norm = _norm_path(str(Path.cwd()))
    results: List[Session] = []
    seen_cids: Set[str] = set()

    for agy_dir in valid_dirs:
        dir_map: Dict[str, str] = {}
        title_map: Dict[str, str] = {}
        preview_map: Dict[str, str] = {}
        updated_map: Dict[str, str] = {}
        created_map: Dict[str, str] = {}
        steps_map: Dict[str, int] = {}
        subagent_cids: Set[str] = set()
        history_first_msg: Dict[str, str] = {}
        history_last_msg: Dict[str, str] = {}

        # 1. Read cache/last_conversations.json if it exists
        last_convs_file = agy_dir / "cache" / "last_conversations.json"
        if last_convs_file.is_file():
            try:
                with open(last_convs_file, "r", encoding="utf-8") as f:
                    raw_dirs = json.load(f)
                if isinstance(raw_dirs, dict):
                    for pdir, cid in raw_dirs.items():
                        if cid and pdir:
                            dir_map[str(cid)] = uri_to_path(str(pdir))
            except Exception:
                pass

        # 2. Read history.jsonl to map conversationId -> workspace and user prompts
        history_file = agy_dir / "history.jsonl"
        if history_file.is_file():
            try:
                with open(history_file, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line_str = line.strip()
                        if not line_str:
                            continue
                        try:
                            item = json.loads(line_str)
                        except Exception:
                            continue
                        cid = item.get("conversationId")
                        if not cid:
                            continue
                        ws = item.get("workspace")
                        if ws:
                            dir_map[cid] = uri_to_path(str(ws))
                        if item.get("type") != "slash_command":
                            disp = str(item.get("display", "")).strip()
                            if disp and not disp.startswith("/"):
                                clean_disp = disp.replace("\n", " ")[:120]
                                if cid not in history_first_msg:
                                    history_first_msg[cid] = clean_disp
                                history_last_msg[cid] = clean_disp
            except Exception:
                pass

        # 3. Read conversation_summaries.db (agy's official SQLite with titles, workspaces and timestamps)
        summary_db = agy_dir / "conversation_summaries.db"
        if summary_db.is_file():
            try:
                conn = sqlite3.connect(str(summary_db), timeout=2.0)
                conn.row_factory = sqlite3.Row
                rows = conn.execute(
                    "SELECT conversation_id, title, preview, step_count, "
                    "last_modified_time, last_user_input_time, workspace_uris, parent_conversation_id "
                    "FROM conversation_summaries ORDER BY last_modified_time DESC"
                ).fetchall()
                conn.close()
                for row in rows:
                    cid = row["conversation_id"]
                    if not cid:
                        continue
                    if row["title"]:
                        title_map[cid] = str(row["title"]).strip()
                    if row["preview"]:
                        preview_map[cid] = str(row["preview"]).replace("\n", " ").strip()[:120]
                    if row["step_count"]:
                        steps_map[cid] = int(row["step_count"])
                    if row["last_modified_time"]:
                        updated_map[cid] = str(row["last_modified_time"]).strip()
                    if row["last_user_input_time"]:
                        created_map[cid] = str(row["last_user_input_time"]).strip()
                    if row["parent_conversation_id"]:
                        subagent_cids.add(cid)
                    ws_raw = row["workspace_uris"]
                    if ws_raw:
                        try:
                            uris = json.loads(ws_raw)
                            if isinstance(uris, list) and uris:
                                resolved_ws = uri_to_path(str(uris[0]))
                                if resolved_ws:
                                    dir_map[cid] = resolved_ws
                        except Exception:
                            pass
            except Exception:
                pass

        # 4. Collect conversation files (.db in conversations/ + folders in brain/)
        conv_candidates: List[Tuple[str, float, Path]] = []
        seen_local: Set[str] = set()

        conv_dir = agy_dir / "conversations"
        if conv_dir.is_dir():
            for db_path in conv_dir.glob("*.db"):
                cid = db_path.stem
                if cid and cid not in seen_local:
                    seen_local.add(cid)
                    try:
                        mtime = os.path.getmtime(db_path)
                    except Exception:
                        mtime = 0.0
                    conv_candidates.append((cid, mtime, db_path))

        brain_dir = agy_dir / "brain"
        if brain_dir.is_dir():
            for bpath in brain_dir.iterdir():
                if bpath.is_dir() and not bpath.name.startswith("."):
                    cid = bpath.name
                    if cid not in seen_local:
                        seen_local.add(cid)
                        tfile = bpath / ".system_generated" / "logs" / "transcript.jsonl"
                        ref_path = tfile if tfile.is_file() else bpath
                        try:
                            mtime = os.path.getmtime(ref_path)
                        except Exception:
                            mtime = 0.0
                        conv_candidates.append((cid, mtime, ref_path))

        # Sort by most recently modified
        conv_candidates.sort(key=lambda item: item[1], reverse=True)

        for cid, mtime, ref_path in conv_candidates:
            if len(results) >= limit:
                break
            if cid in seen_cids:
                continue
            seen_cids.add(cid)

            is_subagent = cid in subagent_cids
            tags: List[str] = ["#bot"] if is_subagent else []
            if filter_bots and "#bot" in tags:
                continue

            pdir = dir_map.get(cid, "")

            # Try to extract messages, timestamps and workspace from the transcript
            transcript_file = (
                agy_dir / "brain" / cid / ".system_generated" / "logs" / "transcript.jsonl"
            )
            first_msg = ""
            last_msg = ""
            created_at = ""
            updated_at = (
                updated_map.get(cid)
                or (datetime.fromtimestamp(mtime).isoformat() if mtime > 0 else "")
            )
            msg_count = 0

            if transcript_file.is_file():
                try:
                    with open(transcript_file, "r", encoding="utf-8", errors="ignore") as f:
                        for line in f:
                            line_str = line.strip()
                            if not line_str:
                                continue
                            try:
                                d = json.loads(line_str)
                            except Exception:
                                continue
                            if d.get("type") == "USER_INPUT":
                                msg_count += 1
                                cnt = str(d.get("content", ""))
                                if not pdir and "Command Working Directory:" in cnt:
                                    m_cwd = re.search(r"Command Working Directory:\s*([^\n\r]+)", cnt)
                                    if m_cwd:
                                        pdir = m_cwd.group(1).strip()

                                user_text = ""
                                if "<USER_REQUEST>" in cnt:
                                    user_text = (
                                        cnt.split("<USER_REQUEST>", 1)[1]
                                        .split("</USER_REQUEST>", 1)[0]
                                        .strip()
                                    )
                                else:
                                    user_text = cnt[:120].strip()

                                if user_text:
                                    clean_text = user_text.replace("\n", " ")[:120]
                                    if not first_msg:
                                        first_msg = clean_text
                                        created_at = d.get("created_at", "")
                                        if is_automated_prompt(clean_text) and "#bot" not in tags:
                                            tags.append("#bot")
                                    last_msg = clean_text
                except Exception:
                    pass

            if filter_bots and "#bot" in tags:
                continue

            if not pdir:
                pdir = str(Path.home())

            if current_dir_only and not _norm_path(pdir).startswith(pwd_norm):
                continue

            pname = Path(pdir).name or "workspace"

            if not first_msg:
                first_msg = history_first_msg.get(cid) or preview_map.get(cid, "")
            if not last_msg:
                last_msg = history_last_msg.get(cid) or first_msg
            if msg_count == 0 and cid in steps_map:
                msg_count = steps_map[cid]
            if not created_at:
                created_at = created_map.get(cid) or updated_at

            title = title_map.get(cid, "")

            # Bot check by workspace or content in agy
            if is_bot_session(project_name=pname, project_dir=pdir, prompt_text=first_msg or last_msg or title):
                if "#bot" not in tags:
                    tags.append("#bot")

            if filter_bots and "#bot" in tags:
                continue

            sess = Session(
                session_id=cid,
                tool="agy",
                alias=title,
                description=title,
                project_dir=pdir,
                project_name=pname,
                tags=tags,
                created_at=created_at,
                updated_at=updated_at,
                is_saved=False,
                message_count=msg_count,
                first_message=first_msg,
                last_message=last_msg,
                chat_file_path=str(ref_path),
            )
            results.append(sess)

    return results


def _session_from_cache(cache: Dict[str, Any], key: str, mtime: float, size: int) -> Optional[Session]:
    cached = cache.get(key)
    if not isinstance(cached, dict) or cached.get("mtime") != mtime or cached.get("size") != size:
        return None
    try:
        raw = cached.get("data")
        return Session.from_dict(raw) if raw else None
    except Exception:
        return None


def _apply_insights_safe(sess: Session) -> None:
    """Extract model/tokens/branch/files from the full history (the result goes to the cache)."""
    try:
        from .transcript import apply_insights
        apply_insights(sess)
    except Exception:
        pass


def _store_in_cache(cache: Dict[str, Any], key: str, mtime: float, size: int, sess: Session) -> None:
    data = sess.to_dict()
    data["is_saved"] = False
    cache[key] = {"mtime": mtime, "size": size, "data": data}


# Claude Code messages that are not text typed by the user.
_CLAUDE_NOISE_PREFIXES = (
    "<command-",
    "<local-command",
    "<system-reminder>",
    "<bash-",
    "<user-prompt-submit-hook>",
    "Caveat:",
    "[Request interrupted",
    "This session is being continued",
)


def _claude_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            str(x.get("text", ""))
            for x in content
            if isinstance(x, dict) and x.get("type") == "text"
        ]
        return " ".join(parts)
    return ""


def parse_claude_session_file(file_path: Path) -> Optional[Session]:
    """Read a Claude Code transcript (~/.claude/projects/<slug>/<id>.jsonl) and extract metadata."""
    session_id = file_path.stem
    if not _SAFE_ID_RE.match(session_id):
        return None
    cwd = ""
    entrypoint = ""
    created_at = ""
    first_msg = ""
    last_msg = ""
    title = ""
    summary = ""
    count = 0
    try:
        with open(file_path, "rb") as f:
            for raw in f:
                if b'"type":"user"' in raw or b'"type": "user"' in raw:
                    if b'"tool_use_id"' in raw:
                        continue  # tool result, not a human message
                    try:
                        d = json.loads(raw)
                    except Exception:
                        continue
                    if d.get("type") != "user":
                        continue
                    cwd = cwd or str(d.get("cwd") or "")
                    entrypoint = entrypoint or str(d.get("entrypoint") or "")
                    created_at = created_at or str(d.get("timestamp") or "")
                    if d.get("isMeta") or d.get("isSidechain"):
                        continue
                    msg = d.get("message") or {}
                    text = _claude_text(msg.get("content") if isinstance(msg, dict) else "").strip()
                    if not text or text.startswith(_CLAUDE_NOISE_PREFIXES):
                        continue
                    count += 1
                    clean = " ".join(text.split())[:120]
                    if not first_msg:
                        first_msg = clean
                    last_msg = clean
                elif b'"ai-title"' in raw or b'"type":"summary"' in raw:
                    try:
                        d = json.loads(raw)
                    except Exception:
                        continue
                    if d.get("type") == "ai-title" and d.get("aiTitle"):
                        title = str(d["aiTitle"]).strip()
                    elif d.get("type") == "summary" and d.get("summary"):
                        summary = str(d["summary"]).strip()
                elif not cwd and b'"cwd"' in raw:
                    try:
                        d = json.loads(raw)
                        cwd = str(d.get("cwd") or "")
                    except Exception:
                        pass
    except Exception:
        return None

    if count == 0:
        return None  # empty session: Claude Code cannot resume it

    try:
        mtime = os.path.getmtime(file_path)
        updated_at = datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()
    except Exception:
        updated_at = created_at

    project_dir = cwd or str(Path.home())
    project_name = Path(project_dir).name or "workspace"
    tags: List[str] = []
    if entrypoint.startswith("sdk") or is_bot_session(project_name, project_dir, first_msg):
        tags.append("#bot")
    name = title or summary
    return Session(
        session_id=session_id,
        tool="claude",
        alias=name,
        description=name,
        project_dir=project_dir,
        project_name=project_name,
        tags=tags,
        created_at=created_at or updated_at,
        updated_at=updated_at,
        is_saved=False,
        message_count=count,
        first_message=first_msg,
        last_message=last_msg,
        chat_file_path=str(file_path),
    )


def scan_claude_sessions(
    session_cache: Dict[str, Any],
    filter_bots: bool = False,
    current_dir_only: bool = False,
    limit: int = 100,
) -> Tuple[List[Session], bool]:
    """Scan Claude Code sessions. Returns (sessions, cache_changed)."""
    projects_dir = get_claude_dir() / "projects"
    if not projects_dir.is_dir():
        return [], False

    files: List[Tuple[float, int, str]] = []
    for fpath_str in glob.glob(str(projects_dir / "*" / "*.jsonl")):
        if os.path.basename(fpath_str).startswith("agent-"):
            continue  # subagent transcripts from old versions
        try:
            st = os.stat(fpath_str)
        except Exception:
            continue
        files.append((st.st_mtime, st.st_size, fpath_str))
    files.sort(reverse=True)

    pwd_norm = _norm_path(str(Path.cwd()))
    results: List[Session] = []
    dirty = False
    for mtime, size, fpath_str in files:
        if len(results) >= limit:
            break
        sess = _session_from_cache(session_cache, fpath_str, mtime, size)
        if not sess:
            sess = parse_claude_session_file(Path(fpath_str))
            if not sess:
                continue
            _apply_insights_safe(sess)
            _store_in_cache(session_cache, fpath_str, mtime, size, sess)
            dirty = True
        if filter_bots and "#bot" in sess.tags:
            continue
        if current_dir_only and not _norm_path(sess.project_dir).startswith(pwd_norm):
            continue
        results.append(sess)
    return results, dirty


def scan_all_sessions(
    filter_bots: bool = False,
    current_dir_only: bool = False,
    saved_only: bool = False,
    include_hidden: bool = False,
    hidden_only: bool = False,
    limit: int = 150,
    tool_filter: Optional[str] = None,
) -> List[Session]:
    """
    Scan every available session (Gemini CLI, Claude Code and Antigravity).
    Returns a list with favorites on top, sorted by most recent date.
    """
    settings = load_settings()
    active_tool_filter = (tool_filter or settings.get("tool_filter") or "all").strip().lower()
    if active_tool_filter in ("auto", ""):
        active_tool_filter = "all"

    hidden_set = set(get_hidden_sessions())
    shown_set = set(get_shown_sessions())
    saved_sessions = load_saved_sessions()

    if saved_only:
        res = list(saved_sessions.values())
        if active_tool_filter in ("gemini", "agy", "claude"):
            res = [s for s in res if s.tool.lower() == active_tool_filter]
        for s in res:
            s.is_hidden = compute_is_hidden(s.session_id, s.project_name, s.project_dir, hidden_set, shown_set)
        if hidden_only:
            res = [s for s in res if s.is_hidden]
        elif not include_hidden:
            res = [s for s in res if not s.is_hidden]
        if filter_bots:
            res = [
                s for s in res
                if not ("#bot" in s.tags or is_bot_session(s.project_name, s.project_dir, s.first_message or s.alias))
            ]
        res.sort(key=lambda s: s.updated_at or s.created_at, reverse=True)
        return res

    pwd = str(Path.cwd().resolve())
    pwd_norm = _norm_path(pwd)
    discovered: Dict[str, Session] = {}
    session_cache = _load_session_cache()
    cache_dirty = False

    # 1. Scan Gemini CLI sessions (~/.gemini/tmp) if applicable
    if active_tool_filter in ("all", "gemini"):
        path_to_slug, slug_to_path = get_projects_map()
        current_slug = path_to_slug.get(pwd)
        tmp_dir = get_gemini_dir() / "tmp"

        if tmp_dir.is_dir():
            patterns = []
            if current_dir_only and current_slug:
                patterns.append(tmp_dir / current_slug / "chats" / "session-*.jsonl")
            else:
                if current_slug:
                    patterns.append(tmp_dir / current_slug / "chats" / "session-*.jsonl")
                patterns.append(tmp_dir / "*" / "chats" / "session-*.jsonl")

            seen_files = set()
            for pat in patterns:
                files = glob.glob(str(pat))
                files.sort(key=lambda p: os.path.getmtime(p), reverse=True)

                for fpath_str in files:
                    if len(discovered) >= limit:
                        break
                    if fpath_str in seen_files:
                        continue
                    seen_files.add(fpath_str)

                    try:
                        st = os.stat(fpath_str)
                        mtime = st.st_mtime
                        size = st.st_size
                    except Exception:
                        continue

                    fpath = Path(fpath_str)
                    slug = fpath.parent.parent.name

                    # Try the instant cache (raw disk data, without favorites)
                    sess = _session_from_cache(session_cache, fpath_str, mtime, size)
                    if not sess:
                        sess = parse_session_file(fpath, slug, slug_to_path, {})
                        if sess:
                            _apply_insights_safe(sess)
                            _store_in_cache(session_cache, fpath_str, mtime, size, sess)
                            cache_dirty = True

                    if not sess:
                        continue
                    sess = apply_saved_metadata(sess, saved_sessions)

                    if filter_bots and ("#bot" in sess.tags or is_bot_session(sess.project_name, sess.project_dir, sess.first_message)):
                        continue

                    if current_dir_only and current_slug and slug != current_slug:
                        continue

                    if sess.session_id not in discovered:
                        discovered[sess.session_id] = sess

    # 2. Scan Claude Code sessions (~/.claude/projects) if applicable
    if active_tool_filter in ("all", "claude"):
        try:
            claude_sessions, claude_dirty = scan_claude_sessions(
                session_cache,
                filter_bots=filter_bots,
                current_dir_only=current_dir_only,
                limit=limit,
            )
            cache_dirty = cache_dirty or claude_dirty
            for csess in claude_sessions:
                if csess.session_id not in discovered:
                    discovered[csess.session_id] = apply_saved_metadata(csess, saved_sessions)
        except Exception:
            pass

    if cache_dirty:
        _save_session_cache(session_cache)

    # 3. Scan native Antigravity (agy) sessions if applicable
    if active_tool_filter in ("all", "agy"):
        try:
            agy_sessions = scan_agy_sessions(
                filter_bots=filter_bots,
                current_dir_only=current_dir_only,
                limit=limit,
            )
            for asess in agy_sessions:
                if asess.session_id not in discovered:
                    discovered[asess.session_id] = apply_saved_metadata(asess, saved_sessions)
        except Exception:
            pass

    # 4. Make sure every matching saved/favorite session is present
    for sid, s in saved_sessions.items():
        if active_tool_filter in ("gemini", "agy", "claude") and s.tool.lower() != active_tool_filter:
            continue
        if sid not in discovered:
            if not current_dir_only or (s.project_dir and _norm_path(s.project_dir).startswith(pwd_norm)):
                discovered[sid] = s

    # Mark the hidden state (specific session or hidden workspace/folder)
    for s in discovered.values():
        s.is_hidden = compute_is_hidden(s.session_id, s.project_name, s.project_dir, hidden_set, shown_set)

    # Strict bot filter for every discovered session
    if filter_bots:
        discovered = {
            sid: s for sid, s in discovered.items()
            if not ("#bot" in s.tags or is_bot_session(s.project_name, s.project_dir, s.first_message or s.alias))
        }

    # Hidden sessions filter
    if hidden_only:
        discovered = {sid: s for sid, s in discovered.items() if s.is_hidden}
    elif not include_hidden:
        discovered = {sid: s for sid, s in discovered.items() if not s.is_hidden}

    # Final ordering:
    # 1. Favorites/saved first
    # 2. Most recent update date
    result = list(discovered.values())
    result.sort(
        key=lambda s: (
            1 if s.is_saved else 0,
            s.updated_at or s.created_at or ""
        ),
        reverse=True,
    )
    return result


def _is_within(path: Path, base: Path) -> bool:
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except Exception:
        return False


def _remove_path(path: Path, removed: List[str], errors: List[str]) -> None:
    """Remove a file or folder (tolerates read-only attributes on Windows)."""
    def _on_error(func, p, _exc):
        try:
            os.chmod(p, 0o700)
            func(p)
        except Exception as err:
            errors.append(_("Error removing {path}: {error}").format(path=p, error=err))

    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, onerror=_on_error)
        elif path.exists() or path.is_symlink():
            try:
                path.unlink()
            except PermissionError:
                os.chmod(path, 0o600)
                path.unlink()
        else:
            return
        if not path.exists():
            removed.append(str(path))
    except Exception as e:
        errors.append(_("Error removing {path}: {error}").format(path=path, error=e))


def _gemini_paths_for(session_id: str) -> List[Path]:
    tmp_dir = get_gemini_dir() / "tmp"
    if not tmp_dir.is_dir():
        return []
    paths: List[Path] = []
    short_id = session_id[:8]
    for f in tmp_dir.glob(f"*/chats/session-*{short_id}*.jsonl"):
        # The file name only has the first 8 characters: confirm through the header.
        try:
            with open(f, "r", encoding="utf-8", errors="ignore") as fh:
                header_id = str(json.loads(fh.readline() or "{}").get("sessionId", ""))
        except Exception:
            header_id = ""
        if header_id == session_id or (not header_id and len(session_id) <= 8):
            paths.append(f)
    paths.extend(tmp_dir.glob(f"*/chats/{session_id}"))            # subagents
    paths.extend(tmp_dir.glob(f"*/tool-outputs/session-{session_id}"))
    return paths


def _claude_paths_for(session_id: str) -> List[Path]:
    base = get_claude_dir()
    paths: List[Path] = []
    projects = base / "projects"
    if projects.is_dir():
        paths.extend(projects.glob(f"*/{session_id}.jsonl"))
        paths.extend(projects.glob(f"*/{session_id}"))  # subagents and tool-results
    for sub in ("session-env", "file-history"):
        cand = base / sub / session_id
        if cand.exists():
            paths.append(cand)
    todos = base / "todos"
    if todos.is_dir():
        paths.extend(todos.glob(f"{session_id}-*.json"))
    return paths


def _agy_paths_for(session_id: str) -> List[Path]:
    paths: List[Path] = []
    for agy_dir in get_agy_candidate_dirs():
        if not agy_dir.is_dir():
            continue
        conv_db = agy_dir / "conversations" / f"{session_id}.db"
        paths.extend([conv_db, conv_db.with_suffix(".db-wal"), conv_db.with_suffix(".db-shm")])
        paths.append(agy_dir / "brain" / session_id)
        paths.append(agy_dir / "implicit" / f"{session_id}.pb")
        paths.append(agy_dir / "annotations" / f"{session_id}.pbtxt")
    return [p for p in paths if p.exists()]


def _delete_agy_summary_rows(session_id: str) -> None:
    for agy_dir in get_agy_candidate_dirs():
        sum_db = agy_dir / "conversation_summaries.db"
        if not sum_db.is_file():
            continue
        try:
            conn = sqlite3.connect(str(sum_db), timeout=2.0)
            try:
                conn.execute("DELETE FROM conversation_summaries WHERE conversation_id = ?", (session_id,))
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass


def collect_session_paths(session: Session) -> List[Path]:
    """Every history file/folder of a session (all tools), without duplicates."""
    sid = (session.session_id or "").strip()
    if not sid or not _SAFE_ID_RE.match(sid):
        return []
    allowed_bases = [get_gemini_dir(), get_claude_dir()] + get_agy_candidate_dirs()
    targets: List[Path] = []
    if session.chat_file_path:
        cfp = Path(session.chat_file_path)
        if cfp.exists() and any(_is_within(cfp, b) for b in allowed_bases):
            targets.append(cfp)
    targets.extend(_gemini_paths_for(sid))
    targets.extend(_claude_paths_for(sid))
    targets.extend(_agy_paths_for(sid))
    unique: List[Path] = []
    seen: Set[str] = set()
    for t in targets:
        key = _norm_path(str(t))
        if key not in seen and any(_is_within(t, b) for b in allowed_bases):
            seen.add(key)
            unique.append(t)
    return unique


def session_disk_usage(session: Session) -> int:
    """Disk space (bytes) used by the session history."""
    total = 0
    for p in collect_session_paths(session):
        try:
            if p.is_dir():
                for sub in p.rglob("*"):
                    if sub.is_file():
                        total += sub.stat().st_size
            elif p.is_file():
                total += p.stat().st_size
        except Exception:
            continue
    return total


def delete_session_from_disk(session: Session, permanent: bool = False) -> Tuple[bool, str]:
    """
    Delete a session's history and remove its saved/hidden entries.

    By default the files go to the trash (~/.aisessiontool/trash, restorable with
    `ast trash restore <id>` for 30 days); `permanent=True` deletes them for good.
    The lookup uses the real files of ALL tools (Gemini, Claude and agy),
    regardless of the saved `tool` field, which the user may have changed.
    """
    sid = (session.session_id or "").strip()
    if not sid or not _SAFE_ID_RE.match(sid):
        return False, _("Invalid session ID for deletion: '{sid}'").format(sid=sid)

    paths = collect_session_paths(session)

    delete_saved_session(sid)
    unhide_session(sid)

    removed: List[str] = []
    errors: List[str] = []
    if paths:
        if permanent:
            for t in paths:
                _remove_path(t, removed, errors)
        else:
            from .features import move_to_trash
            removed, errors = move_to_trash(session, paths)

    _delete_agy_summary_rows(sid)

    if errors:
        return False, "; ".join(errors)
    if not removed:
        return True, _(
            "Session {short_id}: no file found on disk "
            "(removed from favorites/hidden)."
        ).format(short_id=session.short_id)
    if permanent:
        return True, _(
            "Session {short_id} permanently deleted "
            "({count} item(s) removed)."
        ).format(short_id=session.short_id, count=len(removed))
    return True, _(
        "Session {short_id} moved to the trash ({count} item(s)). "
        "To undo: ast trash restore {short_id}"
    ).format(short_id=session.short_id, count=len(removed))


def find_session_by_id_or_alias(query: str) -> Optional[Session]:
    """
    Find a session by exact ID, exact alias or unique ID prefix (min. 4 characters),
    first among the favorites and then on disk (all tools, including hidden ones).
    """
    q = (query or "").strip()
    if not q:
        return None
    ql = q.lower()

    saved = load_saved_sessions()
    if q in saved:
        return saved[q]
    for s in saved.values():
        if s.alias and s.alias.lower() == ql:
            return s

    all_sessions = scan_all_sessions(limit=500, tool_filter="all", include_hidden=True)
    for s in all_sessions:
        if s.session_id.lower() == ql:
            return s
    for s in all_sessions:
        if s.alias and s.alias.lower() == ql:
            return s

    if len(ql) >= 4:
        pool: Dict[str, Session] = {sid: s for sid, s in saved.items()}
        for s in all_sessions:
            pool.setdefault(s.session_id, s)
        matches = [s for sid, s in pool.items() if sid.lower().startswith(ql)]
        if len(matches) == 1:
            # Prefer the disk version (it has chat_file_path) when it exists
            for s in all_sessions:
                if s.session_id == matches[0].session_id:
                    return s
            return matches[0]

    return None
