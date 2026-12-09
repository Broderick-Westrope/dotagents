#!/usr/bin/env python3
"""Copy files from other repos into this plugin, pinned to a commit in scripts/vendor.json.

    python3 scripts/vendor.py sync             re-copy every source at its pinned commit
    python3 scripts/vendor.py sync pstack HEAD move pstack to upstream's default branch, then copy

Upstream owns everything in a vendored path except the frontmatter of entry files
(agents and SKILL.md), which stays ours because Anvil reads different keys than the
harness upstream writes for. lint.py fails when anything else in a vendored path
changes. Review an update with git diff before committing it.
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
    """Files git would commit under path, so ignored files like node_modules don't count."""
    out = git("ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", str(path), cwd=ROOT)
    return sorted(ROOT / f for f in out.split("\0") if f and (ROOT / f).is_file())


def vendored_paths():
    return [ROOT / local for source in load().values() for local in source["paths"].values()]


def digest(dest):
    """Hash a vendored path the way upstream wrote it, ignoring our entry-file frontmatter."""
    h = hashlib.sha256()
    for f in files_under(dest):
        data = f.read_bytes()
        if is_entry(f):
            data = split_frontmatter(data.decode())[1].encode()
        mode = b"x" if f.stat().st_mode & 0o111 else b"-"
        h.update(str(f.relative_to(ROOT)).encode() + b"\0" + mode + data + b"\0")
    return h.hexdigest()


def git(*args, cwd, ok=(0,)):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if result.returncode not in ok:
        sys.exit(f"git {' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout.rstrip()


def fetch(repo, ref, paths, into):
    git("init", "-q", cwd=into)
    git("remote", "add", "origin", repo, cwd=into)
    git("fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", ref, cwd=into)
    git("sparse-checkout", "set", "--no-cone", *("/" + p for p in paths), cwd=into)
    git("checkout", "-q", "FETCH_HEAD", cwd=into)
    return git("rev-parse", "FETCH_HEAD", cwd=into)


def incoming(src, dest):
    """Where each upstream file under src lands under dest."""
    if src.is_file():
        return [dest]
    return [dest / f.relative_to(src) for f in sorted(src.rglob("*")) if f.is_file()]


def install(src, dest):
    """Replace dest with src, keeping the frontmatter dest's entry files already have.

    Returns the frontmatter upstream wrote for each entry file, keyed by its path in this repo.
    """
    kept = {}
    for f in files_under(dest) if dest.exists() else []:
        if is_entry(f):
            frontmatter = split_frontmatter(f.read_text())[0]
            if frontmatter:
                kept[f] = frontmatter
        f.unlink()
    if src.is_dir():
        shutil.copytree(src, dest, dirs_exist_ok=True)
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    upstream = {}
    for f in incoming(src, dest):
        if is_entry(f):
            frontmatter, body = split_frontmatter(f.read_text())
            upstream[str(f.relative_to(ROOT))] = frontmatter
            if f in kept:
                f.write_text(kept[f] + body)
    return upstream


def sync(names, ref):
    lock = load()
    unknown = [n for n in names if n not in lock]
    if unknown:
        sys.exit(f"unknown source {', '.join(unknown)}; scripts/vendor.json has {', '.join(lock)}")
    for name in names:
        source = lock[name]
        rewrites = source.get("rewrites", {})
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            sha = fetch(source["repo"], ref or source["ref"], [*source["paths"], *rewrites], tmp)
            missing = [p for p in [*source["paths"], *rewrites] if not (tmp / p).exists()]
            if missing:
                sys.exit(f"{name} @ {sha[:7]} has no {', '.join(missing)}; update scripts/vendor.json")
            dirty = git("status", "--porcelain", "--", *source["paths"].values(), cwd=ROOT)
            if dirty:
                sys.exit(f"{name}: commit or discard these first, since sync replaces them:\n{dirty}")
            arriving = []
            for upstream, local in source["paths"].items():
                arriving += [str(f.relative_to(ROOT)) for f in incoming(tmp / upstream, ROOT / local)]
            nested = [f for f in arriving if Path(f).name == ".gitignore"]
            if nested:
                sys.exit(f"{name}: upstream ships {', '.join(nested)}, which could hide its own files from lint; vendor its parent paths separately")
            ignored = git("check-ignore", "--no-index", *arriving, cwd=ROOT, ok=(0, 1))
            if ignored:
                sys.exit(f"{name}: upstream ships files this repo ignores, so lint would never see them; narrow .gitignore:\n{ignored}")
            for upstream, rewrite in rewrites.items():
                sha256 = hashlib.sha256((tmp / upstream).read_bytes()).hexdigest()
                if rewrite.get("sha256") != sha256:
                    print(f"{upstream}: new or changed upstream since {source['ref'][:7]}; compare it with our rewrite {rewrite['ours']}")
                    rewrite["sha256"] = sha256
            source["ref"] = sha
            source["digests"] = {}
            seen = source.get("upstream_frontmatter", {})
            source["upstream_frontmatter"] = {}
            for upstream, local in source["paths"].items():
                for path, frontmatter in install(tmp / upstream, ROOT / local).items():
                    sha256 = hashlib.sha256(frontmatter.encode()).hexdigest()
                    source["upstream_frontmatter"][path] = sha256
                    if seen.get(path) != sha256:
                        print(f"{path}: upstream frontmatter is new or changed; carry over what still applies:\n{frontmatter}")
                source["digests"][local] = digest(ROOT / local)
        print(f"{name}: {source['repo']} @ {sha}")
    save(lock)
    if not ref:
        for name in names:
            head = (git("ls-remote", lock[name]["repo"], "HEAD", cwd=ROOT).split() or [""])[0]
            if head and head != lock[name]["ref"]:
                print(f"{name}: upstream HEAD is {head[:7]}; run python3 scripts/vendor.py sync {name} HEAD to move to it")
    print("Review with git status and git diff. New entry files keep upstream frontmatter, which lint.py rejects until you replace it.")


def problems():
    """Vendored paths whose content no longer matches what sync wrote."""
    found = []
    for name, source in load().items():
        for local in source["paths"].values():
            dest = ROOT / local
            if not dest.exists():
                found.append(f"{local}: missing; run python3 scripts/vendor.py sync {name}")
            elif digest(dest) != source.get("digests", {}).get(local):
                found.append(f"{local}: differs from {source['repo']} @ {source['ref'][:7]}; see what changed with git status and git diff -- {local}, then undo it (python3 scripts/vendor.py sync {name} once the path is clean) or make it upstream; only entry-file frontmatter is ours to change")
    return found


def main(argv):
    if argv[:1] == ["sync"]:
        names = argv[1:2] or list(load())
        sync(names, argv[2] if len(argv) > 2 else None)
        return 0
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
