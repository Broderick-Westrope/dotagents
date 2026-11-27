#!/usr/bin/env python3
"""Create an empty topic folder under the topics hub, ready for its entry file.

Makes `<hub parent>/<name>/` as its own git repo with the `.gitignore` the
topics README asks for (CLAUDE.md is globally ignored, so it's re-included), a
CLAUDE.md holding only its title and purpose, and AGENTS.md as a symlink to it.
It commits nothing: the caller writes the entry file, then commits. Exists so a
wrap-up can start a topic without `git init` or `ln`, which the wrap guard
denies.

  new_topic.py <name> "<one-line purpose>"
"""

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hublib  # noqa: E402

NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
GITIGNORE = ".env\n.DS_Store\n!CLAUDE.md\n"


def main():
    if len(sys.argv) != 3 or not sys.argv[2].strip():
        print(__doc__.strip(), file=sys.stderr)
        return 2
    name, purpose = sys.argv[1], " ".join(sys.argv[2].split())
    if not NAME.match(name):
        print("topic names are lowercase kebab-case, like `eng-outside-ai`: {}".format(name), file=sys.stderr)
        return 2
    folder = hublib.HUB.parent / name
    if folder.exists():
        print("{} already exists".format(folder), file=sys.stderr)
        return 1
    subprocess.run(["git", "init", "-q", str(folder)], check=True)
    (folder / ".gitignore").write_text(GITIGNORE)
    (folder / "CLAUDE.md").write_text("# Topic: {}\n\n{}\n".format(name, purpose))
    (folder / "AGENTS.md").symlink_to("CLAUDE.md")
    print("created {} (uncommitted: .gitignore, CLAUDE.md, AGENTS.md -> CLAUDE.md)".format(folder))
    return 0


if __name__ == "__main__":
    sys.exit(main())
