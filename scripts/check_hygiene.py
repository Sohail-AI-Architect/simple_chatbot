"""Inspect the Git index, including files force-added despite .gitignore."""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ".env.example"
PRIVATE = re.compile(
    r"(?:^|/)(?:\.env(?:\..*)?|chat_history\.json|credentials\.json|token\.json|"
    r"secrets\.toml|.*\.(?:py[co]|pem|p12)|"
    r"(?:venv|\.venv|__pycache__|node_modules)/.*)$",
    re.IGNORECASE,
)
KEY = re.compile(
    rb"AIza[A-Za-z0-9_-]{35}|GOCSPX-[A-Za-z0-9_-]{20,}|"
    rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|"
    rb"""(?im:^[ \t]*(?:export[ \t]+)?(?:GEMINI_API_KEY|GOOGLE_API_KEY)[ \t]*=[ \t]*["']?[-a-z0-9_]{12,})"""
)


def check(root: Path) -> list[str]:
    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=root)

    problems = []
    found = False
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        mode, oid, stage = metadata.decode("ascii").split()
        path = raw_path.decode("utf-8", errors="replace")
        if stage != "0" or mode not in {"100644", "100755"}:
            problems.append(f"Unexpected index entry {path!a}")
        elif path == TEMPLATE:
            found = True
            if git("cat-file", "blob", oid).strip() != b"GEMINI_API_KEY=":
                problems.append("Keep the Gemini template blank.")
        elif PRIVATE.search(path):
            problems.append(f"Private or generated file {path!a}")
        elif int(git("cat-file", "-s", oid)) > 2_000_000:
            problems.append(f"Large file needs manual review {path!a}")
        elif KEY.search(git("cat-file", "blob", oid).replace(b"\x00", b"")):
            problems.append(f"Possible credential in {path!a}")
    if not found:
        problems.append(f"Missing {TEMPLATE}")
    return problems


if __name__ == "__main__":
    errors = check(ROOT)
    for error in errors:
        print(error, file=sys.stderr)
    sys.exit(int(bool(errors)))
