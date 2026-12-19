"""Point every SVG the README embeds at the commit that last changed it, so no cache serves an outdated card.

A ?v= suffix is not enough: GitHub drops it when redirecting to raw.githubusercontent.com, whose CDN ignores it too.
"""
import os
import re
import subprocess
import sys

REPO = os.environ.get("GITHUB_REPOSITORY", "Ludocius/Ludocius")
RAW = "https://raw.githubusercontent.com"
ASSET = re.compile(rf"(?:{re.escape(RAW)}/{re.escape(REPO)}/[0-9a-f]{{40}}/)?(assets/[\w./-]+\.svg)(?:\?v=[0-9a-f]+)?")


def last_commit(path):
    return subprocess.run(["git", "log", "-1", "--format=%H", "--", path],
                          capture_output=True, text=True, check=True).stdout.strip()


def pin(match):
    path = match.group(1)
    commit = last_commit(path) if os.path.exists(path) else ""
    if not commit:
        print(f"::warning::{path} is in the README but not committed; left unpinned")
        return path
    return f"{RAW}/{REPO}/{commit}/{path}"


def main():
    # Unchanged cards keep their commit, hence their URL, so the README does not churn.
    readme = sys.argv[1]
    with open(readme, encoding="utf-8") as file:
        text = file.read()
    with open(readme, "w", encoding="utf-8", newline="\n") as file:
        file.write(ASSET.sub(pin, text))


if __name__ == "__main__":
    main()
