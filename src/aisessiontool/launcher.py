"""
Cross-platform session launcher for aisessiontool.
Switches to the project's original directory and runs Gemini CLI,
Claude Code or Antigravity (agy) transparently.
"""

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from .config import load_settings
from .i18n import _
from .models import SUPPORTED_TOOLS, TOOL_LABELS, Session, ToolType


def read_git_branch(project_dir: str) -> str:
    """Current branch of a directory (reads .git/HEAD; supports worktrees with a .git file)."""
    if not project_dir:
        return ""
    try:
        git = Path(project_dir) / ".git"
        if git.is_file():
            ref = git.read_text(encoding="utf-8", errors="ignore").strip()
            if ref.startswith("gitdir:"):
                git = Path(project_dir) / ref.split(":", 1)[1].strip()
        head = git / "HEAD"
        if head.is_file():
            content = head.read_text(encoding="utf-8", errors="ignore").strip()
            if content.startswith("ref: refs/heads/"):
                return content[len("ref: refs/heads/"):]
            return content[:8]
    except Exception:
        pass
    return ""


def run_in_project(args: List[str], project_dir: str) -> int:
    """Run an interactive command in the project directory (replaces the process on Unix)."""
    target = project_dir if project_dir and Path(project_dir).is_dir() else str(Path.home())
    os.chdir(target)
    sys.stdout.flush()
    if not is_windows():
        os.execvp(args[0], args)
    exe = args[0].lower()
    if exe.endswith(".ps1"):
        args = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", *args]
    return subprocess.run(args, cwd=target, shell=exe.endswith((".cmd", ".bat"))).returncode


def build_resume_args(tool: str, session_id: str) -> List[str]:
    """Arguments (without the resolved executable) to resume a session in each tool."""
    t = (tool or "gemini").lower()
    if t == "agy":
        return ["agy", "--conversation", session_id]
    if t == "claude":
        return ["claude", "--resume", session_id]
    return ["gemini", "-r", session_id]


def resume_command_preview(tool: str, session_id: str) -> str:
    return " ".join(build_resume_args(tool, session_id))


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def find_executable(name: str) -> Optional[str]:
    """Find the executable in PATH, considering each system's specific extensions."""
    if not name:
        return None

    # If it is already an explicit existing path
    cand_direct = Path(name)
    if cand_direct.is_file() and (is_windows() or os.access(cand_direct, os.X_OK)):
        return str(cand_direct)

    # 1. Direct lookup via shutil.which
    found = shutil.which(name)
    if found:
        return found

    # 2. On Windows, try common executable extensions and default directories
    if is_windows():
        for ext in [".exe", ".cmd", ".bat", ".ps1"]:
            candidate = shutil.which(f"{name}{ext}")
            if candidate:
                return candidate

        home = Path.home()
        appdata = os.environ.get("APPDATA", "")
        localappdata = os.environ.get("LOCALAPPDATA", "")
        userprofile = os.environ.get("USERPROFILE", str(home))

        extra_paths: List[Path] = []
        if userprofile:
            up = Path(userprofile)
            extra_paths.extend([
                up / ".local" / "bin",
                up / ".gemini" / "antigravity-cli" / "bin",
                up / ".claude" / "local",
                up / "AppData" / "Roaming" / "npm",
                up / "AppData" / "Local" / "Programs" / "Antigravity" / "bin",
                up / "AppData" / "Local" / "Antigravity" / "bin",
            ])
        if appdata:
            extra_paths.append(Path(appdata) / "npm")
        if localappdata:
            la = Path(localappdata)
            extra_paths.extend([
                la / "Programs" / "Antigravity" / "bin",
                la / "Antigravity" / "bin",
                la / "Programs",
            ])

        for p in extra_paths:
            for ext in [".exe", ".cmd", ".bat", ".ps1"]:
                cand = p / f"{name}{ext}"
                if cand.is_file():
                    return str(cand)

    # 3. On Unix/Linux/macOS, check common binary, homebrew and nvm paths
    else:
        home = Path.home()
        common_unix_dirs = [
            home / ".local" / "bin",
            home / "bin",
            Path("/opt/homebrew/bin"),
            Path("/usr/local/bin"),
            Path("/usr/bin"),
            Path("/bin"),
            home / "Library" / "Application Support" / "Antigravity" / "bin",
            home / ".gemini" / "antigravity-cli" / "bin",
            home / ".claude" / "local",
            home / ".npm-global" / "bin",
            home / "google-cloud-sdk" / "bin",
            home / ".nvm" / "versions" / "node",
        ]
        for cdir in common_unix_dirs:
            cand = cdir / name
            if cand.is_file() and os.access(cand, os.X_OK):
                return str(cand)
            # Scan nvm sub-versions if applicable
            if "nvm" in str(cdir) and cdir.is_dir():
                for node_bin in cdir.glob("*/bin/" + name):
                    if node_bin.is_file() and os.access(node_bin, os.X_OK):
                        return str(node_bin)

    return None


def resolve_effective_tool(
    session: Optional[Session] = None, override_tool: Optional[str] = None
) -> ToolType:
    """
    Resolve which tool ('agy', 'gemini' or 'claude') to use, considering:
    1. override_tool passed via flag (--agy / --gemini)
    2. session.tool of the selected session
    3. default_tool saved in ~/.aisessiontool/settings.json
    4. Automatic detection of which binary is installed on the system
    """
    if override_tool:
        t = ToolType.from_str(override_tool)
        if t != ToolType.AUTO:
            return t

    if session and session.tool:
        t = ToolType.from_str(session.tool)
        if t != ToolType.AUTO:
            return t

    settings = load_settings()
    pref = ToolType.from_str(settings.get("default_tool"))
    if pref != ToolType.AUTO:
        return pref

    # In AUTO mode, use the only installed tool (or Gemini by default)
    installed = [t for t in SUPPORTED_TOOLS if find_executable(t) is not None]
    if len(installed) == 1:
        return ToolType.from_str(installed[0])
    return ToolType.GEMINI


