"""
Data models for aisessiontool.
Built with standard Python classes for maximum portability.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime


class ToolType(str, Enum):
    GEMINI = "gemini"
    AGY = "agy"
    CLAUDE = "claude"
    AUTO = "auto"

    @classmethod
    def from_str(cls, val: Optional[str]) -> "ToolType":
        if not val:
            return cls.AUTO
        val_lower = val.lower().strip()
        if val_lower in ("agy", "antigravity"):
            return cls.AGY
        if val_lower in ("gemini", "gemini-cli"):
            return cls.GEMINI
        if val_lower in ("claude", "claude-code", "claude-cli"):
            return cls.CLAUDE
        return cls.AUTO


SUPPORTED_TOOLS = ("gemini", "agy", "claude")

TOOL_LABELS = {"gemini": "GEMINI", "agy": "AGY", "claude": "CLAUDE"}
TOOL_COLORS = {"gemini": "#38bdf8", "agy": "#a855f7", "claude": "#f97316"}


def normalize_tool(val: Optional[str], default: str = "gemini") -> str:
    """Normalize a tool name to 'gemini', 'agy' or 'claude'."""
    t = ToolType.from_str(val)
    return t.value if t != ToolType.AUTO else default


@dataclass
class Session:
    session_id: str
    tool: str = "gemini"
    alias: str = ""
    description: str = ""
    project_dir: str = ""
    project_name: str = ""
    tags: List[str] = field(default_factory=list)
    created_at: str = ""
    updated_at: str = ""
    is_saved: bool = False
    is_hidden: bool = False
    message_count: int = 0
    first_message: str = ""
    last_message: str = ""
    chat_file_path: str = ""
    # --- Insights (extracted from the history; see transcript.py) ---
    model: str = ""                      # most used model in the session
    usage_by_model: Dict[str, Dict[str, int]] = field(default_factory=dict)
    git_branch: str = ""                 # git branch the session ran on (when recorded)
    files_touched: List[str] = field(default_factory=list)
    lines_added: int = 0
    lines_removed: int = 0
    # Filled at runtime by content searches (not persisted)
    search_snippet: str = ""

    @property
    def tokens(self) -> Dict[str, int]:
        """Sum of tokens across all models: input, output, cache_read, cache_write, reasoning."""
        total: Dict[str, int] = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "reasoning": 0}
        for usage in (self.usage_by_model or {}).values():
            for k in total:
                total[k] += int(usage.get(k, 0) or 0)
        return total

    @property
    def total_tokens(self) -> int:
        return sum(self.tokens.values())

    @property
    def short_id(self) -> str:
        return self.session_id[:8] if len(self.session_id) >= 8 else self.session_id

    @property
    def display_name(self) -> str:
        if self.alias:
            return self.alias
        return self.short_id

    @property
    def tool_label(self) -> str:
        return TOOL_LABELS.get((self.tool or "").lower(), "GEMINI")

    @property
    def tool_color(self) -> str:
        return TOOL_COLORS.get((self.tool or "").lower(), TOOL_COLORS["gemini"])

    def matches_query(self, query: str) -> bool:
        if not query:
            return True
        q = query.lower().strip()
        if q in self.session_id.lower():
            return True
        if q in self.alias.lower():
            return True
        if q in self.description.lower():
            return True
        if q in self.project_dir.lower():
            return True
        if q in self.project_name.lower():
            return True
        if q in self.tool.lower():
            return True
        if any(q in t.lower() for t in self.tags):
            return True
        if q in self.first_message.lower():
            return True
        if q in (self.last_message or "").lower():
            return True
        if q in (self.model or "").lower() or q in (self.git_branch or "").lower():
            return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "tool": self.tool,
            "alias": self.alias,
            "description": self.description,
            "project_dir": self.project_dir,
            "project_name": self.project_name,
            "tags": self.tags,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "is_saved": self.is_saved,
            "is_hidden": self.is_hidden,
            "message_count": self.message_count,
            "first_message": self.first_message,
            "last_message": self.last_message,
            "chat_file_path": self.chat_file_path,
            "model": self.model,
            "usage_by_model": self.usage_by_model,
            "git_branch": self.git_branch,
            "files_touched": self.files_touched,
            "lines_added": self.lines_added,
            "lines_removed": self.lines_removed,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Session":
        return cls(
            session_id=data.get("session_id", ""),
            tool=data.get("tool", "gemini"),
            alias=data.get("alias", ""),
            description=data.get("description", ""),
            project_dir=data.get("project_dir", ""),
            project_name=data.get("project_name", ""),
            tags=data.get("tags", []) or [],
            created_at=data.get("created_at", ""),
            updated_at=data.get("updated_at", ""),
            is_saved=data.get("is_saved", False),
            is_hidden=data.get("is_hidden", False),
            message_count=data.get("message_count", 0),
            first_message=data.get("first_message", ""),
            last_message=data.get("last_message", ""),
            chat_file_path=data.get("chat_file_path", ""),
            model=data.get("model", "") or "",
            usage_by_model=data.get("usage_by_model") or {},
            git_branch=data.get("git_branch", "") or "",
            files_touched=data.get("files_touched") or [],
            lines_added=int(data.get("lines_added", 0) or 0),
            lines_removed=int(data.get("lines_removed", 0) or 0),
        )
