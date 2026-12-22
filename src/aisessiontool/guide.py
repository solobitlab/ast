"""Help texts for aisessiontool (used by `ast guide` and by the TUI help screen).

The constants hold the English source text; call `quick_start_text()` and
`tui_help_text()` to get them in the current interface language.
"""

from .i18n import _

QUICK_START = """\
aisessiontool (ast) — find, resume and organize your AI conversations
=====================================================================

ast gathers the sessions from Gemini CLI, Claude Code and Antigravity (agy)
in one place and reopens each conversation IN THE ORIGINAL project folder,
from any directory in the terminal.

GETTING STARTED
  ast                         Opens the visual panel (arrows to move, Enter resumes).
  ast list                    Lists recent sessions, numbered.
  ast resume 3                Resumes session #3 from the list, in the right folder.
  ast save "nice name"        Bookmarks the latest session in the current folder with a nickname.

FIND A CONVERSATION
  ast list webapp             Filters by nickname, project, tag, model or ID.
  ast grep "error 503"        Searches the CONTENT of all conversations and shows the excerpt.
  ast info 3                  Details: model, tokens, cost, branch, changed files.

UNDERSTAND YOUR USAGE
  ast stats                   Last 30 days at a glance: tokens, estimated cost, models, projects.
  ast stats --days 7          Just the last week  (--all for the whole history).
  ast list --sort cost        Most expensive sessions first  (--sort tokens | date).

TAKE THE CONVERSATION FURTHER
  ast export 3                Writes the conversation as Markdown (for a ticket, wiki or review).
  ast handoff 3 --to claude   Continues the session in ANOTHER tool: ast builds a summary
                              (goal, files, last messages) and opens the chosen tool
                              in the project folder with that context already loaded.

ORGANIZE AND CLEAN UP
  ast hide 3                  Hides it from the list (without deleting).   ast unhide 3  undoes it.
  ast delete 3 --purge        Deletes it from disk — it goes to the TRASH for 30 days.
  ast trash                   Shows the trash.   ast trash restore <id>  undoes the deletion.
  ast prune --older-than 90d  Preview of what would be cleaned; confirm to move it to the trash.

UPDATES
  ast updates itself on every run.
  ast release-notes           What changed in this version  (--all: full history).
  ast update                  Forces a check for a new version and shows the channel.

TIPS
  • Numbers (#) always refer to the `ast list` list (without filters).
  • You can also use the ID (or just its beginning, e.g. 3fa2c1) or the nickname.
  • Costs are ESTIMATES based on public API prices. Subscriptions (Claude Pro/Max,
    Gemini Code Assist) are not billed per token. To add or adjust prices, edit
    ~/.aisessiontool/settings.json, key "pricing", for example:
        "pricing": {"gemini-3.8-flash": {"input": 1.5, "output": 9.0, "cache_read": 0.15}}
    (US$ per 1 million tokens; the key matches the beginning of the model name).
  • ast updates itself on every run (GitHub or Gerrit). To turn it off: ast config --auto-update off
  • Interface language: ast config --language pt-BR   (en | pt-BR | auto)
  • Help for any command: ast <command> -h   (e.g. ast prune -h)
"""

TUI_HELP = """\
[b]Navigation[/b]
  [b]↑ ↓[/b]        Move in the list          [b]Tab[/b] / [b]↓[/b]  Leave the search for the list
  [b]Enter[/b]      Resume the session in the original project folder
  [b]Typing[/b]     Filters by nickname, project, tag, model or ID (with focus on the search)
  [b]Ctrl+F[/b]     Search the CONTENT of conversations (shows the matching excerpt)

[b]Selected session[/b]
  [b]s[/b]  Bookmark / edit nickname, tags and notes          [b]d[/b]  Remove bookmark
  [b]e[/b]  Export to Markdown                                [b]c[/b]  Copy the ID
  [b]o[/b]  Continue in another tool (Gemini ↔ Claude ↔ agy)
  [b]t[/b]  Change the tool used to resume
  [b]h[/b]  Hide / show again                                 [b]w[/b]  Hide / show the workspace
  [b]x[/b]  Delete from disk (goes to the trash for 30 days; undo: ast trash restore <id>)

[b]Overview[/b]
  [b]S[/b]  Usage statistics (tokens, estimated cost, models, projects)
  [b]F2[/b] or [b]n[/b]  Release notes (what changed) — available at any time
  [b]f[/b]  Filter by tool (All → Claude → Gemini → agy)
  [b]b[/b]  Show / hide sessions from bots and automations
  [b]H[/b]  Show only hidden sessions                         [b]r[/b]  Reload from disk
  [b]?[/b] or [b]F1[/b]  This help                                   [b]q[/b] / [b]Esc[/b]  Quit

[dim]Letter shortcuts work with focus on the LIST (Tab or ↓ leave the search).
With focus on the search, Esc clears the text; with a content filter active, Esc removes the filter.
Costs are estimates based on public API prices. Full guide in the terminal: ast guide[/dim]
"""


def quick_start_text() -> str:
    """The `ast guide` text in the current interface language."""
    return _(QUICK_START)


def tui_help_text() -> str:
    """The TUI help screen text (Rich markup) in the current interface language."""
    return _(TUI_HELP)
