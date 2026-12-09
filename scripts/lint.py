#!/usr/bin/env python3
"""Lint the plugin's skills, commands and agents against what Anvil reads.

Run from anywhere: python3 scripts/lint.py. Exits 1 on any failure.
"""

import re
import sys
from pathlib import Path

import vendor

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
COMMANDS = ROOT / "anvil" / "commands"
AGENTS = ROOT / "anvil" / "agents"

# Upstream owns vendored bodies, so only their frontmatter is ours to lint.
VENDORED = vendor.vendored_paths()

# Listed skill descriptions load into every session, so keep them short.
MAX_DESCRIPTION_BYTES = 300

# Keys Anvil's loaders read (internal/skills/skills.go Skill,
# internal/commands/commands.go commandFrontmatter,
# internal/agent/prompt/agents.go agentFrontmatter), plus the
# autoload-* keys the skill-autoload-paths PreToolUse hook reads.
SKILL_KEYS = {"name", "description", "license", "compatibility", "metadata", "unlisted", "autoload-paths", "autoload-repos"}
COMMAND_KEYS = {"description", "argument_hint", "skills", "user_only", "chief", "interactive"}
AGENT_KEYS = {"delegates_to", "role", "delegate_when", "dont_delegate_when", "model", "reasoning_effort", "think", "tools", "skills", "mcps", "routing_hint", "branch_summarizer"}

# Skills that live outside this repo: Anvil's builtins
# (internal/skills/builtin) and ones installed separately.
BUILTIN_SKILLS = {"anvil-config", "anvil-hooks", "choosing-extension-types", "finishing-a-development-branch", "jq", "using-git-worktrees"}
EXTERNAL_SKILLS = {"agent-browser"}
EXTERNAL_SKILL_PREFIXES = ("euc-",)

# Anvil turns every $UPPER word in a command body into a required argument
# (commands.go namedArgPattern), with $ARGUMENTS the only reserved one.
NAMED_ARG = re.compile(r"\$([A-Z][A-Z0-9_]*)")
SKILL_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESOURCE_PATH = re.compile(r"(?<![\w/~$}.-])((?:<command dir>/)?(?:[\w.-]+/)*(?:references|scripts)/[\w.-]+(?:/[\w.-]+)*/?)")
NAMED_SKILL = re.compile(r"`?\*{0,2}([a-z0-9-]+)\*{0,2}`?\s+skill(?:'s|\s+and\s+read\s+its)\s+")

failures = []


def fail(path, line, message):
    failures.append(f"{path.relative_to(ROOT)}:{line}: {message}")


def vendored(path):
    return any(path == v or v in path.parents for v in VENDORED)


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def parse_frontmatter(path):
    """Return (fields, key line numbers, body start line) for the top-level YAML keys."""
    lines = path.read_text().split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, {}, 0
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].rstrip() == "---")
    except StopIteration:
        fail(path, 1, "frontmatter is not closed with ---")
        return {}, {}, 0
    fields, key_lines = {}, {}
    key = None
    for i in range(1, end):
        line = lines[i]
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            key = m.group(1)
            key_lines[key] = i + 1
            value = m.group(2)
            fields[key] = [] if value in (">", "|", ">-", "|-", "") else unquote(value)
        elif key is not None and line.strip():
            if isinstance(fields[key], list):
                fields[key].append(line.strip())
    for k, v in fields.items():
        if isinstance(v, list) and not any(item.startswith("- ") for item in v):
            fields[k] = " ".join(v)
    return fields, key_lines, end + 1


def list_value(value):
    if isinstance(value, list):
        return [unquote(item[2:]) for item in value if item.startswith("- ")]
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        return [unquote(item) for item in value[1:-1].split(",") if item.strip()]
    return [value] if value else []


def check_keys(path, key_lines, allowed):
    for key, line in key_lines.items():
        if key not in allowed:
            fail(path, line, f"frontmatter key {key!r} is not read by Anvil")


def skill_exists(name):
    return (SKILLS / name / "SKILL.md").is_file() or name in BUILTIN_SKILLS or name in EXTERNAL_SKILLS or name.startswith(EXTERNAL_SKILL_PREFIXES)


def check_skill_refs(path, fields, key_lines):
    for name in list_value(fields.get("skills", "")):
        if not skill_exists(name):
            fail(path, key_lines["skills"], f"skills entry {name!r} is not a skill in skills/, an Anvil builtin or the external allowlist")


