"""
Helper widgets and modals for the aisessiontool TUI.
"""

from typing import Optional, List
from textual.screen import ModalScreen
from textual.widgets import Input, Button, Label, Static
from textual.containers import Vertical, Horizontal, Container, VerticalScroll
from textual.app import ComposeResult
from textual.binding import Binding
from ..i18n import _
from ..models import SUPPORTED_TOOLS, TOOL_LABELS, Session

# Shortcuts shared by the modals: Esc cancels; Tab / arrows move between the buttons.
MODAL_BINDINGS = [
    Binding("escape", "cancel", _("Cancel"), show=False),
    Binding("tab", "app.focus_next", _("Next"), show=False),
    Binding("shift+tab", "app.focus_previous", _("Previous"), show=False),
    Binding("left", "app.focus_previous", _("Previous"), show=False),
    Binding("right", "app.focus_next", _("Next"), show=False),
]


class SaveSessionModal(ModalScreen[Optional[dict]]):
    """Modal to save or edit a session's alias, tags and tool."""

    BINDINGS = [Binding("escape", "cancel", _("Cancel"), show=False)]

    def action_cancel(self) -> None:
        self.dismiss(None)

    CSS = """
    SaveSessionModal {
        align: center middle;
        background: rgba(0, 0, 0, 0.7);
    }

    #modal-container {
        width: 70;
        height: auto;
        border: thick $accent;
        background: $surface;
        padding: 1 2;
    }

    .modal-title {
        text-align: center;
        text-style: bold;
        color: $accent;
        margin-bottom: 1;
    }

    .form-label {
        color: $text-muted;
        margin-top: 1;
    }

    #buttons-bar {
        margin-top: 2;
        align: right middle;
        height: auto;
    }

    #buttons-bar Button {
        margin-left: 2;
    }
    """

    def __init__(self, session: Session):
        super().__init__()
        self.session = session

    def compose(self) -> ComposeResult:
        with Container(id="modal-container"):
            yield Label(_("★ Save Session to Favorites"), classes="modal-title")
            yield Label(f"ID: [dim]{self.session.session_id}[/dim]")

            yield Label(_("Alias / Friendly Name:"), classes="form-label")
            yield Input(
                value=self.session.alias,
                placeholder=_("e.g. RCA for bug IKSWW-1234, Pipeline refactoring..."),
                id="input-alias"
            )

            yield Label(_("Tags (comma-separated):"), classes="form-label")
            tags_val = ", ".join(self.session.tags) if self.session.tags else ""
            yield Input(
                value=tags_val,
                placeholder=_("e.g. #bug, #camera, #release"),
                id="input-tags"
            )

            yield Label(_("Default Tool (gemini, claude or agy):"), classes="form-label")
            yield Input(
                value=self.session.tool or "gemini",
                placeholder=_("gemini, claude or agy"),
                id="input-tool"
            )

            yield Label(_("Description / Notes:"), classes="form-label")
            yield Input(
                value=self.session.description,
                placeholder=_("Short summary of what was done in this session..."),
                id="input-desc"
            )

            with Horizontal(id="buttons-bar"):
                yield Button(_("Cancel"), variant="default", id="btn-cancel")
                yield Button(_("Save"), variant="primary", id="btn-save")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-save":
            alias = self.query_one("#input-alias", Input).value.strip()
            tags_raw = self.query_one("#input-tags", Input).value.strip()
            tool = self.query_one("#input-tool", Input).value.strip().lower()
            desc = self.query_one("#input-desc", Input).value.strip()

            tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
            # Make sure tags start with #
            tags = [t if t.startswith("#") else f"#{t}" for t in tags]

            if tool not in SUPPORTED_TOOLS:
                tool = self.session.tool if self.session.tool in SUPPORTED_TOOLS else "gemini"

            self.dismiss({
                "alias": alias,
                "tags": tags,
                "tool": tool,
                "description": desc,
            })
        else:
            self.dismiss(None)


