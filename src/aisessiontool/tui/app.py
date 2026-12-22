"""
Main aisessiontool TUI application, built with Textual.
Provides keyboard navigation, live search, a split pane with preview
and session launching (Gemini CLI, Claude Code and Antigravity).
"""

from functools import lru_cache

import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.widgets import Footer, Header, Input, Label, OptionList, Static
from textual.widgets.option_list import Option

from .. import __version__
from ..config import (
    delete_saved_session,
    get_hidden_sessions,
    get_hidden_workspace_matches,
    get_hidden_workspaces,
    hide_session,
    hide_workspace,
    is_session_hidden,
    is_workspace_hidden,
    load_saved_sessions,
    load_settings,
    save_session,
    save_settings,
    set_preferred_tool,
    unhide_session,
    unhide_session_fully,
    unhide_workspace,
    unhide_workspaces_of,
)
from ..features import compute_stats, default_export_path, export_markdown, grep_sessions, render_stats
from ..guide import tui_help_text
from ..i18n import _
from ..release_notes import get_release, releases_between, render_text
from ..launcher import find_executable, read_git_branch, resume_command_preview
from ..models import SUPPORTED_TOOLS, TOOL_COLORS, TOOL_LABELS, Session
from ..pricing import fmt_cost, fmt_tokens, session_cost
from ..scanner import delete_session_from_disk, scan_all_sessions
from .widgets import (
    ConfirmDeleteModal,
    ConfirmHideWorkspaceModal,
    ContentSearchModal,
    HandoffModal,
    SaveSessionModal,
    TextScreen,
)


def format_relative_time(iso_str: str) -> str:
    """Turn an ISO timestamp into a friendly relative time in the interface language."""
    if not iso_str:
        return ""
    try:
        clean_str = iso_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(clean_str)
        # Naive or aware: compare against the matching local now
        now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()
        diff = now - dt

        seconds = int(diff.total_seconds())
        if seconds < 0:
            return _("now")
        if seconds < 60:
            return _("{n}s ago").format(n=seconds)
        minutes = seconds // 60
        if minutes < 60:
            return _("{n}m ago").format(n=minutes)
        hours = minutes // 60
        if hours < 24:
            return _("{n}h ago").format(n=hours)
        days = hours // 24
        if days == 1:
            return _("yesterday")
        if days < 7:
            return _("{n}d ago").format(n=days)
        return dt.strftime(_("%Y-%m-%d"))
    except Exception:
        # Try the YYYY-MM-DD HH:MM:SS format
        try:
            dt = datetime.strptime(iso_str[:19], "%Y-%m-%d %H:%M:%S")
            diff = datetime.now() - dt
            days = diff.days
            if days == 0:
                hours = diff.seconds // 3600
                return _("{n}h ago").format(n=hours) if hours > 0 else _("today")
            if days == 1:
                return _("yesterday")
            if days < 7:
                return _("{n}d ago").format(n=days)
            return dt.strftime(_("%Y-%m-%d"))
        except Exception:
            return iso_str[:10]


@lru_cache(maxsize=256)
def get_git_branch(project_dir: str) -> str:
    """Find the current git branch of the project folder (lightweight, without running git)."""
    return read_git_branch(project_dir) if project_dir else ""


def _markup_escape(text: str) -> str:
    return (text or "").replace("[", "\\[")


