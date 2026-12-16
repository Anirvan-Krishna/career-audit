"""Install the career-audit skill. Run it again to update.

  python install.py --tool claude|codex|cursor [--project FOLDER] [--uninstall]

Without --project the skill is available in every folder for your user account.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

NAME = "career-audit"
SOURCE = Path(__file__).resolve().parent / "skills" / NAME
FOLDERS = {"claude": ".claude/skills", "codex": ".agents/skills", "cursor": ".cursor/skills"}
START = {"claude": "/career-audit", "codex": "$career-audit", "cursor": "/career-audit"}


def target(tool, project=None, home=None):
    return (Path(project).resolve() if project else Path(home or Path.home())) / FOLDERS[tool] / NAME


def ours(folder):
    f = folder / "SKILL.md"
    return f.is_file() and f"name: {NAME}" in f.read_text(encoding="utf-8")


def remove(dest):
    if dest.is_symlink():
        raise SystemExit(f"{dest} is a link. Remove it yourself first.")
    if dest.exists():
        if not ours(dest):
            raise SystemExit(f"{dest} exists but isn't this skill. Nothing was changed.")
        shutil.rmtree(dest)


def install(dest):
    remove(dest)
    shutil.copytree(SOURCE, dest, ignore=shutil.ignore_patterns("__pycache__"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tool", required=True, choices=FOLDERS)
    ap.add_argument("--project")
    ap.add_argument("--uninstall", action="store_true")
    a = ap.parse_args(argv)
    if sys.version_info < (3, 10):
        raise SystemExit("Python 3.10 or newer is required.")
    if a.project and not Path(a.project).is_dir():
        raise SystemExit(f"{a.project} is not a folder.")
    dest = target(a.tool, a.project)
    if a.uninstall:
        remove(dest)
        print(f"Removed {dest}. Your career-audit-runs folders were not touched.")
        return
    install(dest)
    print(f"Installed to {dest}\nOpen a new session and type {START[a.tool]}")
    if not json.loads((SOURCE / "assets" / "config.json").read_text(encoding="utf-8"))["status_url"]:
        print("Note: no remote shutdown switch is set in this copy.")


if __name__ == "__main__":
    main()
