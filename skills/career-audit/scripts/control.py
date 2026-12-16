"""Shutdown switch. Usage: control.py stop | start | check

Local:  a STOP file in ~/.career-audit (or $CAREER_AUDIT_HOME).
Remote: the JSON file at config.json "status_url" must say {"enabled": true}.
The remote check is a plain GET. It sends no information about the user or resume.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


class Stopped(Exception):
    pass


def config():
    return json.loads((SKILL / "assets" / "config.json").read_text(encoding="utf-8"))


def stop_file():
    home = os.environ.get("CAREER_AUDIT_HOME")
    return (Path(home) if home else Path.home() / ".career-audit") / "STOP"


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "career-audit", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read(100_000).decode("utf-8"))


def check(get=_get, url=None):
    """Raise Stopped unless the skill is allowed to run."""
    if stop_file().exists():
        raise Stopped(f"Stopped locally. The user can clear this with: control.py start ({stop_file()})")
    url = config().get("status_url", "") if url is None else url
    if not url:
        return "enabled (no remote switch configured)"
    try:
        status = get(url)
    except Exception as e:
        raise Stopped(f"Could not read the owner's status file, so the skill will not run ({e}). "
                      "Check the network, or allow this script network access.")
    if not isinstance(status, dict) or status.get("enabled") is not True:
        msg = status.get("message", "") if isinstance(status, dict) else ""
        raise Stopped(f"The owner has switched this skill off. {msg}".strip())
    return "enabled"


def guard():
    """Call at the start of every other script."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        check()
    except Stopped as e:
        print(f"STOPPED: {e}\nDo not continue the workflow.", file=sys.stderr)
        sys.exit(3)


def main(argv):
    cmd = argv[0] if argv else ""
    if cmd == "stop":
        stop_file().parent.mkdir(parents=True, exist_ok=True)
        stop_file().write_text("stopped by user\n", encoding="utf-8")
        print(f"Stopped. Created {stop_file()}")
    elif cmd == "start":
        stop_file().unlink(missing_ok=True)
        print("Local stop cleared.")
    elif cmd == "check":
        guard()
        print("OK: enabled")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
