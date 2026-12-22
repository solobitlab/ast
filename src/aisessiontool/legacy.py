"""
Compatibility importer for the legacy ~/.gemini-sessions file.
Allows an instant transition without losing any history already recorded.
"""

from pathlib import Path
from typing import List, Tuple
from .config import load_saved_sessions, save_session
from .i18n import _
from .models import Session
from .scanner import get_projects_map, get_gemini_dir, extract_workspace_from_text


def get_legacy_file_path() -> Path:
    return Path.home() / ".gemini-sessions"


def resolve_legacy_project_dir(session_id: str, slug_to_path: dict) -> str:
    """Try to find on disk the folder of a legacy session that had no explicit directory."""
    short_id = session_id[:8]
    tmp_dir = get_gemini_dir() / "tmp"
    if not tmp_dir.is_dir():
        return str(Path.home())

    candidates = list(tmp_dir.glob(f"*/chats/*{short_id}*.jsonl"))
    if candidates:
        fpath = candidates[0]
        slug = fpath.parent.parent.name
        if slug in slug_to_path:
            return slug_to_path[slug]

        # Inspect the file's session_context
        try:
            with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                f.readline()
                l2 = f.readline()
                ws = extract_workspace_from_text(l2)
                if ws:
                    return ws
        except Exception:
            pass

    return str(Path.home())


def import_legacy_sessions() -> Tuple[int, int]:
    """
    Import sessions from ~/.gemini-sessions into ~/.aisessiontool/sessions.json.
    Returns (total_imported, total_skipped_duplicates).
    """
    lfile = get_legacy_file_path()
    if not lfile.is_file():
        return 0, 0

    _unused, slug_to_path = get_projects_map()
    existing_saved = load_saved_sessions()
    imported_count = 0
    skipped_count = 0

    try:
        with open(lfile, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        for line in lines:
            line_str = line.strip()
            if not line_str or line_str.startswith("#"):
                continue

            parts = [p.strip() for p in line_str.split("|")]
            if len(parts) < 2:
                continue

            created_at = parts[0]
            session_id = parts[1]
            project_dir = ""
            desc = ""

            if len(parts) == 3:
                desc = parts[2]
            elif len(parts) >= 4:
                project_dir = parts[2]
                desc = parts[3]

            if not project_dir or not Path(project_dir).is_dir():
                project_dir = resolve_legacy_project_dir(session_id, slug_to_path)

            proj_name = Path(project_dir).name if project_dir else ""

            # If it already exists among the saved ones, fill in the missing fields
            if session_id in existing_saved:
                curr = existing_saved[session_id]
                changed = False
                if not curr.alias and desc:
                    curr.alias = desc
                    changed = True
                if not curr.project_dir and project_dir:
                    curr.project_dir = project_dir
                    changed = True
                if changed:
                    save_session(curr)
                skipped_count += 1
                continue

            sess = Session(
                session_id=session_id,
                tool="gemini",
                alias=desc,
                description=desc,
                project_dir=project_dir,
                project_name=proj_name,
                tags=["#legacy"],
                created_at=created_at,
                updated_at=created_at,
                is_saved=True,
            )
            save_session(sess)
            existing_saved[session_id] = sess
            imported_count += 1

        return imported_count, skipped_count
    except Exception as e:
        print(_("Error importing legacy sessions: {error}").format(error=e))
        return imported_count, skipped_count