class ConfirmDeleteModal(ModalScreen[bool]):
    """Confirmation modal for permanent deletion from disk."""

    BINDINGS = MODAL_BINDINGS

    def action_cancel(self) -> None:
        self.dismiss(False)

    CSS = """
    ConfirmDeleteModal {
        align: center middle;
        background: rgba(0, 0, 0, 0.8);
    }

    #confirm-container {
        width: 65;
        height: auto;
        border: thick $error;
        background: $surface;
        padding: 1 2;
    }

    .confirm-title {
        text-align: center;
        text-style: bold;
        color: $error;
        margin-bottom: 1;
    }

    .confirm-warning {
        color: #f87171;
        margin-top: 1;
        margin-bottom: 1;
    }

    #confirm-buttons {
        margin-top: 2;
        align: right middle;
        height: auto;
    }

    #confirm-buttons Button {
        margin-left: 2;
    }
    """

    def __init__(self, session: Session):
        super().__init__()
        self.session = session

    def compose(self) -> ComposeResult:
        with Container(id="confirm-container"):
            yield Label(_("🗑  Delete Session from Disk"), classes="confirm-title")
            yield Label(_("Session: [bold white]{name}[/bold white] ({short_id}) \\[{tool}]").format(
                name=self.session.display_name, short_id=self.session.short_id, tool=self.session.tool_label))
            yield Label(_("Project: [cyan]{project}[/cyan]").format(
                project=self.session.project_name or self.session.project_dir))
            yield Label(
                _("This conversation's history leaves Gemini/Claude/agy and goes to the [bold]ast trash[/bold],\n"
                  "where it stays for 30 days. To undo: [bold]ast trash restore {short_id}[/bold]\n"
                  "[dim]Tab/←/→ switch buttons • Enter confirms • Esc cancels[/dim]").format(short_id=self.session.short_id),
                classes="confirm-warning"
            )

            with Horizontal(id="confirm-buttons"):
                yield Button(_("Cancel"), variant="default", id="btn-cancel")
                yield Button(_("Move to trash"), variant="error", id="btn-delete")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-delete":
            self.dismiss(True)
        else:
            self.dismiss(False)


class ConfirmHideWorkspaceModal(ModalScreen[bool]):
    """Confirmation modal to hide every session of a workspace or folder."""

    BINDINGS = MODAL_BINDINGS
    DEFAULT_CSS = ConfirmDeleteModal.CSS.replace("ConfirmDeleteModal", "ConfirmHideWorkspaceModal")

    def action_cancel(self) -> None:
        self.dismiss(False)

    def __init__(self, workspace_name: str, workspace_dir: str):
        super().__init__()
        self.workspace_name = workspace_name
        self.workspace_dir = workspace_dir

    def compose(self) -> ComposeResult:
        with Container(id="confirm-container"):
            yield Label(_("📁 Hide Workspace / Folder"), classes="confirm-title")
            yield Label(_("Workspace: [bold cyan]{name}[/bold cyan]").format(name=self.workspace_name))
            if self.workspace_dir and self.workspace_dir != self.workspace_name:
                yield Label(_("Path: [dim]{path}[/dim]").format(path=self.workspace_dir))
            yield Label(
                _("\nAll sessions belonging to this workspace will be [bold yellow]hidden from the main list[/bold yellow].\n"
                  "You can view or restore them at any time in Hidden Mode ('H') or via the CLI."),
                classes="confirm-warning"
            )

            with Horizontal(id="confirm-buttons"):
                yield Button(_("Cancel"), variant="default", id="btn-cancel")
                yield Button(_("Hide Workspace"), variant="warning", id="btn-hide-ws")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-hide-ws":
            self.dismiss(True)
        else:
            self.dismiss(False)


_TEXT_SCREEN_CSS = """
TextScreen {
    align: center middle;
    background: rgba(0, 0, 0, 0.75);
}
#text-container {
    width: 96;
    max-width: 95%;
    height: 85%;
    border: thick $accent;
    background: $surface;
    padding: 0 1;
}
#text-title {
    width: 100%;
    text-align: center;
    text-style: bold;
    color: $accent;
    padding: 1 0;
}
#text-scroll {
    height: 1fr;
}
#text-hint {
    width: 100%;
    text-align: center;
    color: $text-muted;
    padding: 0 0 1 0;
}
"""


