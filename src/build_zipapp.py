#!/usr/bin/env python3
"""
Builds the self-contained executable `aisessiontool.zip`.
Bundles every dependency (Textual, Rich, etc.) with the project code into a single
compressed file that runs directly with `python3 aisessiontool.zip` on any operating
system, with no installation or pip.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import zipapp
from pathlib import Path

MIN_PYTHON = "3.9"


def build():
    src_dir = Path(__file__).resolve().parent
    repo_root = src_dir.parent
    output_file = repo_root / "aisessiontool.zip"
    source_pkg = src_dir / "aisessiontool"

    print("==================================================")
    print(" Building portable executable: aisessiontool.zip   ")
    print("==================================================")

    with tempfile.TemporaryDirectory() as tmp_dir_str:
        build_dir = Path(tmp_dir_str) / "bundle"
        build_dir.mkdir(parents=True, exist_ok=True)

        print(f"→ Downloading pure-Python dependencies (Textual, Rich) compatible with Python {MIN_PYTHON}+...")
        cmd = [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--target",
            str(build_dir),
            # Resolve dependencies for the oldest supported Python (e.g. 3.9 on the client's build server),
            # accepting only pure wheels so the zip runs on Linux, macOS and Windows.
            "--python-version",
            MIN_PYTHON,
            "--implementation",
            "py",
            "--platform",
            "any",
            "--only-binary=:all:",
            "textual>=0.40.0",
            "rich>=13.0.0",
            "--no-compile",
            "--quiet",
        ]
        res = subprocess.run(cmd)
        if res.returncode != 0:
            print("Error collecting dependencies with pip.", file=sys.stderr)
            sys.exit(1)

        print("→ Copying aisessiontool source code...")
        shutil.copytree(source_pkg, build_dir / "aisessiontool")

        # Create __main__.py at the bundle root
        main_py = build_dir / "__main__.py"
        main_py.write_text(
            'from aisessiontool.cli import main\n\nif __name__ == "__main__":\n    main()\n',
            encoding="utf-8",
        )

        # Remove unneeded .dist-info files to reduce size
        for p in build_dir.glob("*.dist-info"):
            shutil.rmtree(p, ignore_errors=True)
        for p in build_dir.glob("**/__pycache__"):
            shutil.rmtree(p, ignore_errors=True)

        print("→ Compressing and writing the executable zipapp...")
        if output_file.exists():
            output_file.unlink()

        zipapp.create_archive(
            source=build_dir,
            target=output_file,
            interpreter="/usr/bin/env python3",
            compressed=True,
        )

        output_file.chmod(0o755)

        size_mb = output_file.stat().st_size / (1024 * 1024)
        print(f"✓ Built: {output_file.name} ({size_mb:.2f} MB)")
        print("\nTo run without installing:")
        print("  Linux/macOS : python3 aisessiontool.zip  (or ./aisessiontool.zip)")
        print("  Windows     : python aisessiontool.zip")
        print("==================================================")


if __name__ == "__main__":
    build()
