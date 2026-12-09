#!/usr/bin/env python3
"""Copy files from other repos into this plugin, pinned to a commit in scripts/vendor.json.

    python3 scripts/vendor.py sync             re-copy every source at its pinned commit
    python3 scripts/vendor.py sync pstack main move pstack to the tip of main, then copy
    python3 scripts/vendor.py check            exit 1 if a vendored file was edited by hand

Upstream owns everything in a vendored path except the frontmatter of entry files
(agents and SKILL.md), which stays ours because Anvil reads different keys than the
harness upstream writes for. Review an update with git diff before committing it.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK = ROOT / "scripts" / "vendor.json"
AGENTS = ROOT / "anvil" / "agents"


def load():
    return json.loads(LOCK.read_text())


def save(lock):
    LOCK.write_text(json.dumps(lock, indent=2) + "\n")


def is_entry(path):
    return path.name == "SKILL.md" or path.parent == AGENTS


def split_frontmatter(text):
    """Return (frontmatter including both --- lines, body), or ("", text) without one."""
    if not text.startswith("---\n"):
        return "", text
    end = text.find("\n---\n", 4)
    if end == -1:
        return "", text
    return text[: end + 5], text[end + 5 :]


def files_under(path):
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob("*") if p.is_file())


def digest(dest):
    """Hash a vendored path the way upstream wrote it, ignoring our entry-file frontmatter."""
    h = hashlib.sha256()
    for f in files_under(dest):
        data = f.read_bytes()
        if is_entry(f):
            data = split_frontmatter(data.decode())[1].encode()
        h.update(str(f.relative_to(dest)).encode() + b"\0" + data + b"\0")
    return h.hexdigest()


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def fetch(repo, ref, paths, into):
    git("init", "-q", cwd=into)
    git("remote", "add", "origin", repo, cwd=into)
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", ref, cwd=into)
    git("sparse-checkout", "set", "--no-cone", *("/" + p for p in paths), cwd=into)
    git("checkout", "-q", "FETCH_HEAD", cwd=into)
    return git("rev-parse", "FETCH_HEAD", cwd=into)


def install(src, dest):
    """Replace dest with src, keeping the frontmatter dest's entry files already have."""
    kept = {}
    if dest.exists():
        for f in files_under(dest):
            if is_entry(f):
                frontmatter = split_frontmatter(f.read_text())[0]
                if frontmatter:
                    kept[f.relative_to(dest) if dest.is_dir() else Path()] = frontmatter
        if dest.is_dir():
            shutil.rmtree(dest)
        else:
            dest.unlink()
    if src.is_dir():
        shutil.copytree(src, dest)
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    for rel, frontmatter in kept.items():
        f = dest / rel if dest.is_dir() else dest
        if f.is_file():
            f.write_text(frontmatter + split_frontmatter(f.read_text())[1])


def sync(names, ref):
    lock = load()
    for name in names:
        source = lock[name]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            sha = fetch(source["repo"], ref or source["ref"], list(source["paths"]), tmp)
            source["ref"] = sha
            source["digests"] = {}
            for upstream, local in source["paths"].items():
                install(tmp / upstream, ROOT / local)
                source["digests"][local] = digest(ROOT / local)
        print(f"{name}: {source['repo']} @ {sha}")
    save(lock)
    print("Review with git diff. New entry files keep upstream frontmatter, which lint.py rejects until you replace it.")


def problems():
    """Vendored paths whose content no longer matches what sync wrote."""
    found = []
    for name, source in load().items():
        for local in source["paths"].values():
            dest = ROOT / local
            if not dest.exists():
                found.append(f"{local}: missing; run python3 scripts/vendor.py sync {name}")
            elif digest(dest) != source.get("digests", {}).get(local):
                found.append(f"{local}: differs from {source['repo']} @ {source['ref'][:7]}; change it upstream or rerun python3 scripts/vendor.py sync {name}, keeping edits to entry-file frontmatter only")
    return found


def main(argv):
    if argv[:1] == ["check"]:
        found = problems()
        for line in found:
            print(line)
        return 1 if found else 0
    if argv[:1] == ["sync"]:
        names = argv[1:2] or list(load())
        sync(names, argv[2] if len(argv) > 2 else None)
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