def get_command_for_session(
    session: Session, override_tool: Optional[str] = None
) -> Tuple[List[str], str]:
    """
    Build the command and argument list to resume the session.
    Returns (args, tool_name).
    """
    tool_name = resolve_effective_tool(session, override_tool).value
    args = build_resume_args(tool_name, session.session_id)
    args[0] = find_executable(args[0]) or args[0]
    return args, tool_name


def launch_session(
    session: Session,
    override_tool: Optional[str] = None,
    dry_run: bool = False,
) -> int:
    """
    Run the session in the right context directory.
    On Unix, uses os.execvp to cleanly replace the process.
    On Windows, uses subprocess.run, keeping the terminal interactive.
    """
    cmd, tool_name = get_command_for_session(session, override_tool)

    orig_tool = (session.tool or "gemini").lower()
    if tool_name != orig_tool and orig_tool in TOOL_LABELS:
        print(
            _(
                "Warning: this session was created by {orig_tool}, but it will be opened with "
                "{tool}. Each tool uses its own history format; if it does not open, run it "
                "without forcing the tool."
            ).format(orig_tool=TOOL_LABELS[orig_tool], tool=TOOL_LABELS.get(tool_name, tool_name.upper())),
            file=sys.stderr,
        )

    # Validate and resolve the target directory
    target_dir = Path(session.project_dir).expanduser() if session.project_dir else None

    # If the object has no directory, try to infer it from chat_file_path
    if not target_dir and session.chat_file_path:
        try:
            from .scanner import get_projects_map
            fpath = Path(session.chat_file_path)
            slug = fpath.parent.parent.name
            _unused, slug_to_path = get_projects_map()
            if slug in slug_to_path:
                target_dir = Path(slug_to_path[slug])
        except Exception:
            pass

    if not target_dir:
        target_dir = Path.home()

    # If the project's original directory was deleted or no longer exists,
    # recreate it automatically. Gemini CLI requires the process to run in the
    # original folder mapped in projects.json to load the project's sessions!
    if not target_dir.is_dir():
        try:
            if not target_dir.parent.is_dir():
                raise FileNotFoundError(
                    _("parent folder '{path}' does not exist either").format(path=target_dir.parent)
                )
            target_dir.mkdir(exist_ok=True)
            print(
                _("Note: The project directory '{path}' was recreated to preserve the session scope.").format(
                    path=target_dir
                ),
                file=sys.stderr,
            )
        except Exception as err:
            print(
                _("Warning: Could not recreate '{path}': {error}").format(path=target_dir, error=err),
                file=sys.stderr,
            )
            print(_("Falling back to '{path}'").format(path=Path.home()), file=sys.stderr)
            target_dir = Path.home()

    target_dir_str = str(target_dir.resolve())

    # Code context warning: did the session run on another git branch?
    if session.git_branch:
        current_branch = read_git_branch(target_dir_str)
        if current_branch and current_branch != session.git_branch:
            print(
                _(
                    "Warning: this session was made on branch '{branch}', but the project is "
                    "on '{current}'. If you need the same code: git checkout {branch}"
                ).format(branch=session.git_branch, current=current_branch),
                file=sys.stderr,
            )

    # Check that the executable is available
    bin_name = cmd[0]
    resolved_bin = find_executable(bin_name)
    if not resolved_bin:
        print(
            _("Error: Executable '{name}' not found in PATH.").format(name=bin_name),
            file=sys.stderr,
        )
        print(
            _("Please check the installation of '{tool}' on the system.").format(tool=tool_name),
            file=sys.stderr,
        )
        return 1

    cmd[0] = resolved_bin

    if dry_run:
        print(_("[Dry-run] Directory: {path}").format(path=target_dir_str))
        print(_("[Dry-run] Command: {command}").format(command=" ".join(cmd)))
        return 0

    print("=" * 60)
    print(_(" Resuming Session with {tool}").format(tool=tool_name.upper()))
    print(f" ID:        {session.session_id}")
    if session.alias:
        print(f" Alias:     {session.alias}")
    print(_(" Directory: {path}").format(path=target_dir_str))
    print("=" * 60)
    sys.stdout.flush()

    try:
        os.chdir(target_dir_str)
    except Exception as e:
        print(
            _("Failed to enter directory {path}: {error}").format(path=target_dir_str, error=e),
            file=sys.stderr,
        )
        return 1

    # Unix execution (replaces the process to hand over full TTY control)
    if not is_windows():
        try:
            os.execvp(cmd[0], cmd)
        except Exception as e:
            print(
                _("os.execvp failed: {error}. Trying fallback via subprocess...").format(error=e),
                file=sys.stderr,
            )
            res = subprocess.run(cmd, cwd=target_dir_str)
            return res.returncode
    else:
        # Windows execution (compatible with PowerShell and CMD)
        try:
            exe_lower = cmd[0].lower()
            if exe_lower.endswith(".ps1"):
                ps_cmd = [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    cmd[0],
                    *cmd[1:],
                ]
                res = subprocess.run(ps_cmd, cwd=target_dir_str, shell=False)
            elif exe_lower.endswith((".cmd", ".bat")):
                res = subprocess.run(cmd, cwd=target_dir_str, shell=True)
            else:
                res = subprocess.run(cmd, cwd=target_dir_str, shell=False)
            return res.returncode
        except Exception as e:
            print(_("Error running on Windows: {error}").format(error=e), file=sys.stderr)
            return 1
