"""
Command line interface (CLI) for aisessiontool.
Supports Gemini CLI, Claude Code and Antigravity (agy), with direct subcommands for
servers/automation (list, save, resume, delete)
and an interactive TUI visual mode with a graceful fallback to the standard library.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .config import (
    clear_hidden_sessions,
    clear_hidden_workspaces,
    delete_saved_session,
    get_hidden_sessions,
    get_hidden_workspaces,
    get_settings_path,
    hide_session,
    hide_workspace,
    is_session_hidden,
    is_workspace_hidden,
    load_saved_sessions,
    load_settings,
    save_session,
    save_settings,
    set_preferred_tool,
    get_hidden_workspace_matches,
    unhide_session,
    unhide_session_fully,
    unhide_workspace,
)
from .i18n import _, language_label, normalize_language, set_language
from .launcher import find_executable, launch_session, resolve_effective_tool
from .legacy import import_legacy_sessions
from .models import Session, ToolType
from .scanner import (
    delete_session_from_disk,
    session_disk_usage,
    find_session_by_id_or_alias,
    scan_all_sessions,
)
from .features import (
    auto_purge_trash,
    compute_stats,
    default_export_path,
    empty_trash,
    ensure_insights,
    export_markdown,
    fmt_bytes,
    grep_sessions,
    list_trash,
    parse_age,
    prepare_handoff,
    render_stats,
    restore_from_trash,
    select_prune_candidates,
)
from .guide import quick_start_text
from .pricing import fmt_cost, fmt_tokens, session_cost, short_model
from .updater import (
    auto_update_on_start,
    is_ast_repo,
    reexec_latest,
    run_interactive_update,
)

TOOL_CHOICES = ["gemini", "agy", "claude"]
LANGUAGE_CHOICES = ["auto", "en", "pt-BR"]

# Answers accepted as "yes" in confirmation prompts (both languages).
_YES_ANSWERS = ("s", "sim", "y", "yes")


def tool_from_args(args: argparse.Namespace) -> Optional[str]:
    """Read the tool chosen via --agy / --gemini / --claude / --tool."""
    for name in TOOL_CHOICES:
        if getattr(args, name, False):
            return name
    tool = getattr(args, "tool", None)
    return tool.lower().strip() if tool else None


def default_listing(tool_filter: Optional[str] = None, include_bots: bool = False, limit: int = 50) -> List[Session]:
    """The same numbered list shown by `ast list` (basis of the #N indexes in every command)."""
    settings = load_settings()
    return scan_all_sessions(
        filter_bots=bool(settings.get("filter_bots", False)) and not include_bots,
        limit=limit,
        tool_filter=tool_filter,
    )


def resolve_target(target: str, tool_filter: Optional[str] = None) -> Optional[Session]:
    """
    Resolve the target of a command: listing number (#N from `ast list`),
    exact ID, exact alias or unique ID prefix.
    """
    t = (target or "").strip()
    if not t:
        return None
    if t.isdigit() and len(t) <= 4:
        sessions = default_listing(tool_filter)
        idx = int(t) - 1
        if 0 <= idx < len(sessions):
            return sessions[idx]
    return find_session_by_id_or_alias(t)


def _ellipsis(text: str, width: int) -> str:
    text = text or ""
    return text if len(text) <= width else text[: max(width - 1, 1)] + "…"


def print_table(sessions: List[Session], show_usage: bool = True) -> None:
    """Print the numbered session list (the # is used by resume/info/export/delete...)."""
    if not sessions:
        print(_("No sessions found."))
        print(_("Tip: ast looks in ~/.gemini/tmp, ~/.claude/projects and in the agy data."))
        print(_("      Use 'ast list -a' to include bots, or 'ast list --hidden' for the hidden ones."))
        return

    head = (f"{'#':<3} {'★':<1} {_('TOOL'):<8} {_('NAME / ALIAS'):<28} {_('PROJECT'):<20} "
            f"{_('DATE'):<11}")
    if show_usage:
        head += f" {_('MODEL'):<14} {'TOKENS':>7} {_('COST*'):>10}"
    head += "  ID"
    print(head)
    print("-" * (len(head) + 8))
    for i, s in enumerate(sessions, 1):
        star = "★" if s.is_saved else " "
        name = s.alias or s.short_id
        if s.is_hidden:
            name = _("[HIDDEN]") + " " + name
        proj = s.project_name or Path(s.project_dir).name
        dt = (s.updated_at or s.created_at)[:10]
        line = f"{i:<3} {star:<1} {'[' + s.tool_label + ']':<8} {_ellipsis(name, 28):<28} {_ellipsis(proj, 20):<20} {dt:<11}"
        if show_usage:
            cost, complete = session_cost(s)
            cost_s = "-" if not s.total_tokens else (_("n/a") if cost is None else fmt_cost(cost, complete).replace("US$ ", "$"))
            tok_s = fmt_tokens(s.total_tokens) if s.total_tokens else "-"
            line += f" {_ellipsis(short_model(s.model) or '-', 14):<14} {tok_s:>7} {cost_s:>10}"
        line += f"  {s.short_id}"
        print(line)
    if show_usage:
        print("\n" + _("* Cost estimated from public API prices (subscriptions are not billed per token). Details: ast info <#>"))


def fallback_interactive_resume(query: str = "") -> None:
    """
    Clean interactive fallback using only the Python standard library.
    Runs when the Textual package is not installed in the current environment.
    """
    print("=" * 70)
    print(_(" aisessiontool - Interactive Terminal Mode"))
    print("=" * 70)
    sessions = scan_all_sessions(filter_bots=True, limit=20)
    if query:
        sessions = [s for s in sessions if s.matches_query(query)]

    if not sessions:
        print(_("No sessions found."))
        return

    print_table(sessions)
    print("-" * 70)
    try:
        choice = input(_("Type the session number [#] or ID/Alias to resume (or Enter to quit): ")).strip()
    except (KeyboardInterrupt, EOFError):
        print("\n" + _("Operation cancelled."))
        return

    if not choice:
        return

    target_sess = None
    if choice.isdigit():
        idx = int(choice) - 1
        if 0 <= idx < len(sessions):
            target_sess = sessions[idx]
    else:
        target_sess = find_session_by_id_or_alias(choice)

    if target_sess:
        launch_session(target_sess)
    else:
        print(_("Error: Session '{target}' not found.").format(target=choice), file=sys.stderr)


def cmd_ui(args: argparse.Namespace) -> None:
    """Open the full TUI or fall back gracefully, with a visual progress indicator."""
    try:
        from rich.console import Console
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

        console = Console()
        with Progress(
            SpinnerColumn(spinner_name="dots"),
            TextColumn("[bold cyan]ast[/bold cyan] [dim]•[/dim] [white]{task.description}[/white]"),
            BarColumn(bar_width=25, style="blue", complete_style="bold cyan"),
            console=console,
            transient=True,
        ) as progress:
            task = progress.add_task(_("Starting aisessiontool..."), total=100)
            progress.update(task, advance=30, description=_("Loading Textual environment..."))
            from .tui.app import run_tui
            progress.update(task, advance=40, description=_("Indexing active sessions..."))
            from .scanner import scan_all_sessions
            scan_all_sessions(limit=50)
            progress.update(task, advance=30, description=_("Ready!"))
            import time
            time.sleep(0.5)

        result = run_tui(query=args.query or "")
        if result and result.get("action") == "resume":
            sess = result.get("session")
            override_tool = result.get("tool")
            if sess:
                launch_session(sess, override_tool=override_tool)
        elif result and result.get("action") == "handoff" and result.get("session"):
            _run_handoff(result["session"], result["tool"])
    except ImportError as e:
        print(_("Warning: Textual library not available in the current environment ({error}).").format(error=e),
              file=sys.stderr)
        print(_("Starting native interactive mode..."), file=sys.stderr)
        fallback_interactive_resume(query=args.query or "")


def cmd_list(args: argparse.Namespace) -> None:
    settings = load_settings()
    filter_bots = settings.get("filter_bots", False) and not args.all
    hidden = getattr(args, "hidden", False)

    tool_req = tool_from_args(args)

    sessions = scan_all_sessions(
        filter_bots=filter_bots,
        saved_only=args.saved_only,
        include_hidden=hidden,
        hidden_only=hidden,
        limit=args.limit,
        tool_filter=tool_req,
    )

    if args.filter:
        sessions = [s for s in sessions if s.matches_query(args.filter)]

    if tool_req and tool_req in TOOL_CHOICES:
        sessions = [s for s in sessions if s.tool.lower() == tool_req]

    if getattr(args, "model", None):
        m = args.model.lower()
        sessions = [s for s in sessions if m in (s.model or "").lower() or any(m in k.lower() for k in s.usage_by_model)]

    sort = getattr(args, "sort", "date") or "date"
    if sort == "tokens":
        sessions.sort(key=lambda s: s.total_tokens, reverse=True)
    elif sort == "cost":
        sessions.sort(key=lambda s: (session_cost(s)[0] or 0.0, s.total_tokens), reverse=True)

    if args.json:
        data = [s.to_dict() for s in sessions]
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return

    print_table(sessions)


def cmd_resume(args: argparse.Namespace) -> None:
    target = args.target

    if not target:
        # No target given: open the UI or the menu
        cmd_ui(args)
        return

    override_tool = tool_from_args(args)
    session = resolve_target(target)

    if not session:
        print(_("Error: Session '{target}' not found in the catalog or on disk.").format(target=target), file=sys.stderr)
        sys.exit(1)

    code = launch_session(session, override_tool=override_tool, dry_run=args.dry_run)
    sys.exit(code)


def cmd_save(args: argparse.Namespace) -> None:
    target_id = args.id
    target_dir = args.dir
    alias = args.alias or ""

    # No ID given: pick the most recent human session
    if not target_id:
        recent = scan_all_sessions(filter_bots=True, limit=10)
        # Prefer sessions from the current folder
        pwd = str(Path.cwd().resolve())
        pwd_norm = os.path.normcase(os.path.normpath(pwd))
        curr_proj_sessions = [
            s
            for s in recent
            if s.project_dir
            and os.path.normcase(os.path.normpath(s.project_dir)).startswith(pwd_norm)
        ]

        candidates = curr_proj_sessions if curr_proj_sessions else recent

        if not candidates:
            print(_("Error: No recent session found on the system to save."), file=sys.stderr)
            print(_("Specify the ID manually with --id <session_id>."), file=sys.stderr)
            sys.exit(1)

        if len(candidates) == 1 or not sys.stdin.isatty():
            target_sess = candidates[0]
            target_id = target_sess.session_id
            if not target_dir:
                target_dir = target_sess.project_dir
        else:
            print(_("Recent sessions found:"))
            print_table(candidates[:5])
            print()
            try:
                choice = input(_("Select the number of the session to save [1-{max}] (Default: 1): ")
                               .format(max=len(candidates[:5]))).strip()
            except (KeyboardInterrupt, EOFError):
                print("\n" + _("Operation cancelled."))
                return

            choice_idx = int(choice) - 1 if choice.isdigit() else 0
            if 0 <= choice_idx < len(candidates[:5]):
                target_sess = candidates[choice_idx]
                target_id = target_sess.session_id
                if not target_dir:
                    target_dir = target_sess.project_dir
            else:
                target_sess = candidates[0]
                target_id = target_sess.session_id
                if not target_dir:
                    target_dir = target_sess.project_dir

    if not target_id:
        print(_("Error: Session ID is required."), file=sys.stderr)
        sys.exit(1)

    existing = resolve_target(target_id) if args.id else find_session_by_id_or_alias(target_id)
    if existing:
        sess = existing
        if alias:
            sess.alias = alias
        if target_dir:
            sess.project_dir = str(Path(target_dir).resolve())
            sess.project_name = Path(target_dir).name
    else:
        pdir = str(Path(target_dir).resolve()) if target_dir else str(Path.cwd().resolve())
        default_t = resolve_effective_tool().value
        sess = Session(
            session_id=target_id,
            tool=default_t,
            alias=alias,
            project_dir=pdir,
            project_name=Path(pdir).name,
        )

    chosen = tool_from_args(args)
    if chosen:
        sess.tool = chosen

    if args.tags:
        new_tags = [t.strip() for t in args.tags.split(",") if t.strip()]
        new_tags = [t if t.startswith("#") else f"#{t}" for t in new_tags]
        sess.tags = list(set(sess.tags + new_tags))

    if args.desc:
        sess.description = args.desc

    sess.is_saved = True
    save_session(sess)

    print("=" * 60)
    print(_(" Session Saved to Favorites Successfully!"))
    print(_(" Name/Alias: {name}").format(name=sess.display_name))
    print(f" ID:         {sess.session_id}")
    print(_(" Tool:       {tool}").format(tool=sess.tool_label))
    print(_(" Directory:  {path}").format(path=sess.project_dir))
    if sess.tags:
        print(f" Tags:       {' '.join(sess.tags)}")
    print("=" * 60)


def cmd_hide(args: argparse.Namespace) -> None:
    if getattr(args, "workspace", None):
        ws = args.workspace.strip()
        if hide_workspace(ws):
            print(_("✓ Workspace/Folder '{workspace}' added to the hidden list.").format(workspace=ws))
            print(_("All sessions of this workspace will be hidden by default."))
            print(_("Tip: Use 'ast list --hidden' to see them or 'ast unhide --workspace {workspace}' to restore.")
                  .format(workspace=ws))
        else:
            print(_("Warning: The workspace '{workspace}' was already in the hidden list.").format(workspace=ws))
        return

    target = getattr(args, "target", "")
    if not target:
        print(_("Error: Specify the ID/Alias of the session to hide or use --workspace <name>."), file=sys.stderr)
        sys.exit(1)

    target_sess = resolve_target(target)
    if not target_sess:
        print(_("Error: Session '{target}' not found.").format(target=target), file=sys.stderr)
        sys.exit(1)

    hide_session(target_sess.session_id)
    print(_("✓ Session '{name}' ({short_id}) hidden successfully.")
          .format(name=target_sess.display_name, short_id=target_sess.short_id))
    print(_("Tip: Use 'ast list --hidden' to list hidden sessions or 'ast unhide' to restore."))


def cmd_unhide(args: argparse.Namespace) -> None:
    if getattr(args, "all", False):
        s_count = clear_hidden_sessions()
        w_count = clear_hidden_workspaces()
        print(_("✓ All sessions and workspaces were unhidden successfully ({sessions} sessions and {workspaces} workspaces restored).")
              .format(sessions=s_count, workspaces=w_count))
        return

    if getattr(args, "workspace", None):
        ws = args.workspace.strip()
        if unhide_workspace(ws):
            print(_("✓ Workspace/Folder '{workspace}' restored to the active list successfully.").format(workspace=ws))
        else:
            print(_("Warning: No hidden workspace found matching '{workspace}'.").format(workspace=ws), file=sys.stderr)
        return

    target = getattr(args, "target", "")
    if not target:
        print(_("Error: Specify the ID/Alias of the session to restore, --workspace <name> or --all."), file=sys.stderr)
        sys.exit(1)

    target_sess = resolve_target(target)
    if target_sess:
        ws_rules = get_hidden_workspace_matches(target_sess.project_name, target_sess.project_dir)
        if unhide_session_fully(target_sess.session_id, target_sess.project_name, target_sess.project_dir):
            print(_("✓ Session '{name}' ({short_id}) restored to the active list.")
                  .format(name=target_sess.display_name, short_id=target_sess.short_id))
            if ws_rules:
                print(_("  (exception to the hidden workspace: {rules}; "
                        "to show the whole workspace again: ast unhide --workspace {workspace})")
                      .format(rules=", ".join(ws_rules), workspace=ws_rules[0]))
        else:
            print(_("Warning: the session '{name}' was not hidden.").format(name=target_sess.display_name), file=sys.stderr)
        return

    if unhide_session(target):
        print(_("✓ Session '{target}' restored to the active list.").format(target=target))
    else:
        print(_("Warning: No hidden session found with identifier '{target}'.").format(target=target), file=sys.stderr)


def cmd_delete(args: argparse.Namespace) -> None:
    target = args.target
    permanent = getattr(args, "permanent", False)
    is_purge = getattr(args, "purge", False) or permanent
    force = getattr(args, "force", False)

    target_sess = resolve_target(target)

    if not target_sess:
        # Plain favorite removal: try sessions.json directly
        if not is_purge and delete_saved_session(target):
            print(_("Session '{name}' removed from favorites successfully.").format(name=target))
            return
        print(_("Error: No session found with identifier '{target}'.").format(target=target), file=sys.stderr)
        sys.exit(1)

    if is_purge:
        if not force:
            action = _("PERMANENTLY DELETE") if permanent else _("move to the trash (restorable for 30 days)")
            print(
                _("You are about to {action} the history of session "
                  "[{tool}] '{name}' ({session_id}) "
                  "from project {project} — {size}.").format(
                    action=action, tool=target_sess.tool_label, name=target_sess.display_name,
                    session_id=target_sess.session_id, project=target_sess.project_dir or "-",
                    size=fmt_bytes(session_disk_usage(target_sess)),
                )
            )
            try:
                confirm = input(_("Do you really want to continue? [y/N]: ")).strip().lower()
                if confirm not in _YES_ANSWERS:
                    print(_("Operation cancelled."))
                    return
            except (KeyboardInterrupt, EOFError):
                print("\n" + _("Operation cancelled."))
                return
        success, msg = delete_session_from_disk(target_sess, permanent=permanent)
        if success:
            print(f"✓ {msg}")
        else:
            print(_("Error while deleting: {msg}").format(msg=msg), file=sys.stderr)
            sys.exit(1)
    else:
        if delete_saved_session(target_sess.session_id):
            print(_("Session '{name}' removed from favorites successfully.").format(name=target_sess.display_name))
            print(_("Note: The files on disk are still preserved. To delete them from disk use: ast delete <id> --purge"))
        else:
            print(_("Warning: The session '{name}' was not saved in favorites.").format(name=target_sess.display_name),
                  file=sys.stderr)


def _hint(command: str, text: str) -> str:
    """One line of the 'usage tips' block: aligned command + translated description."""
    return f"   {command:<31}-> {text}"


def cmd_config(args: argparse.Namespace) -> None:
    """Show or change the user preferences in ~/.aisessiontool/settings.json."""
    changed = False
    settings = load_settings()

    chosen_tool = "auto" if getattr(args, "auto", False) else tool_from_args(args)

    if chosen_tool:
        filter_only = not getattr(args, "all_tools", False)
        settings = set_preferred_tool(chosen_tool, filter_only_preferred=filter_only)
        changed = True

    if getattr(args, "channel", None):
        settings["update_channel"] = args.channel.strip().lower()
        save_settings(settings)
        changed = True

    if getattr(args, "repo", None):
        repo = Path(args.repo).expanduser().resolve()
        if not is_ast_repo(repo):
            print(_("Error: '{path}' is not a Git clone of aisessiontool (expected .git and src/aisessiontool).")
                  .format(path=repo), file=sys.stderr)
            sys.exit(1)
        settings["repo_path"] = str(repo)
        save_settings(settings)
        changed = True

    if getattr(args, "hide_workspace", None):
        hide_workspace(args.hide_workspace)
        changed = True

    if getattr(args, "unhide_workspace", None):
        unhide_workspace(args.unhide_workspace)
        changed = True

    if getattr(args, "clear_hidden", False):
        clear_hidden_sessions()
        clear_hidden_workspaces()
        changed = True

    if getattr(args, "bots", None):
        bval = args.bots.strip().lower()
        # bots=on -> filter_bots=True (hides bots, as the help says); bots=off -> shows them
        settings["filter_bots"] = bval in ("on", "true", "1", "hide")
        save_settings(settings)
        changed = True

    if getattr(args, "auto_update", None):
        uval = args.auto_update.strip().lower()
        settings["auto_update"] = uval in ("on", "true", "1", "yes")
        save_settings(settings)
        changed = True

    if getattr(args, "add_bot_workspace", None):
        ws = args.add_bot_workspace.strip()
        current_ws = settings.get("bot_workspaces", [])
        if ws and ws not in current_ws:
            current_ws.append(ws)
            settings["bot_workspaces"] = current_ws
            save_settings(settings)
            changed = True

    if getattr(args, "language", None):
        lang = normalize_language(args.language)
        if not lang:
            print(_("Error: unknown language '{value}'. Use one of: {choices}.")
                  .format(value=args.language, choices=", ".join(LANGUAGE_CHOICES)), file=sys.stderr)
            sys.exit(1)
        save_settings({"language": lang})
        set_language(lang)  # from here on, everything is printed in the new language
        changed = True
        print(_("✓ Interface language set to: {language}").format(
            language=_language_display(lang, from_env=False)))
        env_lang = os.environ.get("AST_LANG")
        if env_lang:
            print(_("Note: the AST_LANG environment variable ({value}) overrides this setting while it is set.")
                  .format(value=env_lang))

    agy_bin = find_executable("agy")
    gemini_bin = find_executable("gemini")
    claude_bin = find_executable("claude")
    settings = load_settings()
    hidden_count = len(get_hidden_sessions())
    hidden_workspaces = get_hidden_workspaces()
    not_found = _("Not found in PATH")

    print("=" * 60)
    if changed:
        print(_(" Configuration Updated Successfully!"))
    else:
        print(_(" aisessiontool v{version} (ast) configuration").format(version=__version__))
    print("=" * 60)
    print(_(" File:                {path}").format(path=get_settings_path()))
    print(_(" Current Version:     v{version}").format(version=__version__))
    print(_(" Default Tool:        {tool}").format(tool=settings.get("default_tool", "auto").upper()))
    print(_(" Display Filter:      {filter}").format(filter=settings.get("tool_filter", "all").upper()))
    print(_(" Update Channel:      {channel}").format(channel=settings.get("update_channel", "auto").upper()))
    print(_(" Hide Bots/Crons:     {value}").format(
        value=_("YES (active)") if settings.get("filter_bots", False) else _("NO (showing everything)")))
    print(_(" Git Auto-Update:     {value}").format(
        value=_("ON (every run)") if settings.get("auto_update", True) else _("OFF")))
    print(_(" Repository:          {path}").format(path=settings.get("repo_path") or _("not found")))
    language_forced = bool(getattr(args, "language", None))
    print(_(" Interface Language:  {language}").format(
        language=_language_display(settings.get("language"), from_env=not language_forced)))
    print(_(" Hidden Sessions:     {count}").format(count=hidden_count))
    if hidden_workspaces:
        print(_(" Hidden Workspaces:   {workspaces}").format(workspaces=", ".join(hidden_workspaces)))
    b_workspaces = settings.get("bot_workspaces", [])
    if b_workspaces:
        print(_(" Bot Workspaces:      {workspaces}").format(workspaces=", ".join(b_workspaces)))
    print("-" * 60)
    print(_(" Executables Detected on the System:"))
    print(f" • Antigravity (agy):  {agy_bin or not_found}")
    print(f" • Gemini CLI:         {gemini_bin or not_found}")
    print(f" • Claude Code:        {claude_bin or not_found}")
    print("-" * 60)
    print(_(" Usage tips:"))
    print(_hint("ast config --channel gerrit", _("Sets the update channel to Gerrit")))
    print(_hint("ast config --channel github", _("Sets the update channel to GitHub")))
    print(_hint("ast config --hide-workspace W", _("Hides every session of workspace/folder W")))
    print(_hint("ast config --clear-hidden", _("Restores every hidden session and folder")))
    print(_hint("ast config --bots on", _("Hides bot/subagent sessions")))
    print(_hint("ast config --claude", _("Sets Claude Code as the default tool")))
    print(_hint("ast config --repo PATH", _("Sets the Git clone used for auto-update")))
    print(_hint("ast config --auto-update off", _("Turns off automatic updates")))
    print(_hint("ast config --language en", _("Sets the interface language (auto, en, pt-BR)")))
    print(_hint("ast update", _("Updates the repository now via git")))
    print("=" * 60)


def _language_display(setting: Optional[str], from_env: bool = True) -> str:
    """Name of the interface language in use, plus where it comes from (auto / AST_LANG).

    from_env=False when the language was just forced by `ast config --language` in this run,
    so the label must not claim it came from AST_LANG.
    """
    label = language_label()
    if from_env and os.environ.get("AST_LANG"):
        return f"{label} (AST_LANG)"
    if normalize_language(setting) == "auto":
        return f"{label} (auto)"
    return label


def cmd_install(args: argparse.Namespace) -> None:
    """Install the self-contained executable in the user's PATH (Linux, macOS and Windows)."""
    import shutil
    import platform

    is_win = platform.system().lower() == "windows"
    home = Path.home()
    bin_dir = home / ".local" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)

    # Path of the file currently being executed
    current_entry = Path(sys.argv[0]).resolve()

    print("======================================================")
    print(_("          aisessiontool Automatic Installer      "))
    print("======================================================")

    if is_win:
        target_zip = bin_dir / "ast.zip"
        py_exe = sys.executable or "python"
        if current_entry.is_file() and current_entry.suffix.lower() == ".zip":
            shutil.copy2(current_entry, target_zip)
            cmd_wrapper = f'@echo off\r\n"{py_exe}" "%~dp0ast.zip" %*\r\n'
            ps1_wrapper = f'& "{py_exe}" (Join-Path $PSScriptRoot "ast.zip") @args\r\nexit $LASTEXITCODE\r\n'
        else:
            cmd_wrapper = f'@echo off\r\n"{py_exe}" -m aisessiontool %*\r\n'
            ps1_wrapper = f'& "{py_exe}" -m aisessiontool @args\r\nexit $LASTEXITCODE\r\n'

        (bin_dir / "ast.cmd").write_text(cmd_wrapper, encoding="utf-8")
        (bin_dir / "aisessiontool.cmd").write_text(cmd_wrapper, encoding="utf-8")
        (bin_dir / "ast.ps1").write_text(ps1_wrapper, encoding="utf-8")
        (bin_dir / "aisessiontool.ps1").write_text(ps1_wrapper, encoding="utf-8")

        # Update the user PATH in the registry if needed
        path_updated = False
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, winreg.KEY_ALL_ACCESS)
            try:
                cur_path, _regtype = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                cur_path = ""
            if str(bin_dir).lower() not in cur_path.lower():
                new_path = f"{cur_path};{bin_dir}" if cur_path else str(bin_dir)
                winreg.SetValueEx(key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
                path_updated = True
            winreg.CloseKey(key)
        except Exception:
            pass

        print(_("✓ Commands 'ast' and 'aisessiontool' (.cmd and .ps1) registered in {path}").format(path=bin_dir))
        if path_updated:
            print(_("✓ User PATH updated on Windows."))
            print(_('PowerShell tip: To use it in this window now, run: $env:Path += ";{path}"').format(path=bin_dir))
    else:
        # Linux & macOS
        ast_bin = bin_dir / "ast"
        ais_bin = bin_dir / "aisessiontool"

        if current_entry.is_file() and current_entry.suffix.lower() == ".zip":
            shutil.copy2(current_entry, ast_bin)
            ast_bin.chmod(0o755)
        else:
            wrapper = f'#!/usr/bin/env bash\nexec "{sys.executable}" -m aisessiontool "$@"\n'
            ast_bin.write_text(wrapper, encoding="utf-8")
            ast_bin.chmod(0o755)

        if ais_bin.is_symlink() or ais_bin.exists():
            ais_bin.unlink()
        ais_bin.symlink_to(ast_bin)

        # Configure PATH in the shell (.zshrc on Mac, .bashrc on Linux)
        is_zsh = "zsh" in os.environ.get("SHELL", "") or platform.system().lower() == "darwin"
        if is_zsh:
            shell_rc = home / ".zshrc"
        elif (home / ".bashrc").exists():
            shell_rc = home / ".bashrc"
        else:
            shell_rc = home / ".profile"

        path_configured = False
        cur_env_path = os.environ.get("PATH", "")
        if f":{bin_dir}:" in f":{cur_env_path}:":
            path_configured = True

        try:
            if not shell_rc.exists():
                shell_rc.touch()
            rc_content = shell_rc.read_text(encoding="utf-8", errors="ignore")
            if "HOME/.local/bin" not in rc_content and "$HOME/.local/bin" not in rc_content and str(bin_dir) not in rc_content:
                with open(shell_rc, "a", encoding="utf-8") as f:
                    f.write('\n# aisessiontool PATH\nexport PATH="$HOME/.local/bin:$PATH"\n')
                print(_("✓ Added export PATH to your {file}").format(file=shell_rc.name))
        except Exception:
            pass

        print(_("✓ Executables 'ast' and 'aisessiontool' installed in {path}/").format(path=bin_dir))

    # Set the preferred tool if given, or auto-detect it on the first install.
    # Record the source repository (for auto-update) when the zip runs from inside a clone.
    if current_entry.is_file() and is_ast_repo(current_entry.parent):
        save_settings({"repo_path": str(current_entry.parent)})
        print(_("✓ Auto-update linked to the repository {path}").format(path=current_entry.parent))

    chosen_tool = tool_from_args(args)

    if chosen_tool:
        set_preferred_tool(chosen_tool)
        print(_("✓ Default tool set to: {tool}").format(tool=chosen_tool.upper()))
    elif not get_settings_path().exists():
        installed = [t for t in TOOL_CHOICES if find_executable(t) is not None]
        if len(installed) == 1:
            set_preferred_tool(installed[0], filter_only_preferred=False)
            print(_("✓ {tool} automatically detected as the default tool!").format(tool=installed[0].upper()))

    # Import legacy sessions if there are any
    try:
        imported, skipped = import_legacy_sessions()
        if imported > 0:
            print(_("✓ {count} legacy sessions imported automatically!").format(count=imported))
    except Exception:
        pass

    print("\n======================================================")
    print(_("        Installation completed successfully! 🎉          "))
    print("======================================================")
    print(_("You can now run 'ast' from any folder in the terminal!"))
    if not is_win and not path_configured:
        print(_("Tip: To enable it in this window now, run: source ~/{file}").format(file=shell_rc.name))
    print()


def cmd_import_legacy(args: argparse.Namespace) -> None:
    imported, skipped = import_legacy_sessions()
    print(_("Import completed: {imported} sessions imported, {skipped} existing ones updated.")
          .format(imported=imported, skipped=skipped))


def _not_found(target: str) -> None:
    print(_("Error: session '{target}' not found.").format(target=target), file=sys.stderr)
    print(_("Tip: see the numbers with 'ast list' or search the content with 'ast grep <text>'."), file=sys.stderr)
    sys.exit(1)


def cmd_info(args: argparse.Namespace) -> None:
    from .launcher import read_git_branch, resume_command_preview
    target = args.target
    sess = resolve_target(target)
    if not sess:
        _not_found(target)
    ensure_insights(sess)

    print("=" * 64)
    print(f" {sess.display_name}")
    print("=" * 64)
    favorite = _("★ Favorite") if sess.is_saved else ""
    hidden = "  " + _("[HIDDEN]") if sess.is_hidden else ""
    print(_(" Tool:           {tool}   {favorite}{hidden}").format(tool=sess.tool_label, favorite=favorite, hidden=hidden))
    print(f" Session ID:     {sess.session_id}")
    print(_(" Resume with:    ast resume {short_id}   ({command})")
          .format(short_id=sess.short_id, command=resume_command_preview(sess.tool, sess.session_id)))
    print(_(" Project:        {path}").format(path=sess.project_dir))
    current = read_git_branch(sess.project_dir)
    if sess.git_branch or current:
        warn = _("  ⚠ differs from the current one") if sess.git_branch and current and current != sess.git_branch else ""
        print(_(" Branch:         session: {session_branch} · current: {current_branch}{warn}")
              .format(session_branch=sess.git_branch or "?", current_branch=current or "?", warn=warn))
    print(_(" Created at:     {date}").format(date=sess.created_at))
    print(_(" Updated at:     {date}").format(date=sess.updated_at))
    print(_(" Your messages:  {count}").format(count=sess.message_count))
    if sess.model:
        others = [m for m in sess.usage_by_model if m != sess.model]
        others_s = "  (+ " + ", ".join(others) + ")" if others else ""
        print(_(" Model:          {model}{others}").format(model=sess.model, others=others_s))
    if sess.total_tokens:
        t = sess.tokens
        cost, complete = session_cost(sess)
        print(_(" Tokens:         {total} = input {input} · output {output}"
                " · cache read {cache_read} · cache written {cache_write}"
                " · reasoning {reasoning}").format(
            total=fmt_tokens(sess.total_tokens), input=fmt_tokens(t["input"]), output=fmt_tokens(t["output"]),
            cache_read=fmt_tokens(t["cache_read"]), cache_write=fmt_tokens(t["cache_write"]),
            reasoning=fmt_tokens(t["reasoning"])))
        print(_(" Estimated cost: {cost}  (public API price)").format(cost=fmt_cost(cost, complete)))
    if sess.files_touched:
        print(_(" Files:          {count} changed, +{added} / -{removed} lines")
              .format(count=len(sess.files_touched), added=sess.lines_added, removed=sess.lines_removed))
        for f in sess.files_touched[:8]:
            print(f"                 • {f}")
        if len(sess.files_touched) > 8:
            print(_("                 … and {count} more (see them with: ast export {short_id})")
                  .format(count=len(sess.files_touched) - 8, short_id=sess.short_id))
    print(_(" Disk usage:     {size}").format(size=fmt_bytes(session_disk_usage(sess))))
    if sess.tags:
        print(f" Tags:           {' '.join(sess.tags)}")
    if sess.description and sess.description != sess.alias:
        print(_(" Notes:          {text}").format(text=sess.description))
    if sess.first_message:
        print("-" * 64)
        print(_(" First message:\n > {text}").format(text=sess.first_message))
    if sess.last_message and sess.last_message != sess.first_message:
        print(_(" Last message:\n > {text}").format(text=sess.last_message))
    print("-" * 64)
    print(_(" Next steps: ast resume {short_id} · ast export {short_id} · ast handoff {short_id} --to <tool>")
          .format(short_id=sess.short_id))


def _all_sessions_for_reports(include_bots: bool = True) -> List[Session]:
    settings = load_settings()
    return scan_all_sessions(
        filter_bots=(not include_bots) and bool(settings.get("filter_bots", False)),
        include_hidden=True,
        limit=10000,
        tool_filter="all",
    )


def cmd_stats(args: argparse.Namespace) -> None:
    sessions = _all_sessions_for_reports(include_bots=not args.no_bots)
    tool = tool_from_args(args)
    if tool:
        sessions = [s for s in sessions if s.tool == tool]
    for s in sessions:
        if s.tool == "agy":
            ensure_insights(s)
    days = None if args.all else args.days
    stats = compute_stats(sessions, days=days)
    if args.json:
        payload = {k: v for k, v in stats.items() if k != "top"}
        payload["top"] = [{"session_id": s.session_id, "name": s.display_name, "cost": c, "tokens": t} for c, t, s in stats["top"]]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    print(render_stats(stats))


def cmd_grep(args: argparse.Namespace) -> None:
    import re as _re
    sessions = _all_sessions_for_reports(include_bots=True)
    tool = tool_from_args(args)
    if tool:
        sessions = [s for s in sessions if s.tool == tool]
    try:
        results = grep_sessions(sessions, args.query, regex=args.regex, case_sensitive=args.case_sensitive,
                                max_hits_per_session=args.hits)
    except _re.error as e:
        print(_("Error: invalid regular expression: {error}").format(error=e), file=sys.stderr)
        sys.exit(1)
    if not results:
        print(_("Nothing found for '{query}' in {count} sessions.").format(query=args.query, count=len(sessions)))
        return
    results = results[: args.limit]
    for s, hits in results:
        print(f"\n[{s.tool_label}] {s.display_name}  ({s.project_name})  {(s.updated_at or '')[:10]}  id {s.short_id}")
        for h in hits:
            print(f"   {h['role']:>4}: {h['snippet']}")
    print("\n" + _("{count} session(s) with results. Open with: ast resume <id>  ·  details: ast info <id>")
          .format(count=len(results)))


def cmd_export(args: argparse.Namespace) -> None:
    sess = resolve_target(args.target)
    if not sess:
        _not_found(args.target)
    md = export_markdown(sess, include_tools=not args.no_tools)
    if args.output == "-":
        print(md)
        return
    out = Path(args.output).expanduser() if args.output else default_export_path(sess, Path.cwd())
    if out.is_dir():
        out = default_export_path(sess, out)
    out.write_text(md, encoding="utf-8")
    print(_("✓ Session '{name}' exported to {path}").format(name=sess.display_name, path=out))


def cmd_handoff(args: argparse.Namespace) -> None:
    sess = resolve_target(args.target)
    if not sess:
        _not_found(args.target)
    target_tool = args.to
    if target_tool == sess.tool and not args.force:
        print(_("Warning: the session already belongs to {tool}. To resume it use: ast resume {short_id}")
              .format(tool=sess.tool_label, short_id=sess.short_id), file=sys.stderr)
        print(_("       (use --force to generate the context summary anyway)"), file=sys.stderr)
        sys.exit(1)
    if not find_executable(target_tool) and not args.dry_run:
        print(_("Error: '{tool}' not found in PATH. Install it or use --dry-run to only generate the context.")
              .format(tool=target_tool), file=sys.stderr)
        sys.exit(1)
    _run_handoff(sess, target_tool, dry_run=args.dry_run)


def _run_handoff(sess: Session, target_tool: str, dry_run: bool = False) -> None:
    from .launcher import run_in_project
    ctx_path, cmd = prepare_handoff(sess, target_tool)
    print("=" * 64)
    print(_(" Continuing '{name}' ({source}) in {target}")
          .format(name=sess.display_name, source=sess.tool_label, target=target_tool.upper()))
    print(_(" Context:   {path}").format(path=ctx_path))
    print(_(" Directory: {path}").format(path=sess.project_dir))
    print("=" * 64)
    if dry_run:
        print(_("[Dry-run] Command:"), " ".join(f'"{c}"' if " " in c else c for c in cmd))
        return
    sys.exit(run_in_project(cmd, sess.project_dir))


def cmd_prune(args: argparse.Namespace) -> None:
    if not any([args.older_than, args.bots, args.hidden, args.empty]):
        print(_("Error: give at least one criterion: --older-than 90d, --bots, --hidden or --empty."), file=sys.stderr)
        print(_("Example: ast prune --older-than 90d --bots   (shows the preview before deleting anything)"), file=sys.stderr)
        sys.exit(1)
    try:
        age = parse_age(args.older_than) if args.older_than else None
    except ValueError as e:
        print(_("Error: {msg}").format(msg=e), file=sys.stderr)
        sys.exit(1)
    sessions = _all_sessions_for_reports(include_bots=True)
    cands = select_prune_candidates(
        sessions, older_than=age, bots=args.bots, hidden=args.hidden, empty=args.empty,
        tool=tool_from_args(args), workspace=args.workspace, include_saved=args.include_saved,
    )
    if not cands:
        print(_("No session matches the criteria. Nothing to do."))
        return
    sizes = {s.session_id: session_disk_usage(s) for s in cands}
    print(_("{count} session(s) selected — {size} on disk:").format(count=len(cands), size=fmt_bytes(sum(sizes.values()))) + "\n")
    for s in cands[:60]:
        print(f"  [{s.tool_label:<6}] {_ellipsis(s.display_name, 30):<30} {_ellipsis(s.project_name, 18):<18} "
              f"{(s.updated_at or '')[:10]}  {fmt_bytes(sizes[s.session_id]):>9}  {s.short_id}")
    if len(cands) > 60:
        print(_("  … and {count} more").format(count=len(cands) - 60))
    if not args.include_saved:
        print("\n" + _("(Favorites are never included in the cleanup, unless you use --include-saved.)"))
    if args.dry_run:
        print("\n" + _("[Dry-run] Nothing was changed."))
        return
    if not args.yes:
        if not sys.stdin.isatty():
            print("\n" + _("No interactive terminal: confirm with --yes to run."), file=sys.stderr)
            sys.exit(1)
        try:
            ok = input("\n" + _("Move these {count} sessions to the trash (restorable for 30 days)? [y/N]: ")
                       .format(count=len(cands))).strip().lower()
        except (KeyboardInterrupt, EOFError):
            ok = ""
        if ok not in _YES_ANSWERS:
            print(_("Operation cancelled."))
            return
    done, failed = 0, 0
    for s in cands:
        success, msg = delete_session_from_disk(s, permanent=False)
        if success:
            done += 1
        else:
            failed += 1
            print(_("  Error in {short_id}: {msg}").format(short_id=s.short_id, msg=msg), file=sys.stderr)
    failed_s = _(", {count} with errors").format(count=failed) if failed else ""
    print(_("✓ {count} session(s) moved to the trash{failed}. Undo: ast trash restore <id>")
          .format(count=done, failed=failed_s))


def cmd_trash(args: argparse.Namespace) -> None:
    action = args.action or "list"
    if action == "restore":
        if not args.target:
            print(_("Error: give the ID (or its beginning) of the session: ast trash restore <id>"), file=sys.stderr)
            sys.exit(1)
        ok, msg = restore_from_trash(args.target)
        if ok:
            print(f"✓ {msg}")
        else:
            print(_("Error: {msg}").format(msg=msg), file=sys.stderr)
        sys.exit(0 if ok else 1)
    if action == "empty":
        if not args.yes:
            try:
                ok = input(_("Empty the trash? This deletes PERMANENTLY. [y/N]: ")).strip().lower()
            except (KeyboardInterrupt, EOFError):
                ok = ""
            if ok not in _YES_ANSWERS:
                print(_("Operation cancelled."))
                return
        n, freed = empty_trash()
        print(_("✓ Trash emptied: {count} session(s), {size} freed.").format(count=n, size=fmt_bytes(freed)))
        return
    items = list_trash()
    if not items:
        print(_("The trash is empty. (Deleted sessions stay here for 30 days.)"))
        return
    print(_("Trash ({count} sessions, {size}) — items older than 30 days are deleted automatically.")
          .format(count=len(items), size=fmt_bytes(sum(i["size"] for i in items))) + "\n")
    for it in items:
        s = it["session"]
        print(f"  {it['deleted_at'][:16].replace('T', ' ')}  [{s.tool_label:<6}] {_ellipsis(s.display_name, 30):<30} "
              f"{fmt_bytes(it['size']):>9}  {s.short_id}")
    print("\n" + _("Restore: ast trash restore <id>   ·   Empty: ast trash empty"))


def cmd_guide(args: argparse.Namespace) -> None:
    print(quick_start_text())


def cmd_release_notes(args: argparse.Namespace) -> None:
    from .release_notes import RELEASES, get_release, render_text
    if args.all:
        releases = RELEASES
    elif args.version:
        rel = get_release(args.version.lstrip("vV"))
        if not rel:
            print(_("Version '{version}' not found. Available: {versions}")
                  .format(version=args.version, versions=", ".join(r["version"] for r in RELEASES)), file=sys.stderr)
            sys.exit(1)
        releases = [rel]
    else:
        releases = [get_release(__version__) or RELEASES[0]]
    print(render_text(releases))
    if not args.all:
        print("\n" + _("Full history: ast release-notes --all"))


# Old command names (in Portuguese, v1.3.0) are still accepted but do not appear in the help.
# (The old --todas/--versao flags are hidden options of release-notes itself.)
_LEGACY_COMMANDS = {"guia": "guide", "ajuda": "guide", "novidades": "release-notes"}


def _translate_legacy_argv(argv: List[str]) -> List[str]:
    if argv and argv[0] in _LEGACY_COMMANDS:
        return [_LEGACY_COMMANDS[argv[0]]] + argv[1:]
    return argv


def _notify_if_updated(subcommand: Optional[str]) -> None:
    """After an update, notify (once) in the terminal. The TUI shows the release notes by itself."""
    if subcommand in (None, "ui", "release-notes", "changelog"):
        if subcommand in ("release-notes", "changelog"):
            try:
                save_settings({"last_version_seen": __version__})
            except Exception:
                pass  # a read-only settings file must not prevent viewing the notes
        return
    try:
        last = load_settings().get("last_version_seen")
        if last == __version__:
            return
        save_settings({"last_version_seen": __version__})
        if last:  # no previous record = fresh install: nothing to announce
            print(_("ast updated to v{version} — see what's new: ast release-notes").format(version=__version__),
                  file=sys.stderr)
    except Exception:
        pass


class _HelpFormatter(argparse.RawDescriptionHelpFormatter):
    def __init__(self, prog):
        super().__init__(prog, max_help_position=32, width=100)


def _add_tool_flags(p: argparse.ArgumentParser, verb: str, allow_all: bool = False) -> None:
    """Add --tool/--gemini/--claude/--agy. `verb` is the already translated help prefix."""
    choices = TOOL_CHOICES + (["all", "auto"] if allow_all else [])
    p.add_argument("-t", "--tool", choices=choices, help=_("{verb} (gemini, claude or agy).").format(verb=verb))
    p.add_argument("--gemini", action="store_true", help=_("Shortcut for --tool gemini."))
    p.add_argument("--claude", action="store_true", help=_("Shortcut for --tool claude."))
    p.add_argument("--agy", action="store_true", help=_("Shortcut for --tool agy."))


def _example(command: str, comment: str = "") -> str:
    """An example line: the command stays as is, only the comment is translated."""
    return f"{command}# {comment}" if comment else command


def build_parser() -> argparse.ArgumentParser:
    # argparse looks up its module-global `_` (gettext) at call time; routing it to our
    # catalog translates "usage:", "options", "invalid choice", etc.
    argparse._ = _

    main_examples = [
        ("ast", _("visual panel")),
        ("ast list", _("numbered list of sessions")),
        ("ast resume 2", _("resumes session #2 in the right folder")),
        ("ast grep \"timeout\"", _("searches the content of the conversations")),
        ("ast stats", _("tokens and estimated cost for the last 30 days")),
        ("ast handoff 2 --to claude", _("continues session #2 in Claude Code")),
        ("ast release-notes", _("what changed in this version")),
    ]
    parser = argparse.ArgumentParser(
        prog="ast",
        formatter_class=_HelpFormatter,
        description=_(
            "aisessiontool (ast) — gathers the sessions of Gemini CLI, Claude Code and Antigravity (agy)\n"
            "and reopens each conversation in the original project folder.\n\n"
            "Without arguments, opens the visual panel (TUI). First time? Run: ast guide"
        ),
        epilog=(
            _("examples:") + "\n"
            + "".join(f"  {cmd:<29}{desc}\n" for cmd, desc in main_examples)
            + "\n" + _("Help for a command: ast <command> -h")
        ),
    )
    parser.add_argument("-v", "--version", action="version", version=f"aisessiontool v{__version__}",
                        help=_("show program's version number and exit"))
    sub = parser.add_subparsers(dest="subcommand", metavar=_("<command>"), title=_("commands"))

    def add(name, help_text, description, examples, aliases=None):
        return sub.add_parser(
            name, aliases=aliases or [], help=help_text, formatter_class=_HelpFormatter,
            description=description, epilog=_("examples:") + "\n" + "\n".join(f"  {e}" for e in examples),
        )

    # --- Daily use -----------------------------------------------------------
    p = add("guide", _("Quick usage guide (start here)."), _("Shows a quick guide with the most common flows."),
            ["ast guide"])

    p = add("release-notes", _("What changed in this version: new features, improvements and fixes."),
            _("New features, improvements and fixes of the installed version. ast updates itself;\n"
              "use this command to see what arrived."),
            ["ast release-notes", "ast release-notes --all", "ast release-notes --version 1.2.0"],
            aliases=["changelog"])
    p.add_argument("--all", action="store_true", help=_("History of every version."))
    p.add_argument("--version", help=_("Notes of a specific version."))
    # Old names (v1.3.0), accepted in any form (--versao=1.2.0, with changelog etc.), kept out of the help
    p.add_argument("--todas", dest="all", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--versao", dest="version", help=argparse.SUPPRESS)

    p = add("ui", _("Opens the visual panel (the same as running just 'ast')."),
            _("Panel with search, preview and keyboard shortcuts. Press ? inside it to see the shortcuts."),
            ["ast ui", _example("ast ui webapp      ", _("opens already filtering by 'webapp'"))])
    p.add_argument("query", nargs="?", default="", help=_("Initial search filter."))

    p = add("list", _("Lists the sessions (numbered) with model, tokens and cost."),
            _("Lists favorite and recent sessions. The number (#) works with resume, info, export, hide, delete..."),
            ["ast list", _example("ast list webapp            ", _("filters by name, project, tag, model or ID")),
             "ast list --claude --sort cost", "ast list --model opus",
             _example("ast list --hidden          ", _("only the hidden ones")),
             "ast list --json > sessions.json"], aliases=["ls"])
    p.add_argument("filter", nargs="?", default="", help=_("Filter (alias, project, tag, model, ID or text of the 1st message)."))
    p.add_argument("-s", "--saved-only", action="store_true", help=_("Only the favorites."))
    p.add_argument("-a", "--all", action="store_true", help=_("Includes bot/automation sessions."))
    p.add_argument("--hidden", action="store_true", help=_("Lists only the hidden sessions."))
    _add_tool_flags(p, _("Filters by tool"), allow_all=True)
    p.add_argument("-m", "--model", help=_("Filters by model (part of the name, e.g. opus, flash)."))
    p.add_argument("--sort", choices=["date", "tokens", "cost"], default="date", help=_("Sort order (default: date)."))
    p.add_argument("-l", "--limit", type=int, default=50, help=_("Maximum number of sessions (default: 50)."))
    p.add_argument("--json", action="store_true", help=_("JSON output."))

    p = add("resume", _("Resumes a session in the original project folder."),
            _("Enters the project folder and opens the right tool (gemini -r / claude --resume / agy --conversation).\n"
              "Without an argument, opens the visual panel."),
            ["ast resume 3", _example("ast resume PROJ-1234        ", _("by alias")),
             _example("ast resume 3fa2c1           ", _("by the beginning of the ID")),
             _example("ast resume 3 --dry-run      ", _("only shows the command"))], aliases=["r"])
    p.add_argument("target", nargs="?", default="", help=_("Number (#), alias or ID of the session."))
    _add_tool_flags(p, _("Forces the tool used to open it"))
    p.add_argument("--dry-run", action="store_true", help=_("Shows folder and command without running."))
    p.add_argument("-q", "--query", default="", help=_("Initial panel filter (when there is no target)."))

    p = add("info", _("Details of a session: model, tokens, cost, branch, files."),
            _("Shows everything ast knows about the session."), ["ast info 3", "ast info 3fa2c1"])
    p.add_argument("target", help=_("Number (#), alias or ID of the session."))

    p = add("save", _("Adds a session to favorites with alias, tags and notes."),
            _("Without --id, uses the most recent session of the current folder (asks if there are several)."),
            ["ast save \"SSD migration\"", "ast save \"RCA 503\" --tags bug,api --desc \"gateway timeout\"",
             "ast save --id 3 \"new alias\""])
    p.add_argument("alias", nargs="?", default="", help=_("Friendly alias."))
    p.add_argument("--id", dest="id", help=_("Number (#), ID or alias of the session (default: the most recent)."))
    p.add_argument("--dir", dest="dir", help=_("Project folder (if you want to fix it)."))
    p.add_argument("--tags", dest="tags", help=_("Comma-separated tags (e.g. bug,camera)."))
    p.add_argument("--desc", dest="desc", help=_("Free-form notes."))
    _add_tool_flags(p, _("Tool used to resume"))

    # --- Search and reports --------------------------------------------------
    p = add("grep", _("Searches for a text in the content of every conversation."),
            _("Searches your messages and the AI's (not only the first one) and shows the matching excerpt."),
            ["ast grep \"error 503\"", "ast grep -r \"PROJ-\\d+\" --claude", "ast grep timeout --hits 5"], aliases=["search"])
    p.add_argument("query", help=_("Text (or regular expression with -r)."))
    p.add_argument("-r", "--regex", action="store_true", help=_("Interprets the search as a regular expression."))
    p.add_argument("-c", "--case-sensitive", action="store_true", help=_("Case sensitive."))
    p.add_argument("--hits", type=int, default=2, help=_("Excerpts per session (default: 2)."))
    p.add_argument("-l", "--limit", type=int, default=30, help=_("Maximum number of sessions in the result (default: 30)."))
    _add_tool_flags(p, _("Searches only one tool"))

    p = add("stats", _("Usage panel: tokens, estimated cost, models, projects and days."),
            _("Consumption summary. Costs are estimates based on public API prices."),
            ["ast stats", "ast stats --days 7", "ast stats --all --claude", "ast stats --json"])
    p.add_argument("--days", type=int, default=30, help=_("Window in days (default: 30)."))
    p.add_argument("--all", action="store_true", help=_("The whole history."))
    p.add_argument("--no-bots", action="store_true", help=_("Ignores bot/automation sessions."))
    p.add_argument("--json", action="store_true", help=_("JSON output."))
    _add_tool_flags(p, _("Only one tool"))

    p = add("export", _("Exports a session to Markdown."),
            _("Creates a .md with metadata (model, tokens, cost, files) and the full conversation."),
            [_example("ast export 3                 ", _("writes <alias>-<id>.md in the current folder")),
             "ast export 3 -o report.md", "ast export 3 -o - | less", "ast export 3 --no-tools"])
    p.add_argument("target", help=_("Number (#), alias or ID of the session."))
    p.add_argument("-o", "--output", help=_("Output file or folder ('-' to print)."))
    p.add_argument("--no-tools", action="store_true", help=_("Omits the list of tool actions."))

    p = add("handoff", _("Continues a session in ANOTHER tool (e.g. Gemini → Claude)."),
            _("Builds a context summary (goal, changed files, last messages), saves it in\n"
              "~/.aisessiontool/handoff/ and opens the chosen tool in the project folder with that context."),
            ["ast handoff 3 --to claude",
             _example("ast handoff 3 --to gemini --dry-run   ", _("only generates the context file"))],
            aliases=["continue"])
    p.add_argument("target", help=_("Number (#), alias or ID of the session."))
    p.add_argument("--to", required=True, choices=TOOL_CHOICES, help=_("Destination tool."))
    p.add_argument("--dry-run", action="store_true", help=_("Only generates the context and shows the command."))
    p.add_argument("--force", action="store_true", help=_("Allows a destination equal to the source tool."))

    # --- Organization and cleanup --------------------------------------------
    p = add("hide", _("Hides a session (or a whole workspace) without deleting it."),
            _("Hidden sessions disappear from the list; see them with 'ast list --hidden'."),
            ["ast hide 3", "ast hide --workspace gerrit"])
    p.add_argument("target", nargs="?", default="", help=_("Number (#), alias or ID of the session."))
    p.add_argument("-w", "--workspace", help=_("Folder/project name or path to hide."))

    p = add("unhide", _("Shows a hidden session or workspace again."),
            _("Also works for sessions hidden by a workspace rule."),
            ["ast unhide 3fa2c1", "ast unhide --workspace gerrit", "ast unhide --all"])
    p.add_argument("target", nargs="?", default="", help=_("ID or alias of the session."))
    p.add_argument("-w", "--workspace", help=_("Workspace to show again."))
    p.add_argument("-a", "--all", action="store_true", help=_("Shows everything again."))

    p = add("delete", _("Removes a session from favorites or deletes it from disk (via the trash)."),
            _("Without options: only removes it from favorites.\n--purge: moves the history to the trash (restorable for 30 days).\n"
              "--permanent: deletes it permanently."),
            [_example("ast delete 3                 ", _("only removes it from favorites")),
             _example("ast delete 3 --purge         ", _("goes to the trash")),
             _example("ast trash restore 3fa2c1     ", _("undoes it"))], aliases=["rm"])
    p.add_argument("target", help=_("Number (#), alias or ID of the session."))
    p.add_argument("-p", "--purge", action="store_true", help=_("Deletes from disk (goes to the trash)."))
    p.add_argument("--permanent", action="store_true", help=_("Deletes permanently, without the trash."))
    p.add_argument("-f", "--force", action="store_true", help=_("Does not ask for confirmation."))

    p = add("prune", _("Batch cleanup with preview (goes to the trash)."),
            _("Selects sessions that match ALL the given criteria, shows the preview with the disk space\n"
              "used and asks for confirmation. Favorites are never included (unless you use --include-saved)."),
            ["ast prune --older-than 90d", "ast prune --bots --older-than 14d --yes", "ast prune --hidden --dry-run",
             "ast prune --empty --gemini"])
    p.add_argument("--older-than", help=_("Older than (e.g. 90d, 12w, 6m, 1y)."))
    p.add_argument("--bots", action="store_true", help=_("Bot/automation sessions."))
    p.add_argument("--hidden", action="store_true", help=_("Hidden sessions."))
    p.add_argument("--empty", action="store_true", help=_("Sessions with at most 1 message of yours."))
    p.add_argument("-w", "--workspace", help=_("Only this project/folder."))
    p.add_argument("--include-saved", action="store_true", help=_("Includes favorites."))
    p.add_argument("--dry-run", action="store_true", help=_("Only shows the preview."))
    p.add_argument("-y", "--yes", action="store_true", help=_("Does not ask for confirmation."))
    _add_tool_flags(p, _("Only one tool"))

    p = add("trash", _("Trash: lists, restores or empties deleted sessions."),
            _("Deleted sessions stay in the trash for 30 days before being deleted for good."),
            ["ast trash", "ast trash restore 3fa2c1", "ast trash empty"])
    p.add_argument("action", nargs="?", choices=["list", "restore", "empty"], default="list", help=_("Action (default: list)."))
    p.add_argument("target", nargs="?", default="", help=_("ID (or its beginning) to restore."))
    p.add_argument("-y", "--yes", action="store_true", help=_("Does not ask for confirmation when emptying."))

    # --- Configuration -------------------------------------------------------
    p = add("config", _("Shows/changes preferences (default tool, bots, auto-update, language...)."),
            _("Without options, shows the current configuration and the detected tools.") + "\n"
            + _("The interface language can also be chosen per run with the AST_LANG environment variable\n"
                "(e.g. AST_LANG=en ast list), which takes precedence over the saved setting."),
            ["ast config", "ast config --claude", "ast config --bots on", "ast config --channel github",
             "ast config --auto-update off", "ast config --language en", "ast config --language pt-BR"],
            aliases=["cfg"])
    _add_tool_flags(p, _("Sets the default tool"), allow_all=True)
    p.add_argument("--auto", action="store_true", help=_("Automatic mode (shows every tool)."))
    p.add_argument("--all-tools", action="store_true", help=_("Keeps every tool in the list even when setting a default one."))
    p.add_argument("--repo", help=_("Path of the Git clone (GitHub or Gerrit) used by auto-update."))
    p.add_argument("--channel", choices=["gerrit", "github", "auto", "disabled"], help=_("Update channel."))
    p.add_argument("--hide-workspace", help=_("Hides a workspace/folder."))
    p.add_argument("--unhide-workspace", help=_("Shows a workspace/folder again."))
    p.add_argument("--clear-hidden", action="store_true", help=_("Shows every session and workspace again."))
    p.add_argument("--bots", choices=["on", "off"], help=_("on = hides bots/automations; off = shows them."))
    p.add_argument("--auto-update", choices=["on", "off"], help=_("Automatic update on every run."))
    p.add_argument("--add-bot-workspace", help=_("Treats a workspace as a bot."))
    p.add_argument("--language", metavar="{" + ",".join(LANGUAGE_CHOICES) + "}",
                   help=_("Interface language (auto = follows the system). The AST_LANG environment variable overrides it."))

    p = add("update", _("Updates ast now (git) and shows the active channel."),
            _("ast already updates itself on every run; use this to force it and see details."),
            ["ast update", "ast update --channel gerrit"])
    p.add_argument("-c", "--channel", choices=["gerrit", "github", "auto"], help=_("Forces a channel."))

    p = add("install", _("Installs the 'ast' and 'aisessiontool' commands in the PATH."),
            _("Use it from the zip: python3 aisessiontool.zip install"),
            ["python3 aisessiontool.zip install", "python3 aisessiontool.zip install --claude"])
    _add_tool_flags(p, _("Default tool"), allow_all=False)

    add("import-legacy", _("Imports old sessions from ~/.gemini-sessions."), _("Migration from the old format."),
        ["ast import-legacy"])
    return parser


def main() -> None:
    # Immediate feedback so the user knows the command was accepted
    if len(sys.argv) <= 1 or (len(sys.argv) > 1 and sys.argv[1] == "ui"):
        print(_("Loading..."), flush=True)

    # 1. Auto-update on every run: updates the repository (GitHub or Gerrit),
    #    syncs the installed zip and restarts on the latest version.
    first_arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if first_arg not in ("update", "install", "-v", "--version"):
        try:
            if auto_update_on_start():
                reexec_latest()
        except SystemExit:
            raise
        except Exception:
            pass

    try:
        auto_purge_trash()
    except Exception:
        pass

    parser = build_parser()
    args = parser.parse_args(_translate_legacy_argv(sys.argv[1:]))
    _notify_if_updated(args.subcommand)

    # Called without a subcommand: open the UI or the interactive fallback
    if not args.subcommand:
        # Prepare an object compatible with cmd_ui
        args.query = ""
        cmd_ui(args)
        return

    handlers = {
        "ui": cmd_ui, "install": cmd_install, "config": cmd_config, "cfg": cmd_config,
        "list": cmd_list, "ls": cmd_list, "resume": cmd_resume, "r": cmd_resume,
        "save": cmd_save, "hide": cmd_hide, "unhide": cmd_unhide,
        "delete": cmd_delete, "rm": cmd_delete, "import-legacy": cmd_import_legacy, "info": cmd_info,
        "stats": cmd_stats, "grep": cmd_grep, "search": cmd_grep, "export": cmd_export,
        "handoff": cmd_handoff, "continue": cmd_handoff, "prune": cmd_prune, "trash": cmd_trash,
        "guide": cmd_guide,
        "release-notes": cmd_release_notes, "changelog": cmd_release_notes,
    }
    sub = args.subcommand
    if sub == "update":
        sys.exit(run_interactive_update(force_channel=getattr(args, "channel", None)))
    handler = handlers.get(sub)
    if handler:
        handler(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
