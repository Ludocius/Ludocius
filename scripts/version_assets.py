"""Stamp every SVG the README embeds with ?v=<content hash>, so no cache serves an outdated card."""
import hashlib
import re
import sys

ASSET = re.compile(r"(assets/[\w./-]+\.svg)(\?v=[0-9a-f]+)?")


def content_hash(path):
    with open(path, "rb") as asset:
        return hashlib.sha256(asset.read()).hexdigest()[:10]


def stamp(match):
    path = match.group(1)
    try:
        return f"{path}?v={content_hash(path)}"
    except OSError:
        print(f"::warning::{path} is in the README but not on disk; left unversioned")
        return match.group(0)


def main():
    # The hash only changes with the file, so unchanged cards keep their URL and the README does not churn.
    readme = sys.argv[1]
    with open(readme, encoding="utf-8") as file:
        text = file.read()
    with open(readme, "w", encoding="utf-8", newline="\n") as file:
        file.write(ASSET.sub(stamp, text))


if __name__ == "__main__":
    main()