class AISessionApp(App[Optional[Dict[str, Any]]]):
    """Textual app to browse and manage Gemini / Claude / Antigravity sessions."""

    TITLE = f"AST - AI Session Tool - v{__version__}"
    SUB_TITLE = ""

    # The footer shows only the essentials; the full list is in the help (? or F1).
    BINDINGS = [
        Binding("enter", "resume_session", _("Resume"), priority=True),
        Binding("s", "save_session_modal", _("Favorite"), priority=True),
        Binding("o", "handoff_modal", _("Other AI"), priority=True),
        Binding("ctrl+f", "content_search", _("Search content"), priority=True),
        Binding("S", "show_stats", _("Stats"), priority=True),
        Binding("x", "confirm_delete_disk", _("Delete"), priority=True),
        Binding("f1", "show_help", _("Help"), priority=True),
        Binding("f2", "show_release_notes", _("What's new"), priority=True),
        Binding("question_mark", "show_help", _("Help"), priority=True, show=False),
        Binding("n", "show_release_notes", _("What's new"), priority=True, show=False),
        Binding("e", "export_session", _("Export"), priority=True, show=False),
        Binding("h", "toggle_hide_session", _("Hide"), priority=True, show=False),
        Binding("w", "hide_workspace_modal", _("Hide WS"), priority=True, show=False),
        Binding("H", "toggle_show_hidden", _("Show Hidden"), priority=True, show=False),
        Binding("d", "delete_favorite", _("Unfavorite"), priority=True, show=False),
        Binding("t", "toggle_tool", _("Tool"), priority=True, show=False),
        Binding("f", "cycle_tool_filter", _("Tool Filter"), priority=True, show=False),
        Binding("b", "toggle_bots", _("Bots"), priority=True, show=False),
        Binding("a", "toggle_bots", _("Bots"), priority=True, show=False),
        Binding("c", "copy_id", _("Copy ID"), priority=True, show=False),
        Binding("r", "reload_sessions", _("Reload"), priority=True, show=False),
        Binding("tab", "switch_focus", _("Focus"), priority=True, show=False),
        Binding("q", "quit_app", _("Quit"), priority=True),
        Binding("escape", "escape_pressed", _("Quit"), show=False),
    ]

    # Main screen actions: disabled while a modal is open, so that
    # Enter/Tab/letters reach the modal's buttons and fields.
    MAIN_SCREEN_ACTIONS = {b.action for b in BINDINGS}

    CSS = """
    Screen {
        background: #111418;
        color: #e0e0e0;
    }

    #top-bar {
        height: 3;
        margin: 1 2 0 2;
        layout: horizontal;
    }

    #search-input {
        width: 1fr;
        border: round #3b82f6;
        background: #1e2229;
        color: #ffffff;
    }

    #search-input:focus {
        border: round #60a5fa;
    }

    #status-badge {
        width: auto;
        height: 3;
        padding: 0 1;
        content-align: center middle;
        background: #161a22;
        border: round #2d3748;
        margin-left: 1;
    }

    #main-split {
        height: 1fr;
        margin: 0 2 1 2;
        layout: horizontal;
    }

    #left-pane {
        width: 52%;
        height: 100%;
        border: round #2d3748;
        background: #161a22;
        padding: 0;
    }

    #session-list {
        height: 100%;
        background: transparent;
        border: none;
    }

    #session-list > .option-list--option-highlighted {
        background: #2563eb;
        color: #ffffff;
        text-style: bold;
    }

    #right-pane {
        width: 48%;
        height: 100%;
        border: round #2d3748;
        background: #161a22;
        padding: 1 2;
    }

    #session-card {
        height: auto;
    }

    .badge-gemini {
        color: #38bdf8;
        text-style: bold;
    }

    .badge-agy {
        color: #a855f7;
        text-style: bold;
    }

    .badge-star {
        color: #fbbf24;
        text-style: bold;
    }

    .info-header {
        text-style: bold;
        color: #60a5fa;
        margin-top: 1;
        margin-bottom: 0;
    }

    .info-value {
        color: #d1d5db;
        margin-left: 1;
    }

    .quote-box {
        background: #0f172a;
        border-left: thick #3b82f6;
        padding: 1;
        margin-top: 1;
        color: #cbd5e1;
    }
    """

    def __init__(self, initial_query: str = ""):
        super().__init__()
        self.initial_query = initial_query
        self.all_sessions: List[Session] = []
        self.filtered_sessions: List[Session] = []
        self.show_hidden: bool = False
        settings = load_settings()
        self.filter_bots: bool = bool(settings.get("filter_bots", False))
        self.tool_filter: str = str(settings.get("tool_filter", "all")).lower()
        self.first_run: bool = not settings.get("seen_tui_help", False)
        self.last_version_seen: Optional[str] = settings.get("last_version_seen")
        # Content filter (Ctrl+F): None = off; set = IDs that matched.
        self.content_query: str = ""
        self.content_ids: Optional[set] = None

    def check_action(self, action: str, parameters: tuple) -> Optional[bool]:
        if action in self.MAIN_SCREEN_ACTIONS and isinstance(self.screen, ModalScreen):
            return False
        return True

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="top-bar"):
            yield Input(
                value=self.initial_query,
                placeholder=_("🔍 Filter by name, project, tag, model or ID   •   ↓ goes to the list   •   Ctrl+F content   •   F1 help"),
                id="search-input"
            )
            yield Static(id="status-badge")
        with Horizontal(id="main-split"):
            with Vertical(id="left-pane"):
                yield OptionList(id="session-list")
            with VerticalScroll(id="right-pane"):
                yield Static(id="session-card")
        yield Footer()

    def on_mount(self) -> None:
        self._update_subtitle()
        self.load_data()
        self.query_one("#search-input", Input).focus()
        if self.first_run:
            save_settings({"seen_tui_help": True, "last_version_seen": __version__})
            self.call_after_refresh(self.action_show_help, True)
        elif self.last_version_seen != __version__:
            # First launch after an upgrade: show the release notes once.
            save_settings({"last_version_seen": __version__})
            self.call_after_refresh(self.action_show_release_notes, self.last_version_seen or "updated")

    def _update_subtitle(self) -> None:
        self.sub_title = ""
        try:
            badge = self.query_one("#status-badge", Static)
            if self.tool_filter in TOOL_LABELS:
                color = TOOL_COLORS[self.tool_filter]
                tool_lbl = f"[{color}]{TOOL_LABELS[self.tool_filter]}[/{color}]"
            else:
                tool_lbl = _("[#60a5fa]All[/#60a5fa]")
            bot_lbl = _("[#22c55e]Bots: Hidden[/#22c55e]") if self.filter_bots else _("[#94a3b8]Bots: Visible[/#94a3b8]")
            hidden_lbl = _(" • [#ef4444]Hidden[/#ef4444]") if self.show_hidden else ""
            content_lbl = ""
            if self.content_ids is not None:
                content_lbl = _(' • [#fbbf24]Content: "{query}"[/#fbbf24]').format(
                    query=_markup_escape(self.content_query[:20]))
            badge.update(f" {tool_lbl} • {bot_lbl}{hidden_lbl}{content_lbl} ")
        except Exception:
            pass

    def load_data(self) -> None:
        """Load and index every session from disk and favorites."""
        self.all_sessions = scan_all_sessions(
            filter_bots=self.filter_bots,
            include_hidden=self.show_hidden,
            hidden_only=self.show_hidden,
            limit=200,
            tool_filter=self.tool_filter,
        )
        self.apply_filter()

    def apply_filter(self) -> None:
        search_input = self.query_one("#search-input", Input)
        query = search_input.value.strip()

        sessions = self.all_sessions
        if self.content_ids is not None:
            sessions = [s for s in sessions if s.session_id in self.content_ids]
        if query:
            self.filtered_sessions = [s for s in sessions if s.matches_query(query)]
        else:
            self.filtered_sessions = list(sessions)

        opt_list = self.query_one("#session-list", OptionList)
        opt_list.clear_options()

        if not self.filtered_sessions:
            if self.show_hidden:
                msg = _("[dim italic]No hidden sessions. Press H to go back to the normal list.[/dim italic]")
            elif self.content_ids is not None:
                msg = _('[dim italic]Nothing found in the content for "{query}". Ctrl+F to search again; empty Ctrl+F clears.[/dim italic]').format(
                    query=_markup_escape(self.content_query))
            elif query:
                msg = _("[dim italic]No session matches the filter. Clear the text or try Ctrl+F (content search).[/dim italic]")
            elif self.tool_filter in TOOL_LABELS:
                msg = _("[dim italic]No {tool} sessions. Press f to change the tool filter.[/dim italic]").format(
                    tool=TOOL_LABELS[self.tool_filter])
            else:
                msg = _("[dim italic]No sessions found. Use Gemini CLI, Claude Code or agy in some project and come back here.[/dim italic]")
            opt_list.add_option(Option(msg))
            self.update_details(None)
            return

        for sess in self.filtered_sessions:
            # Badges
            star = "[bold #fbbf24]★[/bold #fbbf24]" if sess.is_saved else " "
            tool_color = sess.tool_color
            tool_badge = f"[bold {tool_color}]\\[{sess.tool_label}][/bold {tool_color}]"
            hidden_badge = _(" [bold red][HIDDEN][/bold red]") if sess.is_hidden else ""

            # Name
            name = sess.alias or sess.short_id
            if len(name) > 28:
                name = name[:25] + "..."

            # Relative time
            rel_time = format_relative_time(sess.updated_at or sess.created_at)

            # Project
            proj = f"[dim]({sess.project_name})[/dim]" if sess.project_name else ""

            cost, complete = session_cost(sess)
            cost_str = f" [#a3e635]{fmt_cost(cost, complete)}[/#a3e635]" if cost else ""
            text = f"{star} {tool_badge}{hidden_badge} [white]{_markup_escape(name)}[/white] {proj} [dim]{rel_time}[/dim]{cost_str}"
            opt_list.add_option(Option(text, id=sess.session_id))

        opt_list.highlighted = 0
        self.update_details(self.filtered_sessions[0] if self.filtered_sessions else None)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "search-input":
            self.apply_filter()

    def on_key(self, event) -> None:
        """↓ in the search box moves focus to the list (where the letter shortcuts work)."""
        if event.key == "down" and not isinstance(self.screen, ModalScreen):
            search_input = self.query_one("#search-input", Input)
            if search_input.has_focus:
                self.query_one("#session-list", OptionList).focus()
                event.stop()

    def on_option_list_option_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        if event.option_index is not None and event.option_index < len(self.filtered_sessions):
            sess = self.filtered_sessions[event.option_index]
            self.update_details(sess)

    def get_selected_session(self) -> Optional[Session]:
        opt_list = self.query_one("#session-list", OptionList)
        idx = opt_list.highlighted
        if idx is not None and 0 <= idx < len(self.filtered_sessions):
            return self.filtered_sessions[idx]
        return None

    def update_details(self, session: Optional[Session]) -> None:
        card = self.query_one("#session-card", Static)
        if not session:
            card.update(
                _("[dim italic]Select a session to see its details.[/dim italic]\n\n"
                  "[dim]Press [b]?[/b] to see all shortcuts.[/dim]")
            )
            return

        esc = _markup_escape
        tool_color = session.tool_color
        star = _("★ Favorite") if session.is_saved else _("⚡ Recent")
        if session.is_hidden:
            star += _(" [bold red](HIDDEN)[/bold red]")
        rel_time = format_relative_time(session.updated_at or session.created_at)
        tags_str = " ".join(f"[bold blue]{esc(t)}[/bold blue]" for t in session.tags) if session.tags else _("[dim]no tags[/dim]")
        tool_cmd = resume_command_preview(session.tool, session.session_id)

        lines = [
            f"[b white]{esc(session.alias or session.short_id)}[/b white]",
            f"[bold {tool_color}]\\[{session.tool_label}][/bold {tool_color}]  [yellow]{star}[/yellow]  "
            + _("[dim]• updated {when}[/dim]").format(when=rel_time),
        ]
        if session.is_hidden:
            lines.append(_("[bold red]⚠ Hidden from the active list — press h to show it again.[/bold red]"))

        # --- Usage (model, tokens, cost) ---
        lines.append("")
        lines.append(_("[b #60a5fa]Usage[/b #60a5fa]"))
        if session.model or session.total_tokens:
            tk = session.tokens
            cost, complete = session_cost(session)
            lines.append(_("  Model:  [white]{model}[/white]").format(model=esc(session.model or '?')))
            lines.append(
                _("  Tokens:  [white]{total}[/white] "
                  "[dim](input {input} · output {output} · cache {cache})[/dim]").format(
                    total=fmt_tokens(session.total_tokens),
                    input=fmt_tokens(tk.get('input', 0)),
                    output=fmt_tokens(tk.get('output', 0)),
                    cache=fmt_tokens(tk.get('cache_read', 0) + tk.get('cache_write', 0)),
                )
            )
            lines.append(_("  Cost*:  [#a3e635]{cost}[/#a3e635] [dim](estimate from API pricing)[/dim]").format(
                cost=fmt_cost(cost, complete)))
        else:
            lines.append(_("  [dim]No model/token data for this session (agy does not record tokens).[/dim]"))

        # --- Code (folder, branch, files) ---
        lines.append("")
        lines.append(_("[b #60a5fa]Code[/b #60a5fa]"))
        lines.append(_("  Folder:   [cyan]{path}[/cyan]").format(path=esc(session.project_dir or '?')))
        current = get_git_branch(session.project_dir)
        if session.git_branch or current:
            branch_line = _("  Branch:  session [white]{branch}[/white]").format(branch=esc(session.git_branch or '?'))
            if current:
                branch_line += _(" · current [white]{branch}[/white]").format(branch=esc(current))
            if session.git_branch and current and session.git_branch != current:
                branch_line += _("  [bold yellow]⚠ different[/bold yellow]")
            lines.append(branch_line)
        if session.files_touched:
            lines.append(
                _("  Files: [white]{count}[/white] changed, "
                  "[green]+{added}[/green] / [red]-{removed}[/red] lines").format(
                    count=len(session.files_touched), added=session.lines_added, removed=session.lines_removed)
            )
            for f in session.files_touched[:5]:
                lines.append(f"    [dim]• {esc(f)}[/dim]")
            if len(session.files_touched) > 5:
                lines.append(_("    [dim]… and {count} more (see with: ast info {short_id})[/dim]").format(
                    count=len(session.files_touched) - 5, short_id=session.short_id))

        # --- Conversation ---
        lines.append("")
        lines.append(_("[b #60a5fa]Conversation[/b #60a5fa]"))
        lines.append(_("  Your messages: {count}   Tags: {tags}").format(count=session.message_count, tags=tags_str))
        if session.search_snippet and self.content_ids is not None:
            lines.append(f"  [#fbbf24]🔎 {esc(session.search_snippet)}[/#fbbf24]")
        first = session.first_message or _("(no message recorded)")
        lines.append(_("  [dim]First:[/dim] {text}").format(text=esc(first)))
        if session.last_message and session.last_message != session.first_message:
            lines.append(_("  [dim]Last:[/dim]   {text}").format(text=esc(session.last_message)))
        if session.description and session.description != session.alias:
            lines.append(_("  [dim]Notes:[/dim] {text}").format(text=esc(session.description)))

        # --- Next steps ---
        lines.append("")
        lines.append(_("[b #60a5fa]What to do[/b #60a5fa]"))
        lines.append(_("  [b]Enter[/b] resume  [dim]({command})[/dim]").format(command=esc(tool_cmd)))
        lines.append(_("  [b]o[/b] continue in another AI · [b]e[/b] export .md · [b]s[/b] favorite · [b]x[/b] delete"))
        lines.append(f"  [dim]ID: {session.session_id}[/dim]")
        card.update("\n".join(lines))

    def action_switch_focus(self) -> None:
        search_input = self.query_one("#search-input", Input)
        opt_list = self.query_one("#session-list", OptionList)
        if search_input.has_focus:
            opt_list.focus()
        else:
            search_input.focus()

    def action_resume_session(self) -> None:
        sess = self.get_selected_session()
        if sess:
            self.exit({"action": "resume", "session": sess, "tool": sess.tool})

    def action_save_session_modal(self) -> None:
        sess = self.get_selected_session()
        if not sess:
            return

        def handle_modal_result(result: Optional[dict]) -> None:
            if result:
                sess.alias = result.get("alias", "")
                sess.tags = result.get("tags", [])
                sess.tool = result.get("tool", "gemini")
                sess.description = result.get("description", "")
                sess.is_saved = True
                save_session(sess)
                self.notify(_("Session '{name}' saved to favorites successfully!").format(name=sess.display_name), title=_("Saved"))
                self.load_data()

        self.push_screen(SaveSessionModal(sess), handle_modal_result)

    def action_toggle_tool(self) -> None:
        sess = self.get_selected_session()
        if not sess:
            return
        tools = list(SUPPORTED_TOOLS)
        cur = sess.tool if sess.tool in tools else tools[0]
        sess.tool = tools[(tools.index(cur) + 1) % len(tools)]
        if sess.is_saved:
            save_session(sess)
        self.notify(_("Session tool changed to {tool}").format(tool=sess.tool.upper()), title=_("Tool"))
        self.apply_filter()

    def action_cycle_tool_filter(self) -> None:
        """Cycle the global tool filter (All -> CLAUDE -> GEMINI -> AGY) and save it to settings.json."""
        cycle = {"all": "claude", "auto": "claude", "claude": "gemini", "gemini": "agy", "agy": "all"}
        self.tool_filter = cycle.get(self.tool_filter, "all")
        pref = "auto" if self.tool_filter == "all" else self.tool_filter
        set_preferred_tool(pref, filter_only_preferred=(self.tool_filter != "all"))
        self._update_subtitle()
        names = {"agy": _("Antigravity (AGY) only"), "gemini": _("Gemini CLI only"), "claude": _("Claude Code only")}
        label = names.get(self.tool_filter, _("All (Gemini + Claude + AGY)"))
        self.notify(_("Showing: {label}").format(label=label), title=_("Tool filter"))
        self.load_data()

    def action_copy_id(self) -> None:
        sess = self.get_selected_session()
        if not sess:
            return
        copied = False
        sys_name = platform.system().lower()
        try:
            if sys_name == "windows":
                p = subprocess.Popen(["clip"], stdin=subprocess.PIPE, shell=True)
                p.communicate(sess.session_id.encode("utf-8"))
                copied = p.returncode == 0
            elif sys_name == "darwin":
                p = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
                p.communicate(sess.session_id.encode("utf-8"))
                copied = p.returncode == 0
            else:
                p = subprocess.Popen(["xclip", "-selection", "clipboard"], stdin=subprocess.PIPE)
                p.communicate(sess.session_id.encode("utf-8"))
                copied = p.returncode == 0
        except Exception:
            pass

        msg = _("ID {short_id} copied!").format(short_id=sess.short_id) if copied else f"ID: {sess.session_id}"
        self.notify(msg, title="Clipboard")

    def action_delete_favorite(self) -> None:
        sess = self.get_selected_session()
        if not sess:
            return
        if not sess.is_saved:
            self.notify(_("This session is not in the favorites."), severity="warning")
            return
        delete_saved_session(sess.session_id)
        sess.is_saved = False
        self.notify(_("Session '{name}' removed from favorites.").format(name=sess.display_name), title=_("Removed"))
        self.load_data()

    def action_toggle_hide_session(self) -> None:
        """Hide or unhide the selected session from the active list."""
        sess = self.get_selected_session()
        if not sess:
            return

        if sess.is_hidden:
            ws_rules = get_hidden_workspace_matches(sess.project_name, sess.project_dir)
            unhide_session_fully(sess.session_id, sess.project_name, sess.project_dir)
            sess.is_hidden = False
            extra = ""
            if ws_rules:
                extra = _(
                    " (exception to the hidden workspace '{rules}'; "
                    "use 'w' to show the whole workspace again)"
                ).format(rules=', '.join(ws_rules))
            self.notify(_("Session '{name}' restored to the active list{extra}.").format(name=sess.display_name, extra=extra),
                        title=_("Unhidden"))
        else:
            hide_session(sess.session_id)
            sess.is_hidden = True
            self.notify(_("Session '{name}' HIDDEN from the list. (Press H to see hidden ones)").format(name=sess.display_name),
                        title=_("Hidden"))

        self.load_data()

    def action_hide_workspace_modal(self) -> None:
        """Open a modal to confirm hiding every session of the selected session's workspace/folder."""
        sess = self.get_selected_session()
        if not sess:
            return
        ws_name = sess.project_name or sess.project_dir
        if not ws_name:
            self.notify(_("This session has no associated workspace."), severity="warning")
            return

        if is_workspace_hidden(sess.project_name, sess.project_dir):
            rules = unhide_workspaces_of(sess.project_name, sess.project_dir)
            self.notify(
                _("Workspace(s) {rules} restored to the active list.").format(rules=', '.join(repr(r) for r in rules)),
                title=_("Workspace Unhidden"),
            )
            self.load_data()
            return

        def handle_hide_ws(confirmed: Optional[bool]) -> None:
            if confirmed:
                hide_workspace(ws_name)
                self.notify(_("All sessions of workspace '{name}' were hidden.").format(name=ws_name), title=_("Workspace Hidden"))
                self.load_data()

        self.push_screen(ConfirmHideWorkspaceModal(ws_name, sess.project_dir or ""), handle_hide_ws)

    def action_toggle_show_hidden(self) -> None:
        """Switch the view between normal sessions and hidden sessions."""
        self.show_hidden = not self.show_hidden
        self._update_subtitle()
        if self.show_hidden:
            self.notify(_("Showing only HIDDEN sessions. Press 'h' to restore one or 'H' to go back."),
                        title=_("Hidden Mode"), severity="warning")
        else:
            self.notify(_("Showing the normal list of active sessions."), title=_("Normal Mode"))
        self.load_data()

    def action_confirm_delete_disk(self) -> None:
        """Open a modal to confirm permanent deletion of the history from disk."""
        sess = self.get_selected_session()
        if not sess:
            return

        def handle_delete(confirmed: Optional[bool]) -> None:
            if confirmed:
                success, msg = delete_session_from_disk(sess)
                if success:
                    self.notify(msg, title=_("Deletion Complete"), severity="information")
                else:
                    self.notify(msg, title=_("Deletion Error"), severity="error")
                self.load_data()

        self.push_screen(ConfirmDeleteModal(sess), handle_delete)

    def action_toggle_bots(self) -> None:
        self.filter_bots = not self.filter_bots
        save_settings({"filter_bots": self.filter_bots})
        self._update_subtitle()
        if self.filter_bots:
            self.notify(_("Bots and automations were HIDDEN from the list."), title=_("Bot Filter"), severity="information")
        else:
            self.notify(_("Bots and automations are now VISIBLE in the list."), title=_("Bot Filter"), severity="warning")
        self.load_data()

    def action_reload_sessions(self) -> None:
        self.load_data()
        self.notify(_("Sessions reloaded from disk successfully!"), title=_("Updated"))

    def action_quit_app(self) -> None:
        self.exit(None)

    def action_escape_pressed(self) -> None:
        """Esc first clears the content/text filter; it only quits when there is no filter."""
        search_input = self.query_one("#search-input", Input)
        if self.content_ids is not None:
            self._set_content_filter("")
            return
        if search_input.value:
            search_input.value = ""
            return
        self.exit(None)

    def action_show_help(self, welcome: bool = False) -> None:
        title = _("Welcome to ast — panel shortcuts") if welcome else _("Panel shortcuts")
        body = tui_help_text()
        if welcome:
            body = (
                _("[b]This screen only shows the first time.[/b] Reopen it any time with [b]?[/b] or [b]F1[/b].\n\n") + body
            )
        self.push_screen(TextScreen(title, body))

    def action_show_release_notes(self, updated_from: str = "") -> None:
        """Release notes of the current version. After an upgrade, includes every version since the previous one."""
        if updated_from and updated_from != "updated":
            releases = releases_between(updated_from, __version__) or [get_release(__version__)]
        else:
            releases = [get_release(__version__)]
        releases = [r for r in releases if r]
        if not releases:
            self.notify(_("No notes for v{version}.").format(version=__version__), title=_("What's new"))
            return
        body = render_text(releases, markup=True)
        body += _("\n\n[dim]Full history in the terminal: ast release-notes --all[/dim]")
        if updated_from:
            title = _("ast updated to v{version} — what's new").format(version=__version__)
        else:
            title = _("What's new in v{version}").format(version=__version__)
        self.push_screen(TextScreen(title, body))

    def action_show_stats(self) -> None:
        self.notify(_("Calculating statistics..."), title=_("Stats"), timeout=2)
        try:
            sessions = scan_all_sessions(
                filter_bots=self.filter_bots, include_hidden=True, limit=10000, tool_filter=self.tool_filter
            )
            body = render_stats(compute_stats(sessions, days=30))
            body += _("\n\nIn the terminal: ast stats --days 7 | --all | --json")
        except Exception as e:  # pragma: no cover - defensive
            body = _("Could not compute the statistics: {error}").format(error=e)
        self.push_screen(TextScreen(_("Usage over the last 30 days"), body, markup=False))

    def _set_content_filter(self, query: str) -> None:
        query = query.strip()
        if not query:
            self.content_query = ""
            self.content_ids = None
            for s in self.all_sessions:
                s.search_snippet = ""
            self.notify(_("Content filter removed."), title=_("Search"))
        else:
            results = grep_sessions(self.all_sessions, query, max_hits_per_session=1)
            self.content_query = query
            self.content_ids = {s.session_id for s, _hits in results}
            self.notify(
                _('{count} session(s) mention "{query}". Esc clears the filter.').format(count=len(results), query=query),
                title=_("Content search"),
            )
        self._update_subtitle()
        self.apply_filter()
        self.query_one("#session-list", OptionList).focus()

    def action_content_search(self) -> None:
        def handle(result: Optional[str]) -> None:
            if result is not None:
                self._set_content_filter(result)

        self.push_screen(ContentSearchModal(self.content_query), handle)

    def action_export_session(self) -> None:
        sess = self.get_selected_session()
        if not sess:
            return
        try:
            path = default_export_path(sess)
            path.write_text(export_markdown(sess), encoding="utf-8")
            self.notify(_("Exported to {path}").format(path=path), title=_("Export"), timeout=8)
        except Exception as e:
            self.notify(_("Export failed: {error}").format(error=e), title=_("Export"), severity="error")

    def action_handoff_modal(self) -> None:
        sess = self.get_selected_session()
        if not sess:
            return
        available = [t for t in SUPPORTED_TOOLS if find_executable(t)]

        def handle(tool: Optional[str]) -> None:
            if tool:
                self.exit({"action": "handoff", "session": sess, "tool": tool})

        self.push_screen(HandoffModal(sess, available), handle)


def run_tui(query: str = "") -> Optional[Dict[str, Any]]:
    """Convenience function to start the TUI application."""
    app = AISessionApp(initial_query=query)
    return app.run()
