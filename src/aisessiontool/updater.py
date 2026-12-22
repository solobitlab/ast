"""
Auto-update for aisessiontool, run on every start.

Flow (Linux, macOS and Windows):
  1. Find the distribution Git repository (GitHub or Gerrit).
  2. Quick `git fetch` (with a timeout) of the right channel and fast-forward of the repository.
  3. Copy the repository's `aisessiontool.zip` over the zip being run
     (e.g. ~/.local/bin/ast or %USERPROFILE%\\.local\\bin\\ast.zip).
  4. If the running code changed, restart the process on the new version.

Channels (same code in both repositories):
  - GITHUB: GitHub distribution, branch 'main'.
  - GERRIT: Gerrit distribution, branch 'master'. GitHub is never queried.
In 'auto' mode, the channel comes from the current branch's upstream (main -> github/main,
master -> gerrit/master or origin/master), falling back to the remote URLs.
Offline or no access: fails silently, without blocking the user.
"""

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .config import get_config_dir, load_settings, save_settings
from .i18n import _

CHANNEL_BRANCH = {"gerrit": "master", "github": "main"}
ZIP_NAME = "aisessiontool.zip"
RELOAD_ENV = "_AST_RELOADED"
NO_UPDATE_ENV = "AST_NO_UPDATE"


def is_windows() -> bool:
    return platform.system().lower() == "windows"


def get_clean_git_env() -> Dict[str, str]:
    """Environment for non-interactive Git commands (never asks for a password or hangs waiting for input)."""
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"        # Git Credential Manager: never open a sign-in window
    if not env.get("GIT_SSH_COMMAND"):
        env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes -o ConnectTimeout=5"
    for k in list(env.keys()):
        if k.startswith("GIT_CONFIG_") or k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
            env.pop(k, None)
    return env


def _git(repo_dir: Path, *args: str, timeout: float = 15.0) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo_dir),
        capture_output=True,
        text=True,
        timeout=timeout,
        env=get_clean_git_env(),
        stdin=subprocess.DEVNULL,
    )


def is_git_available() -> bool:
    return shutil.which("git") is not None


def is_ast_repo(path: Path) -> bool:
    """Check whether `path` is a Git clone of aisessiontool (GitHub or Gerrit)."""
    try:
        return (path / ".git").exists() and (path / "src" / "aisessiontool").is_dir()
    except Exception:
        return False


def find_git_repo_root() -> Optional[Path]:
    """Find the aisessiontool distribution Git repository."""
    settings = load_settings()
    explicit = [os.environ.get("AST_REPO", ""), str(settings.get("repo_path") or "")]
    for raw in explicit:
        if raw:
            cand = Path(raw).expanduser()
            if is_ast_repo(cand):
                return cand.resolve()

    home = Path.home()
    candidates: List[Path] = []
    # Running from source (src/aisessiontool/updater.py) or from the zip at the repo root
    try:
        here = Path(__file__).resolve()
        candidates.extend([here.parents[2], here.parents[1]])
    except Exception:
        pass
    candidates.extend([
        get_config_dir() / "repo",
        home / "aisessiontool",
    ])

    for cand in candidates:
        if is_ast_repo(cand):
            resolved = cand.resolve()
            if str(resolved) != str(settings.get("repo_path") or ""):
                save_settings({"repo_path": str(resolved)})
            return resolved
    return None


def _remote_urls(repo_dir: Path) -> Dict[str, str]:
    urls: Dict[str, str] = {}
    try:
        out = _git(repo_dir, "remote", "-v", timeout=5).stdout
    except Exception:
        return urls
    for line in out.strip().splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] not in urls:
            urls[parts[0]] = parts[1]
    return urls


def _channel_of_remote(name: str, url: str) -> str:
    u = url.lower()
    host = u.split("://", 1)[-1].split("@")[-1].split("/")[0]
    if "gerrit" in name.lower() or host.startswith("gerrit") or ":29418" in host:
        return "gerrit"
    if "github.com" in u or name.lower() == "github":
        return "github"
    return "auto"


def _pick_remote(remote_urls: Dict[str, str], channel: str) -> str:
    for name, url in remote_urls.items():
        if _channel_of_remote(name, url) == channel:
            return name
    if "origin" in remote_urls:
        return "origin"
    return next(iter(remote_urls), "")


def get_current_branch(repo_dir: Path) -> str:
    try:
        return _git(repo_dir, "rev-parse", "--abbrev-ref", "HEAD", timeout=5).stdout.strip()
    except Exception:
        return ""