def check_skills():
    for skill_dir in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        path = skill_dir / "SKILL.md"
        if not path.is_file():
            fail(skill_dir, 0, "skill directory has no SKILL.md")
            continue
        fields, key_lines, _ = parse_frontmatter(path)
        check_keys(path, key_lines, SKILL_KEYS)
        name = fields.get("name", "")
        description = fields.get("description", "")
        if not name:
            fail(path, 1, "frontmatter has no name")
        elif name != skill_dir.name:
            fail(path, key_lines["name"], f"name {name!r} does not match directory {skill_dir.name!r}")
        elif len(name) > 64 or not SKILL_NAME.match(name):
            fail(path, key_lines["name"], f"name {name!r} must be kebab-case and at most 64 characters")
        if not description:
            fail(path, 1, "frontmatter has no description")
        elif fields.get("unlisted") != "true":
            size = len(description.encode())
            if size > MAX_DESCRIPTION_BYTES:
                fail(path, key_lines["description"], f"listed skill description is {size} bytes, over {MAX_DESCRIPTION_BYTES}")
        if fields.get("unlisted") == "true":
            check_unlisted_named(skill_dir.name, path)


def check_unlisted_named(name, own_path):
    """An unlisted skill never triggers on its own, so something must name it."""
    pattern = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
    for other in markdown_files():
        if other.parent == own_path.parent or other.name == "README.md" and other.parent == ROOT:
            continue
        if pattern.search(other.read_text()):
            return
    fail(own_path, 1, f"unlisted skill {name!r} is not named by any command, agent or other skill")


def check_commands():
    for command_dir in sorted(p for p in COMMANDS.iterdir() if p.is_dir()):
        path = command_dir / "COMMAND.md"
        if not path.is_file():
            fail(command_dir, 0, "command directory has no COMMAND.md")
            continue
        fields, key_lines, body_start = parse_frontmatter(path)
        check_keys(path, key_lines, COMMAND_KEYS)
        check_skill_refs(path, fields, key_lines)
        for i, line in enumerate(path.read_text().split("\n")[body_start:], start=body_start + 1):
            for m in NAMED_ARG.finditer(line):
                if m.group(1) != "ARGUMENTS":
                    fail(path, i, f"${m.group(1)} becomes a required command argument; Anvil only reserves $ARGUMENTS")


def check_agents():
    agents = {p.stem for p in AGENTS.glob("*.md")}
    for path in sorted(AGENTS.glob("*.md")):
        fields, key_lines, _ = parse_frontmatter(path)
        check_keys(path, key_lines, AGENT_KEYS)
        for key in ("role", "delegate_when"):
            if not fields.get(key):
                fail(path, 1, f"agent has no {key}")
        check_skill_refs(path, fields, key_lines)
        for name in list_value(fields.get("delegates_to", "")):
            if name not in agents:
                fail(path, key_lines["delegates_to"], f"delegates_to entry {name!r} is not an agent in anvil/agents/")


def markdown_files():
    files = [ROOT / "README.md"]
    for base in (SKILLS, COMMANDS, AGENTS):
        files += list(base.rglob("*.md"))
    return sorted(files)


def entry_root(path):
    """The skill or command directory a file belongs to, or None for agents and the README."""
    for base in (SKILLS, COMMANDS):
        if base in path.parents:
            return base / path.relative_to(base).parts[0]
    return None


def check_resource_paths(path):
    root = entry_root(path)
    for i, line in enumerate(path.read_text().split("\n"), start=1):
        for m in RESOURCE_PATH.finditer(line):
            ref = m.group(1).rstrip(".")
            if ref.startswith("<command dir>/"):
                ref = ref[len("<command dir>/"):]
            named = NAMED_SKILL.findall(line[:m.start()])
            if named:
                bases = [SKILLS / named[-1]]
            else:
                bases = [b for b in (root, path.parent, ROOT) if b is not None]
            if not any((b / ref).exists() for b in bases):
                fail(path, i, f"{ref} does not resolve against {', '.join(str(b.relative_to(ROOT)) or '.' for b in bases)}")


def check_paragraphs(path):
    """One line per paragraph: two adjacent plain-prose lines are a hard wrap."""
    lines = path.read_text().split("\n")
    _, _, start = parse_frontmatter(path)
    fence = None
    previous_prose = False
    for i in range(start, len(lines)):
        line = lines[i]
        stripped = line.lstrip()
        m = re.match(r"^(`{3,}|~{3,})", stripped)
        if fence:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            previous_prose = False
            continue
        if m:
            fence = m.group(1)
            previous_prose = False
            continue
        prose = bool(stripped) and line == stripped and not re.match(r"^(#|>|\||<|[-*+] |\d+[.)] |---|\*\*\*|___|\[[^\]]+\]:)", line)
        if prose and previous_prose:
            fail(path, i + 1, "hard-wrapped paragraph; write each paragraph on one line")
        previous_prose = prose and not line.endswith(("  ", "\\"))


def main():
    check_skills()
    check_commands()
    check_agents()
    for path in markdown_files():
        if vendored(path):
            continue
        check_resource_paths(path)
        check_paragraphs(path)
    failures.extend(vendor.problems())
    for failure in failures:
        print(failure)
    if failures:
        print(f"\n{len(failures)} problem(s)", file=sys.stderr)
        return 1
    print("lint: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