class TextScreen(ModalScreen[None]):
    """Read-only scrollable screen (help, stats). Closes with Esc, q, ? or F1."""

    DEFAULT_CSS = _TEXT_SCREEN_CSS
    BINDINGS = [
        Binding("escape", "close", _("Close"), show=False),
        Binding("q", "close", _("Close"), show=False),
        Binding("question_mark", "close", _("Close"), show=False),
        Binding("f1", "close", _("Close"), show=False),
    ]

    def __init__(self, title: str, body: str, markup: bool = True):
        super().__init__()
        self.title_text = title
        self.body = body
        self.use_markup = markup

    def compose(self) -> ComposeResult:
        with Vertical(id="text-container"):
            yield Label(self.title_text, id="text-title")
            with VerticalScroll(id="text-scroll"):
                yield Static(self.body, markup=self.use_markup, id="text-body")
            yield Label(_("↑/↓ scroll • Esc closes"), id="text-hint")

    def on_mount(self) -> None:
        self.query_one("#text-scroll").focus()

    def action_close(self) -> None:
        self.dismiss(None)


class ContentSearchModal(ModalScreen[Optional[str]]):
    """Asks for the text to search in the full content of the conversations."""

    BINDINGS = [Binding("escape", "cancel", _("Cancel"), show=False)]
    DEFAULT_CSS = SaveSessionModal.CSS.replace("SaveSessionModal", "ContentSearchModal")

    def __init__(self, initial: str = ""):
        super().__init__()
        self.initial = initial

    def compose(self) -> ComposeResult:
        with Container(id="modal-container"):
            yield Label(_("🔎 Search conversation content"), classes="modal-title")
            yield Label(
                _("Searches ALL messages (yours and the AI's), not just the name/first message.\n"
                  "[dim]Enter searches • Esc cancels • empty search clears the filter[/dim]")
            )
            yield Input(value=self.initial, placeholder=_("e.g. timeout 503, function name, ticket..."), id="input-content-query")

    def on_mount(self) -> None:
        self.query_one("#input-content-query", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value.strip())

    def action_cancel(self) -> None:
        self.dismiss(None)


class HandoffModal(ModalScreen[Optional[str]]):
    """Picks the target tool to continue the session in."""

    BINDINGS = MODAL_BINDINGS
    DEFAULT_CSS = ConfirmDeleteModal.CSS.replace("ConfirmDeleteModal", "HandoffModal").replace("$error", "$accent")

    def __init__(self, session: Session, available: List[str]):
        super().__init__()
        self.session = session
        self.available = available

    def compose(self) -> ComposeResult:
        with Container(id="confirm-container"):
            yield Label(_("↪ Continue in another tool"), classes="confirm-title")
            yield Label(_("Session: [bold white]{name}[/bold white] \\[{tool}]").format(
                name=self.session.display_name, tool=self.session.tool_label))
            yield Label(
                _("ast builds a summary (goal, changed files, last messages), saves it to\n"
                  "~/.aisessiontool/handoff/ and opens the chosen tool in the project folder,\n"
                  "already asking it to read that context. The original session is not changed.\n"
                  "[dim]Tab/←/→ switch • Enter picks • Esc cancels[/dim]"),
                classes="confirm-warning",
            )
            with Horizontal(id="confirm-buttons"):
                yield Button(_("Cancel"), variant="default", id="btn-cancel")
                for tool in SUPPORTED_TOOLS:
                    if tool == self.session.tool:
                        continue
                    label = TOOL_LABELS.get(tool, tool.upper())
                    if tool not in self.available:
                        label += _(" (not installed)")
                    yield Button(label, variant="primary", id=f"btn-to-{tool}", disabled=tool not in self.available)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id or ""
        self.dismiss(bid[len("btn-to-"):] if bid.startswith("btn-to-") else None)

    def action_cancel(self) -> None:
        self.dismiss(None)

