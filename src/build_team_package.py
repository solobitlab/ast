#!/usr/bin/env python3
"""
Builds a team install package: dist/<remote>/ast-installer-v<version>.zip

Contents (folder ast-installer/):
  repo/                                       -> clone of <remote>/<branch> (origin = --url)
  install.sh / install.ps1 / install.cmd      -> copy repo/ to ~/.aisessiontool/repo,
                                                 install 'ast' and turn on auto-update
  README.md                                   -> short instructions (Portuguese, for the team)
  settings-defaults.json  (optional, --defaults) -> settings applied on install (only unset keys)
  install.env             (optional, --env)      -> sourced by install.sh (e.g. AST_PAYLOAD_DIR)

Once installed, every 'ast' run does a 'git fetch' from origin and switches to the latest
version of the branch — nothing needs to be cloned during installation.
Environment-specific values (URLs, defaults) come from the arguments and local files,
never from this repository.

Usage (from the repository root):
  python3 src/build_team_package.py                                   # gerrit/master
  python3 src/build_team_package.py --remote github --url https://github.com/<org>/<repo>.git
Requires an up-to-date <remote>/<branch> (git fetch <remote>).
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEAM = ROOT / "src" / "team"
FOLDER = "ast-installer"
DEFAULT_BRANCH = {"gerrit": "master", "github": "main"}


def git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True).stdout.strip()


def version_at(ref: str) -> str:
    text = git("show", f"{ref}:src/aisessiontool/__init__.py")
    m = re.search(r'__version__\s*=\s*["\']([^"\']+)', text)
    return m.group(1) if m else "dev"


def add_file(zf: zipfile.ZipFile, src: Path, name: str, crlf: bool = False) -> None:
    data = src.read_bytes()
    if crlf:
        data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    info = zipfile.ZipInfo(f"{FOLDER}/{name}", date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    mode = 0o755 if os.access(src, os.X_OK) or name.endswith(".sh") else 0o644
    info.external_attr = (mode | 0o100000) << 16
    zf.writestr(info, data)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the team install package.")
    ap.add_argument("--remote", default="gerrit", help="Local git remote to package (default: gerrit).")
    ap.add_argument("--branch", help="Branch to package (default: master for gerrit, main otherwise).")
    ap.add_argument("--url", help="Origin URL in the packaged clone (default: the remote's configured URL).")
    ap.add_argument("--defaults", type=Path, help="JSON with settings applied on install (only unset keys).")
    ap.add_argument("--env", type=Path, help="Shell file sourced by install.sh (Linux/macOS).")
    args = ap.parse_args()

    branch = args.branch or DEFAULT_BRANCH.get(args.remote, "main")
    ref = f"{args.remote}/{branch}"
    try:
        sha = git("rev-parse", "--verify", ref)
    except subprocess.CalledProcessError:
        print(f"Error: branch {ref} not found. Run: git fetch {args.remote}", file=sys.stderr)
        return 1
    url = args.url or git("config", "--get", f"remote.{args.remote}.url")
    ver = version_at(ref)
    print(f"Packaging {ref} = {git('log', '-1', '--format=%h %s', ref)}")

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "clone", "-q", "--no-local", "--no-checkout", str(ROOT), str(repo)], check=True)
        git("fetch", "-q", str(ROOT), f"+{sha}:refs/remotes/origin/{branch}", cwd=repo)
        git("checkout", "-q", "-B", branch, sha, cwd=repo)
        git("branch", "-q", f"--set-upstream-to=origin/{branch}", branch, cwd=repo)
        # Only the packaged branch: drop the other branches brought by the local clone
        for r in git("for-each-ref", "--format=%(refname)", "refs/remotes/origin", cwd=repo).splitlines():
            if r != f"refs/remotes/origin/{branch}":
                git("update-ref", "--no-deref", "-d", r, cwd=repo)
        for t in git("tag", "-l", cwd=repo).splitlines():
            git("tag", "-d", t, cwd=repo)
        git("remote", "set-url", "origin", url, cwd=repo)
        git("remote", "set-head", "origin", branch, cwd=repo)
        git("reflog", "expire", "--expire=now", "--all", cwd=repo)
        git("gc", "-q", "--prune=now", cwd=repo)
        # No trace of the machine that built the package (FETCH_HEAD keeps the local source path)
        for leftover in ("FETCH_HEAD", "ORIG_HEAD", "logs"):
            target = repo / ".git" / leftover
            if target.is_dir():
                shutil.rmtree(target, ignore_errors=True)
            elif target.exists():
                target.unlink()
        shutil.rmtree(repo / ".git" / "hooks", ignore_errors=True)
        (repo / ".git" / "hooks").mkdir()

        out_dir = ROOT / "dist" / args.remote
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"ast-installer-v{ver}.zip"
        with zipfile.ZipFile(out, "w") as zf:
            add_file(zf, TEAM / "README.md", "README.md")
            add_file(zf, TEAM / "install.sh", "install.sh")
            add_file(zf, TEAM / "install.ps1", "install.ps1", crlf=True)
            add_file(zf, TEAM / "install.cmd", "install.cmd", crlf=True)
            if args.defaults:
                add_file(zf, args.defaults, "settings-defaults.json")
            if args.env:
                add_file(zf, args.env, "install.env")
            for path in sorted(repo.rglob("*")):
                if path.is_file() and not path.is_symlink():
                    add_file(zf, path, "repo/" + path.relative_to(repo).as_posix())
    print(f"Package built: {out} ({out.stat().st_size / 1024 / 1024:.1f} MB) — {ref} version {ver}, origin {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
