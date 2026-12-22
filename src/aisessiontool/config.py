"""
Cross-platform configuration and persistence for aisessiontool.
Fully compatible with Linux, macOS and Windows.
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional, Any, List
from .i18n import _
from .models import Session



_settings_cache = None
_settings_cache_key = None

DEFAULT_BOT_KEYWORDS = ["Cron Automated Run"]

def get_config_dir() -> Path:
    base = Path.home() / ".aisessiontool"
    if not base.is_dir():
        base.mkdir(parents=True, exist_ok=True)
    return base



def get_saved_sessions_path() -> Path:
    return get_config_dir() / "sessions.json"


def get_settings_path() -> Path:
    return get_config_dir() / "settings.json"


def load_settings() -> Dict[str, Any]:
    global _settings_cache, _settings_cache_key
    spath = get_settings_path()
    try:
        current_mtime = spath.stat().st_mtime if spath.is_file() else -1.0
    except Exception:
        current_mtime = -1.0

    key = (str(spath), current_mtime)
    if _settings_cache is not None and _settings_cache_key == key:
        return dict(_settings_cache)

    defaults: Dict[str, Any] = {
        "default_tool": "auto",
        "tool_filter": "all",
        "filter_bots": False,
        "auto_import_legacy": True,
        "max_scan_depth": 3,
        "scan_limit": 100,
        "hidden_sessions": [],
        "hidden_workspaces": [],
        "shown_sessions": [],
        "update_channel": "auto",
        # Workspaces/prompts of automated sessions (extend with `ast config --add-bot-workspace`
        # or ship them in a team package's settings-defaults.json).
        "bot_workspaces": [],
        "bot_keywords": list(DEFAULT_BOT_KEYWORDS),
        "auto_update": True,
        "update_timeout_sec": 4.0,
        "last_update_check": 0.0,
    }
    if not spath.exists():
        _settings_cache = dict(defaults)
        _settings_cache_key = key
        return defaults
    try:
        with open(spath, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                defaults.update(data)
            _settings_cache = dict(defaults)
            _settings_cache_key = (str(spath), spath.stat().st_mtime if spath.is_file() else -1.0)
            return defaults
    except Exception:
        _settings_cache = dict(defaults)
        _settings_cache_key = key
        return defaults


def save_settings(settings: Dict[str, Any]) -> None:
    global _settings_cache, _settings_cache_key
    _settings_cache = None
    _settings_cache_key = None
    spath = get_settings_path()
    try:
        current = load_settings()
        current.update(settings)
        with open(spath, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2, ensure_ascii=False)
        _settings_cache = dict(current)
        _settings_cache_key = (str(spath), spath.stat().st_mtime if spath.is_file() else -1.0)
    except Exception:
        _settings_cache = None
        _settings_cache_key = None


def set_preferred_tool(tool: str, filter_only_preferred: bool = True) -> Dict[str, Any]:
    """
    Set the user's preferred tool ('agy', 'gemini', 'claude' or 'auto')
    and persist it in ~/.aisessiontool/settings.json.
    """
    t = (tool or "auto").strip().lower()
    if t in ("antigravity", "agy"):
        norm_tool = "agy"
        tool_filter = "agy" if filter_only_preferred else "all"
    elif t in ("gemini", "gemini-cli"):
        norm_tool = "gemini"
        tool_filter = "gemini" if filter_only_preferred else "all"
    elif t in ("claude", "claude-code"):
        norm_tool = "claude"
        tool_filter = "claude" if filter_only_preferred else "all"
    else:
        norm_tool = "auto"
        tool_filter = "all"

    settings = load_settings()
    settings["default_tool"] = norm_tool
    settings["tool_filter"] = tool_filter
    save_settings(settings)
    return settings


def load_saved_sessions() -> Dict[str, Session]:
    """Load all saved/favorite sessions from sessions.json."""
    fpath = get_saved_sessions_path()
    if not fpath.exists():
        return {}
    try:
        with open(fpath, "r", encoding="utf-8") as f:
            raw = json.load(f)
        sessions: Dict[str, Session] = {}
        for item in raw.get("sessions", []):
            sess = Session.from_dict(item)
            sess.is_saved = True
            sessions[sess.session_id] = sess
        return sessions
    except Exception:
        return {}


def save_saved_sessions(sessions: Dict[str, Session]) -> None:
    fpath = get_saved_sessions_path()
    try:
        data = {
            "version": "1.0",
            "sessions": [s.to_dict() for s in sessions.values()]
        }
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        raise RuntimeError(_("Failed to save sessions to {path}: {error}").format(path=fpath, error=e))


def save_session(session: Session) -> None:
    """Save or update a session in the favorites."""
    sessions = load_saved_sessions()
    session.is_saved = True
    sessions[session.session_id] = session
    save_saved_sessions(sessions)


MIN_PREFIX_LEN = 6


def _unique_prefix_match(candidates: List[str], query: str) -> Optional[str]:
    """Return the only item that starts with `query` (at least MIN_PREFIX_LEN characters)."""
    q = (query or "").strip().lower()
    if len(q) < MIN_PREFIX_LEN:
        return None
    matches = [c for c in candidates if c.lower().startswith(q)]
    return matches[0] if len(matches) == 1 else None


def delete_saved_session(session_id: str) -> bool:
    """Remove a session from the favorites by exact ID, exact alias or unique ID prefix."""
    sessions = load_saved_sessions()
    q = (session_id or "").strip()
    if not q:
        return False
    found_id = None
    if q in sessions:
        found_id = q
    else:
        for sid, s in sessions.items():
            if s.alias and s.alias.lower() == q.lower():
                found_id = sid
                break
    if not found_id:
        found_id = _unique_prefix_match(list(sessions.keys()), q)
    if found_id and found_id in sessions:
        del sessions[found_id]
        save_saved_sessions(sessions)
        return True
    return False


def get_saved_session(query: str) -> Optional[Session]:
    """Find a saved session by exact ID, prefix or alias."""
    sessions = load_saved_sessions()
    q = query.strip()
    if not q:
        return None
    # 1. Exact ID match
    if q in sessions:
        return sessions[q]
    # 2. Alias match
    for s in sessions.values():
        if s.alias.lower() == q.lower():
            return s
    # 3. Unique ID prefix match
    sid = _unique_prefix_match(list(sessions.keys()), q)
    return sessions[sid] if sid else None


def get_hidden_sessions() -> List[str]:
    """Return the list of session IDs hidden by the user."""
    settings = load_settings()
    raw = settings.get("hidden_sessions", [])
    if isinstance(raw, list):
        return [str(item) for item in raw]
    return []


def is_session_hidden(session_id: str) -> bool:
    """Check whether a session is in the hidden list."""
    if not session_id:
        return False
    hidden = get_hidden_sessions()
    sid_lower = session_id.lower().strip()
    return any(h.lower().strip() == sid_lower for h in hidden)


def hide_session(session_id: str) -> bool:
    """Add a session to the hidden list in settings.json."""
    if not session_id:
        return False
    sid = session_id.strip()
    settings = load_settings()
    hidden = list(settings.get("hidden_sessions", []) or [])
    shown = [x for x in (settings.get("shown_sessions", []) or []) if x != sid]
    changed = shown != (settings.get("shown_sessions", []) or [])
    if sid not in hidden:
        hidden.append(sid)
        changed = True
    if changed:
        settings["hidden_sessions"] = hidden
        settings["shown_sessions"] = shown
        save_settings(settings)
    return changed


def unhide_session(session_id: str) -> bool:
    """Remove a session from the hidden list in settings.json."""
    if not session_id:
        return False
    sid = session_id.strip()
    settings = load_settings()
    hidden = settings.get("hidden_sessions", [])
    if not isinstance(hidden, list):
        return False
    hidden = list(hidden)
    if sid in hidden:
        matched = [sid]
    else:
        unique = _unique_prefix_match([str(h) for h in hidden], sid)
        matched = [unique] if unique else []
    if matched:
        for m in matched:
            hidden.remove(m)
        settings["hidden_sessions"] = hidden
        save_settings(settings)
        return True
    return False


def clear_hidden_sessions() -> int:
    """Clear all hidden sessions in settings.json and return how many were removed."""
    settings = load_settings()
    hidden = settings.get("hidden_sessions", [])
    count = len(hidden) if isinstance(hidden, list) else 0
    settings["hidden_sessions"] = []
    settings["shown_sessions"] = []
    save_settings(settings)
    return count


def get_hidden_workspaces() -> List[str]:
    """Return the list of workspace/folder names or paths hidden by the user."""
    settings = load_settings()
    raw = settings.get("hidden_workspaces", [])
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]
    return []


def hide_workspace(workspace_name_or_path: str) -> bool:
    """Add a workspace/folder name or path to the hidden list in settings.json."""
    if not workspace_name_or_path:
        return False
    target = workspace_name_or_path.strip()
    settings = load_settings()
    hw = settings.get("hidden_workspaces", [])
    if not isinstance(hw, list):
        hw = []
    if target not in hw:
        hw.append(target)
        settings["hidden_workspaces"] = hw
        save_settings(settings)
        return True
    return False


def unhide_workspace(workspace_name_or_path: str) -> bool:
    """Remove a workspace/folder from the hidden list (exact, case-insensitive comparison)."""
    if not workspace_name_or_path:
        return False
    target = workspace_name_or_path.strip().rstrip("/\\").lower()
    settings = load_settings()
    hw = settings.get("hidden_workspaces", [])
    if not isinstance(hw, list):
        return False
    remaining = [w for w in hw if str(w).strip().rstrip("/\\").lower() != target]
    if len(remaining) == len(hw):
        return False
    settings["hidden_workspaces"] = remaining
    save_settings(settings)
    return True


def unhide_workspaces_of(project_name: str = "", project_dir: str = "") -> List[str]:
    """Remove every workspace rule that hides this project. Return the removed rules."""
    rules = get_hidden_workspace_matches(project_name, project_dir)
    for rule in rules:
        unhide_workspace(rule)
    return rules


def clear_hidden_workspaces() -> int:
    """Clear all hidden workspaces/folders in settings.json and return how many were removed."""
    settings = load_settings()
    hw = settings.get("hidden_workspaces", [])
    count = len(hw) if isinstance(hw, list) else 0
    settings["hidden_workspaces"] = []
    save_settings(settings)
    return count


def _workspace_rule_matches(rule: str, project_name: str, project_dir: str) -> bool:
    """
    A workspace rule hides the project when:
      - it is a path (contains / or \\): the project is in that folder or below it;
      - it is a name: equal to the project name or to a whole folder of the path
        (e.g. 'gerrit' hides ~/work/components/gerrit/app, but not ~/gerrit-tools).
    """
    r = (rule or "").strip().rstrip("/\\")
    if not r:
        return False
    if "/" in r or "\\" in r:
        if not project_dir:
            return False
        try:
            proj = os.path.normcase(os.path.normpath(str(Path(project_dir).expanduser())))
            base = os.path.normcase(os.path.normpath(str(Path(r).expanduser())))
        except Exception:
            return False
        return proj == base or proj.startswith(base + os.sep)
    rl = r.lower()
    if project_name and project_name.strip().lower() == rl:
        return True
    if project_dir:
        try:
            return rl in [part.lower() for part in Path(project_dir).parts]
        except Exception:
            return False
    return False


def get_hidden_workspace_matches(project_name: str = "", project_dir: str = "") -> List[str]:
    """Hidden-workspace rules that apply to this project."""
    return [w for w in get_hidden_workspaces() if _workspace_rule_matches(w, project_name, project_dir)]


def is_workspace_hidden(project_name: str = "", project_dir: str = "") -> bool:
    """Check whether a project or directory matches the hidden workspaces/folders list."""
    return bool(get_hidden_workspace_matches(project_name, project_dir))


def get_shown_sessions() -> List[str]:
    """Sessions the user chose to show even though they belong to a hidden workspace."""
    raw = load_settings().get("shown_sessions", [])
    return [str(x) for x in raw] if isinstance(raw, list) else []


def show_session_despite_workspace(session_id: str) -> bool:
    """Create an exception: the session returns to the active list even with its workspace hidden."""
    sid = (session_id or "").strip()
    if not sid:
        return False
    settings = load_settings()
    shown = list(settings.get("shown_sessions", []) or [])
    if sid in shown:
        return False
    shown.append(sid)
    settings["shown_sessions"] = shown
    save_settings(settings)
    return True


def compute_is_hidden(
    session_id: str,
    project_name: str,
    project_dir: str,
    hidden_ids: Optional[set] = None,
    shown_ids: Optional[set] = None,
) -> bool:
    """Final hidden state: hidden individually, or by workspace without an exception."""
    hidden_ids = set(get_hidden_sessions()) if hidden_ids is None else hidden_ids
    shown_ids = set(get_shown_sessions()) if shown_ids is None else shown_ids
    if session_id in hidden_ids:
        return True
    if session_id in shown_ids:
        return False
    return is_workspace_hidden(project_name, project_dir)


def unhide_session_fully(session_id: str, project_name: str = "", project_dir: str = "") -> bool:
    """
    Bring the session back to the active list: remove it from the hidden list and, if it
    is still hidden by a workspace, create an exception just for it.
    """
    changed = unhide_session(session_id)
    if is_workspace_hidden(project_name, project_dir):
        changed = show_session_despite_workspace(session_id) or changed
    return changed