def get_update_channel(repo_dir: Path, force_channel: Optional[str] = None) -> Tuple[str, str, str]:
    """
    Determine the update (channel, remote, branch).

    1. force_channel or settings['update_channel'] ('gerrit', 'github' or 'disabled').
    2. 'auto': upstream of the current branch when it is main/master
       (in the development repository: main -> github/main, master -> gerrit/master).
    3. Fallback: any Gerrit remote (named gerrit, gerrit* host or port 29418) => GERRIT/master;
       otherwise GITHUB/main.
    """
    settings = load_settings()
    configured = (force_channel or settings.get("update_channel") or "auto").strip().lower()
    if configured == "disabled":
        return ("disabled", "", "")

    remote_urls = _remote_urls(repo_dir)
    if not remote_urls:
        return ("auto", "", "")

    if configured in CHANNEL_BRANCH:
        return (configured, _pick_remote(remote_urls, configured), CHANNEL_BRANCH[configured])

    try:
        upstream = _git(
            repo_dir, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", timeout=5
        ).stdout.strip()
    except Exception:
        upstream = ""
    if "/" in upstream:
        remote, branch = upstream.split("/", 1)
        if remote in remote_urls and branch in ("main", "master"):
            channel = _channel_of_remote(remote, remote_urls[remote])
            if channel == "auto":
                channel = "gerrit" if branch == "master" else "github"
            return (channel, remote, branch)

    if any(_channel_of_remote(n, u) == "gerrit" for n, u in remote_urls.items()):
        return ("gerrit", _pick_remote(remote_urls, "gerrit"), "master")
    return ("github", _pick_remote(remote_urls, "github"), "main")


def check_for_git_updates(
    repo_dir: Path,
    timeout_sec: float = 4.0,
    force_channel: Optional[str] = None,
) -> Tuple[bool, str]:
    """Fetch only the active channel and report whether there are new commits. Returns (has_update, message)."""
    has_updates, msg, _timed_out = _check_updates(repo_dir, timeout_sec, force_channel)
    return has_updates, msg


def _check_updates(
    repo_dir: Path,
    timeout_sec: float = 4.0,
    force_channel: Optional[str] = None,
) -> Tuple[bool, str, bool]:
    """
    Like `check_for_git_updates`, but also reports whether the fetch timed out
    (slow network), as opposed to an immediate failure (offline, no access/authentication).
    """
    if not is_git_available():
        return False, _("Git not available on the system."), False

    channel, remote, branch = get_update_channel(repo_dir, force_channel=force_channel)
    if channel == "disabled" or not remote:
        return False, _("Update channel disabled or no Git remote configured."), False

    try:
        timed_out = failed = False
        try:
            res = _git(repo_dir, "fetch", "--quiet", remote, branch, timeout=timeout_sec)
            failed = res.returncode != 0
        except subprocess.TimeoutExpired:
            timed_out = True
        # Even offline, an earlier fetch (e.g. in the background) may already have brought the new version.
        behind = _commits_behind(repo_dir, remote, branch)
        if behind > 0:
            return True, _("{count} new update(s) on channel {channel} ({branch}).").format(
                count=behind, channel=channel.upper(), branch=branch
            ), timed_out
        if timed_out:
            return False, _("Channel {channel} server ({remote}) did not respond within {seconds}s.").format(
                channel=channel.upper(), remote=remote, seconds=f"{timeout_sec:g}"
            ), True
        if failed:
            return False, _("Channel {channel} server ({remote}) unavailable (offline mode or no access).").format(
                channel=channel.upper(), remote=remote
            ), False
        return False, _("Already on the latest version of channel {channel} ({branch}).").format(
            channel=channel.upper(), branch=branch
        ), False
    except Exception as e:
        return False, _("Error checking for updates: {error}").format(error=e), False


def _commits_behind(repo_dir: Path, remote: str, branch: str) -> int:
    curr = get_current_branch(repo_dir)
    local_ref = "HEAD"
    if curr != branch:
        has_local = _git(repo_dir, "rev-parse", "--verify", f"refs/heads/{branch}", timeout=5)
        if has_local.returncode == 0:
            local_ref = branch
    out = _git(repo_dir, "rev-list", "--count", f"{local_ref}..{remote}/{branch}", timeout=5).stdout.strip()
    return int(out) if out.isdigit() else 0


BACKGROUND_FETCH_MIN_INTERVAL = 600  # seconds between background fetches


