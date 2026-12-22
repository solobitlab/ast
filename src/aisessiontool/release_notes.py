"""
Release notes for aisessiontool, shown by `ast release-notes` and in the TUI (F2 or n).

When releasing a version: add an entry AT THE TOP of RELEASES (same number as
src/aisessiontool/__init__.py) with the sections that have items. Write for the end
user: what they gain and how to use it, not what changed in the code.

Texts are written in English and translated at render time with `_()`; add the
translation of every new text to aisessiontool/locales/pt_BR/docs.py.
"""

from typing import Dict, List, Optional

from .i18n import _

# (entry key, English section title); titles are translated when rendering.
SECTIONS = [
    ("new", "✨ New"),
    ("improvements", "🔧 Improvements"),
    ("fixes", "🐛 Fixes"),
]

RELEASES: List[Dict] = [
    {
        "version": "1.4.2",
        "date": "2026-12-22",
        "summary": "Installation package improvements.",
        "improvements": [
            "Installation package improvements.",
        ],
    },
    {
        "version": "1.4.1",
        "date": "2026-12-22",
        "summary": "Installation and update improvements.",
        "improvements": [
            "Installation and update improvements.",
        ],
    },
    {
        "version": "1.4.0",
        "date": "2026-12-22",
        "summary": "Language support, improvements and bug fixes.",
        "new": [
            "Language support: the interface can be in English or Portuguese (`ast config --language`).",
        ],
        "improvements": [
            "General improvements.",
        ],
        "fixes": [
            "Bug fixes.",
        ],
    },
    {
        "version": "1.3.2",
        "date": "2026-12-21",
        "summary": "Upgrading old installs with the team package is now safe.",
        "fixes": [
            "Installing the package over an old version sets the update channel back to automatic "
            "(Gerrit), even if the old version had saved another channel.",
            "Automatic update never switches ast to a branch that does not contain it; it warns and "
            "keeps the current version.",
        ],
    },
    {
        "version": "1.3.1",
        "date": "2026-12-21",
        "summary": "All commands in English.",
        "improvements": [
            "Commands standardized in English: `ast guide` (was `ast guia`) and `ast release-notes` "
            "(was `ast novidades`), with `--all` and `--version`. The old names still work.",
        ],
    },
    {
        "version": "1.3.0",
        "date": "2026-12-21",
        "summary": "Release notes inside ast itself.",
        "new": [
            "Release notes: `ast release-notes` in the terminal or F2 in the panel (at any time) "
            "shows what changed; `ast release-notes --all` shows the full history.",
            "After an automatic update, the panel shows the release notes once, on its own.",
        ],
        "improvements": [
            "In the terminal, a discreet line tells you when ast was updated to a new version.",
        ],
    },
    {
        "version": "1.2.1",
        "date": "2026-12-21",
        "summary": "Installation package for the team and reliable updates on slow networks.",
        "new": [
            "Installation package for the team (ast-instalador): unzip it, run the installer "
            "and you are done — from then on every `ast` updates itself from Gerrit.",
        ],
        "improvements": [
            "On slow networks, the check for a new version continues in the background without delaying ast; "
            "the new version takes effect on the next run.",
        ],
        "fixes": [
            "Immediate network or access failures no longer trigger background checks.",
            "The installer handles folders left by interrupted installs.",
        ],
    },
    {
        "version": "1.2.0",
        "date": "2026-12-18",
        "summary": "Claude Code, usage and cost per session, content search, trash and automatic update.",
        "new": [
            "Support for Claude Code, in addition to Gemini CLI and Antigravity (agy).",
            "Model, tokens and estimated cost per session (`ast list`, `ast info`, panel); "
            "`--model` and `--sort cost|tokens`.",
            "`ast stats`: usage by tool, model, project and day (S key).",
            "`ast grep`: searches the content of all conversations (Ctrl+F).",
            "`ast export`: exports the conversation to Markdown (e key).",
            "`ast handoff --to <tool>`: continues the session in another AI with a context summary (o key).",
            "Session git branch vs. current branch (warning when resuming), changed files and lines.",
            "Trash: deletions are kept for 30 days and can be undone (`ast trash restore`); "
            "`ast prune` cleans up in bulk with a preview.",
            "Automatic update on every run (GitHub or Gerrit).",
            "`ast guide`: quick guide; shortcuts screen in the panel (F1).",
        ],
        "improvements": [
            "Help with examples for every command (`ast <command> -h`).",
            "Panel with details organized into Usage, Code, Conversation and What to do; leaner footer.",
            "List numbers (#) work in every command.",
        ],
        "fixes": [
            "Enter on the deletion prompt resumed the session instead of deleting it.",
            "Some sessions could not be deleted.",
            "Bookmarks hidden by a workspace rule did not come back with h.",
        ],
    },
    {
        "version": "1.1.0",
        "date": "2026-11-10",
        "summary": "Hide sessions and workspaces, bot filter and update.",
        "new": [
            "Hide/show sessions (h, H) and whole workspaces (w).",
            "Filter for sessions from bots and automations (b).",
            "Delete from disk with confirmation (x) and `ast update`.",
        ],
        "improvements": [
            "Faster startup with a session cache and faster installation on shared build servers.",
        ],
    },
]


def get_release(version: str) -> Optional[Dict]:
    return next((r for r in RELEASES if r["version"] == version), None)


def releases_between(old: Optional[str], new: str) -> List[Dict]:
    """Versions newer than `old` up to `new` (inclusive), newest first."""
    def key(v: str):
        return tuple(int(x) if x.isdigit() else 0 for x in v.split("."))
    out = [r for r in RELEASES if key(r["version"]) <= key(new)]
    if old:
        out = [r for r in out if key(r["version"]) > key(old)]
    return out


def _plain(text: str) -> str:
    return text.replace("`", "")


def render_text(releases: List[Dict], markup: bool = False) -> str:
    """Release notes text. `markup=True` uses Rich markup (TUI); otherwise plain text (terminal)."""
    lines: List[str] = []
    for i, rel in enumerate(releases):
        if i:
            lines.append("")
        title = _("v{version}  ·  {date}").format(version=rel["version"], date=rel.get("date", ""))
        summary = _(rel["summary"]) if rel.get("summary") else ""
        if markup:
            lines.append(f"[b #60a5fa]{title}[/b #60a5fa]")
            if summary:
                lines.append(f"[dim]{summary}[/dim]")
        else:
            lines.append(title)
            lines.append("=" * len(title))
            if summary:
                lines.append(summary)
        for key, label in SECTIONS:
            items = rel.get(key) or []
            if not items:
                continue
            label = _(label)
            lines.append("")
            lines.append(f"[b]{label}[/b]" if markup else label)
            for item in items:
                text = _plain(_(item))
                if markup:
                    text = text.replace("[", "\\[")
                lines.append(f"  • {text}")
    return "\n".join(lines)