def start_background_fetch(repo_dir: Path, remote: str, branch: str) -> bool:
    """
    Start a `git fetch` detached from the current process (does not slow ast down). The downloaded
    version is applied on the next run. Avoids piling up fetches: at most one every 10 minutes.
    """
    try:
        stamp = get_config_dir() / "background_fetch.stamp"
        if stamp.exists() and time.time() - stamp.stat().st_mtime < BACKGROUND_FETCH_MIN_INTERVAL:
            return False
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(str(time.time()), encoding="utf-8")
        env = get_clean_git_env()
        env.setdefault("GIT_TERMINAL_PROMPT", "0")
        kwargs = dict(cwd=str(repo_dir), env=env, stdin=subprocess.DEVNULL,
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if is_windows():
            # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
            kwargs["creationflags"] = 0x00000008 | 0x00000200 | 0x08000000
        else:
            kwargs["start_new_session"] = True
        subprocess.Popen(["git", "fetch", "--quiet", remote, branch], **kwargs)
        return True
    except Exception:
        return False


def perform_git_update(repo_dir: Path, force_channel: Optional[str] = None) -> Tuple[bool, str]:
    """
    Fast-forward to `<remote>/<branch>` already downloaded by the fetch (no new network round trip).
    Never discards local work: requires a clean tree and the channel branch checked out.
    The managed clone in ~/.aisessiontool/repo is always aligned with the remote.
    """
    if not is_git_available():
        return False, _("Git not found.")

    channel, remote, branch = get_update_channel(repo_dir, force_channel=force_channel)
    if channel == "disabled" or not remote:
        return False, _("Update channel disabled.")

    try:
        # Never update to a branch that does not contain ast (e.g. Gerrit's empty 'main'
        # when an old install saved the GitHub channel).
        target = f"{remote}/{branch}"
        for required in ("aisessiontool.zip", "src/aisessiontool/__init__.py"):
            if _git(repo_dir, "cat-file", "-e", f"{target}:{required}", timeout=5).returncode != 0:
                return False, _(
                    "Branch {target} does not contain aisessiontool; update skipped. "
                    "Check the channel with 'ast update' or go back to automatic: ast config --channel auto"
                ).format(target=target)

        managed = repo_dir.resolve() == (get_config_dir() / "repo").resolve()
        if managed:
            res = _git(repo_dir, "reset", "--hard", f"{remote}/{branch}")
            if res.returncode == 0:
                return True, _("Managed clone updated via channel {channel} ({branch}).").format(
                    channel=channel.upper(), branch=branch
                )
            return False, _("Failed to update managed clone: {error}").format(error=res.stderr.strip())

        status = _git(repo_dir, "status", "--porcelain", "--untracked-files=no")
        if status.stdout.strip():
            return False, _("Local changes in the repository. Commit or stash before updating.")

        curr = get_current_branch(repo_dir)
        if curr != branch:
            return False, _(
                "You are on branch '{current}', but the active channel is {channel} ({branch}).\n"
                "Switch to '{branch}' ('git checkout {branch}') before updating."
            ).format(current=curr, channel=channel.upper(), branch=branch)

        res = _git(repo_dir, "merge", "--ff-only", "--quiet", f"{remote}/{branch}")
        if res.returncode == 0:
            return True, _("aisessiontool updated via channel {channel} ({branch}).").format(
                channel=channel.upper(), branch=branch
            )
        return False, _("Fast-forward failed: {error}").format(error=res.stderr.strip())
    except Exception as e:
        return False, _("Error during update: {error}").format(error=e)


# ---------------------------------------------------------------------------
# Syncing the installed executable (.zip)
# ---------------------------------------------------------------------------

def running_zip_path() -> Optional[Path]:
    """Path of the running zipapp (e.g. ~/.local/bin/ast), or None when running from source."""
    for parent in Path(__file__).parents:
        try:
            if parent.is_file():
                return parent if zipfile.is_zipfile(parent) else None
        except Exception:
            return None
    return None


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _installed_zip_targets() -> List[Path]:
    """Installed zips that must follow the repository zip."""
    targets: List[Path] = []
    rz = running_zip_path()
    if rz:
        targets.append(rz)
    home = Path.home()
    for cand in (
        home / ".local" / "bin" / "ast",
        home / ".local" / "bin" / "ast.zip",
        home / ".local" / "bin" / "aisessiontool",
    ):
        try:
            if cand.is_file() and not cand.is_symlink() and zipfile.is_zipfile(cand):
                targets.append(cand)
        except Exception:
            continue
    unique: List[Path] = []
    seen = set()
    for t in targets:
        key = os.path.normcase(str(t.resolve()))
        if key not in seen:
            seen.add(key)
            unique.append(t)
    return unique


def _atomic_copy(src: Path, dst: Path) -> None:
    tmp = dst.with_name(dst.name + ".ast-new")
    shutil.copyfile(src, tmp)
    if not is_windows():
        tmp.chmod(0o755)
    os.replace(tmp, dst)


def sync_installed_zips(repo_dir: Path) -> List[Path]:
    """Copy the repository aisessiontool.zip over the installed zips that differ."""
    src = repo_dir / ZIP_NAME
    if not src.is_file() or not zipfile.is_zipfile(src):
        return []
    try:
        src_hash = _sha256(src)
    except Exception:
        return []
    updated: List[Path] = []
    for target in _installed_zip_targets():
        try:
            if target.resolve() == src.resolve():
                continue
            if _sha256(target) == src_hash:
                continue
            _atomic_copy(src, target)
            updated.append(target)
        except Exception:
            continue  # e.g. file locked on Windows; try again on the next run
    return updated


def _running_from_repo_source(repo_dir: Path) -> bool:
    try:
        Path(__file__).resolve().relative_to((repo_dir / "src").resolve())
        return True
    except Exception:
        return False


def auto_update_on_start(timeout_sec: Optional[float] = None, verbose: bool = False) -> bool:
    """
    Routine run on every start. Returns True when the running code was updated
    and the process must be restarted (see `reexec_latest`).
    """
    if os.environ.get(RELOAD_ENV) or os.environ.get(NO_UPDATE_ENV):
        return False
    try:
        settings = load_settings()
        if not settings.get("auto_update", True):
            return False
        repo_dir = find_git_repo_root()
        if not repo_dir:
            return False

        timeout = float(timeout_sec or settings.get("update_timeout_sec", 4.0) or 4.0)
        pulled = False
        if is_git_available():
            channel, _remote, branch = get_update_channel(repo_dir)
            if channel != "disabled" and get_current_branch(repo_dir) == branch:
                has_updates, _msg, timed_out = _check_updates(repo_dir, timeout_sec=timeout)
                if not has_updates and timed_out:
                    # Only on a slow network (timed out): download in the background and the next run
                    # applies the new version. Immediate failures (offline/no access) trigger nothing.
                    start_background_fetch(repo_dir, _remote, branch)
                if has_updates:
                    pulled, msg = perform_git_update(repo_dir)
                    if verbose or pulled:
                        print(f"ast: {msg}", file=sys.stderr)
        save_settings({"last_update_check": time.time()})

        updated = sync_installed_zips(repo_dir)
        rz = running_zip_path()
        if rz and any(os.path.normcase(str(u.resolve())) == os.path.normcase(str(rz.resolve())) for u in updated):
            print(_("ast: new version installed, restarting..."), file=sys.stderr)
            return True
        if pulled and not rz and _running_from_repo_source(repo_dir):
            return True
        return False
    except Exception:
        return False


def reexec_latest() -> None:
    """Restart the current process to load the newly installed version."""
    os.environ[RELOAD_ENV] = "1"
    rz = running_zip_path()
    if rz:
        argv = [sys.executable, str(rz)] + sys.argv[1:]
    else:
        argv = [sys.executable, "-m", "aisessiontool"] + sys.argv[1:]
    sys.stdout.flush()
    sys.stderr.flush()
    if is_windows():
        # os.execv on Windows does not really replace the process (it breaks the console):
        # run as a child and propagate the exit code.
        sys.exit(subprocess.call(argv))
    os.execv(sys.executable, argv)


def sync_repo_before_exec(timeout_sec: float = 4.0) -> bool:
    """Backward compatibility: same as auto_update_on_start."""
    return auto_update_on_start(timeout_sec=timeout_sec)


def trigger_background_auto_update() -> None:
    """Obsolete: the update now runs synchronously and quickly on start."""
    return None


def run_interactive_update(force_channel: Optional[str] = None) -> int:
    """Manual 'ast update' command."""
    print("=" * 60)
    print(_(" Checking for aisessiontool updates..."))
    print("=" * 60)

    repo_dir = find_git_repo_root()
    if not repo_dir:
        print(_("Warning: aisessiontool Git repository not found on this machine."))
        print(_("Clone the repository (GitHub or Gerrit) and run the installer, or set the path:"))
        print(_("  ast config --repo /path/to/clone"))
        return 1

    channel, remote, branch = get_update_channel(repo_dir, force_channel=force_channel)
    print(_("Repository:     {path}").format(path=repo_dir))
    print(_("Update channel: {channel} (remote: {remote}, branch: {branch})").format(
        channel=channel.upper(), remote=remote or "-", branch=branch or "-"
    ))
    print(_("→ Querying remote server (fetch)..."))
    has_updates, msg = check_for_git_updates(repo_dir, timeout_sec=20.0, force_channel=force_channel)

    rc = 0
    if has_updates:
        print(f"→ {msg}")
        success, update_msg = perform_git_update(repo_dir, force_channel=force_channel)
        if success:
            print(f"✓ {update_msg}")
        else:
            print(_("Error: {message}").format(message=update_msg), file=sys.stderr)
            rc = 1
    else:
        print(f"✓ {msg}")

    updated = sync_installed_zips(repo_dir)
    for u in updated:
        print(_("✓ Executable updated: {path}").format(path=u))
    save_settings({"last_update_check": time.time()})
    return rc
