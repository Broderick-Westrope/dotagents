#!/usr/bin/env python3
"""Count skill loads and command invocations from local agent session history.

Sources:
  anvil        ~/.local/share/anvil/anvil.db (or ANVIL_GLOBAL_DATA/anvil.db)
  claude-code  ~/.claude/history.jsonl and ~/.claude/projects/*/*.jsonl

Long format (the default without --names, or with --long) prints one
tab-separated row per kind, name, scope and source. Wide format (the default
with --names, or with --wide) prints one row per name with both kinds merged,
each count as calls/sessions. Anvil subagent loads count the distinct root
sessions they ran under. Sessions that load more than --max-skills-per-session
distinct skills are audit or authoring sessions and are excluded; stderr
reports how many, and each source's window.
Read-only: the Anvil database is opened with mode=ro.
"""

import argparse
import collections
import datetime
import glob
import json
import os
import re
import sqlite3
import sys

COMMAND_EXPANSION = re.compile(r'<command_expansion command="/([A-Za-z0-9:_-]+)')
LEADING_SLASH = re.compile(r"\s*/([a-z][a-z0-9:-]*)(?:\s|$)")
TIMESTAMP = re.compile(r'"timestamp":"([^"]+)"')
KINDS = ("skill", "command")
WIDE_COLUMNS = [
    ("anvil_top", "anvil", "skill", "top"),
    ("anvil_subagent", "anvil", "skill", "subagent"),
    ("anvil_commands", "anvil", "command", None),
    ("cc_skill", "claude-code", "skill", None),
    ("cc_commands", "claude-code", "command", None),
]


class Source:
    """Events from one source, filtered and tallied once collection ends."""

    def __init__(self):
        self.events = []
        self.windows = collections.defaultdict(lambda: [None, None])

    def add(self, kind, name, scope, session, when, path=None, audit_key=None):
        # session is what "sessions" counts; audit_key is the session whose
        # distinct skills decide the audit exclusion (None: never excluded).
        self.events.append((kind, name, scope, session, when, path, audit_key))

    def seen(self, label, when):
        if not when:
            return
        window = self.windows[label]
        window[0] = when if window[0] is None else min(window[0], when)
        window[1] = when if window[1] is None else max(window[1], when)

    def tally(self, max_skills):
        skills = collections.defaultdict(set)
        for kind, name, _, _, _, _, audit_key in self.events:
            if kind == "skill" and audit_key is not None:
                skills[audit_key].add(name)
        excluded = {key for key, names in skills.items() if len(names) > max_skills}
        calls = collections.Counter()
        sessions = collections.defaultdict(set)
        last = {}
        paths = collections.defaultdict(set)
        for kind, name, scope, session, when, path, audit_key in self.events:
            if audit_key in excluded:
                continue
            key = (kind, name, scope)
            calls[key] += 1
            sessions[key].add(session)
            if when and when > last.get(key, 0):
                last[key] = when
            if path:
                paths[key].add(path)
        return calls, sessions, last, paths, len(excluded)


def seconds(value):
    if not value:
        return 0
    return value / 1000 if value > 1e11 else value


def iso_seconds(stamp):
    try:
        return datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def day(when):
    return datetime.date.fromtimestamp(when).isoformat() if when else "never"


def skill_from_view(raw_input):
    try:
        args = json.loads(raw_input) if isinstance(raw_input, str) else raw_input
    except json.JSONDecodeError:
        return None, None
    if not isinstance(args, dict):
        return None, None
    if args.get("skill_name"):
        return args["skill_name"], "by name"
    path = args.get("file_path", "")
    if path.endswith("/SKILL.md"):
        directory = os.path.dirname(path)
        return os.path.basename(directory), directory
    return None, None


def anvil(source, since):
    data = os.environ.get("ANVIL_GLOBAL_DATA", os.path.expanduser("~/.local/share/anvil"))
    path = os.path.join(data, "anvil.db")
    if not os.path.exists(path):
        print(f"anvil: no database at {path}", file=sys.stderr)
        return
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    parents = dict(db.execute("select id, coalesce(parent_session_id, '') from sessions"))
    roots = {}

    def root(session):
        if session not in roots:
            seen, current = set(), session
            while parents.get(current) and current not in seen:
                seen.add(current)
                current = parents[current]
            roots[session] = current
        return roots[session]

    rows = db.execute("select session_id, role, created_at, parts from messages where role in ('user', 'assistant')")
    for session, role, created, parts in rows:
        when = seconds(created)
        if when < since:
            continue
        source.seen("messages", when)
        try:
            decoded = json.loads(parts)
        except json.JSONDecodeError:
            continue
        subagent = bool(parents.get(session))
        for part in decoded:
            data = part.get("data") or {}
            if role == "assistant" and part.get("type") == "tool_call" and data.get("name") == "view":
                name, where = skill_from_view(data.get("input"))
                if name:
                    scope = "subagent" if subagent else "top"
                    source.add("skill", name, scope, root(session), when, where, session)
            if role == "user" and part.get("type") == "text" and not subagent:
                text = data.get("text", "")
                names = set(COMMAND_EXPANSION.findall(text))
                match = LEADING_SLASH.match(text)
                if match:
                    names.add(match.group(1))
                for name in names:
                    source.add("command", name, "top", session, when, None, session)


def claude_code(source, since):
    # Claude Code prunes transcripts after about 30 days, but history.jsonl
    # keeps every typed prompt, so commands come from there. It has no
    # session id, so a command's sessions are distinct (project, day) pairs.
    history = os.path.expanduser("~/.claude/history.jsonl")
    if os.path.exists(history):
        with open(history, errors="replace") as handle:
            for line in handle:
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                when = seconds(entry.get("timestamp") or 0)
                if when < since:
                    continue
                source.seen("history", when)
                match = LEADING_SLASH.match(entry.get("display", ""))
                if match:
                    full = match.group(1)
                    source.add("command", full.split(":")[-1], "top", (entry.get("project"), day(when)), when, full)
    for path in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
        if os.path.getmtime(path) < since:
            continue
        session = os.path.basename(path)
        with open(path, errors="replace") as handle:
            for line in handle:
                stamp = TIMESTAMP.search(line)
                when = iso_seconds(stamp.group(1)) if stamp else 0
                if when and when < since:
                    continue
                source.seen("transcripts", when)
                if '"Skill"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                scope = "subagent" if entry.get("isSidechain") else "top"
                content = (entry.get("message") or {}).get("content")
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "Skill":
                            full = (block.get("input") or {}).get("skill", "")
                            if full:
                                source.add("skill", full.split(":")[-1], scope, session, when, full, session)


def read_names(path):
    wanted = []
    with open(path) as handle:
        for number, line in enumerate(handle, start=1):
            fields = line.split()
            if not fields or fields[0].startswith("#"):
                continue
            if len(fields) != 2 or fields[0] not in KINDS:
                print(f'{path}:{number}: want "skill <name>" or "command <name>", got: {line.rstrip()}', file=sys.stderr)
                sys.exit(2)
            if (fields[0], fields[1]) not in wanted:
                wanted.append((fields[0], fields[1]))
    return wanted


def print_long(results, wanted, show_paths):
    wanted_set = set(wanted)
    print("kind\tname\tscope\tcalls\tsessions\tlast_used\tsource" + ("\tpaths" if show_paths else ""))
    for source, (calls, sessions, last, paths, _) in results.items():
        keys = set(calls)
        for kind, name in wanted:
            if not any(key[0] == kind and key[1] == name for key in keys):
                keys.add((kind, name, "top"))
        for key in sorted(keys, key=lambda item: (item[0], -calls[item], item[1], item[2])):
            if wanted_set and (key[0], key[1]) not in wanted_set:
                continue
            row = f"{key[0]}\t{key[1]}\t{key[2]}\t{calls[key]}\t{len(sessions[key])}\t{day(last.get(key))}\t{source}"
            if show_paths:
                row += "\t" + ",".join(sorted(paths[key]))
            print(row)


def print_wide(results, wanted, show_paths):
    if wanted:
        order = list(dict.fromkeys(name for _, name in wanted))
    else:
        order = sorted({key[1] for calls, *_ in results.values() for key in calls})
    print("name\t" + "\t".join(column for column, *_ in WIDE_COLUMNS) + "\tlast_used" + ("\tpaths" if show_paths else ""))
    for name in order:
        cells, latest, where = [], 0, {}
        for _, source, kind, scope in WIDE_COLUMNS:
            if source not in results:
                cells.append("-")
                continue
            calls, sessions, last, paths, _ = results[source]
            keys = [key for key in calls if key[0] == kind and key[1] == name and (scope is None or key[2] == scope)]
            touched = set().union(*(sessions[key] for key in keys))
            cells.append(f"{sum(calls[key] for key in keys)}/{len(touched)}")
            latest = max([latest] + [last.get(key, 0) for key in keys])
            where.setdefault(f"{source} {kind}", set()).update(*(paths[key] for key in keys))
        row = f"{name}\t" + "\t".join(cells) + f"\t{day(latest)}"
        if show_paths:
            row += "\t" + "; ".join(f"{label}: " + ",".join(sorted(found)) for label, found in where.items() if found)
        print(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", choices=["anvil", "claude-code", "all"], default="all")
    parser.add_argument("--since", help="ISO date; default is all history")
    parser.add_argument("--names", help='file of "skill <name>" or "command <name>" lines; report only these, including zeros')
    layout = parser.add_mutually_exclusive_group()
    layout.add_argument("--wide", action="store_true", help="one row per name, both kinds merged (default with --names)")
    layout.add_argument("--long", action="store_true", help="one row per kind, name, scope and source (default without --names)")
    parser.add_argument("--paths", action="store_true", help="add where each count came from: Anvil SKILL.md directories or 'by name', Claude Code plugin-prefixed names")
    parser.add_argument("--max-skills-per-session", type=int, default=15, metavar="N", help="exclude sessions loading more than N distinct skills (default 15)")
    args = parser.parse_args()

    wanted = read_names(args.names) if args.names else []
    since = datetime.datetime.fromisoformat(args.since).timestamp() if args.since else 0
    names = ["anvil", "claude-code"] if args.source == "all" else [args.source]
    results = {}
    for name in names:
        source = Source()
        (anvil if name == "anvil" else claude_code)(source, since)
        results[name] = source.tally(args.max_skills_per_session)
        windows = ", ".join(f"{label} {day(lo)}..{day(hi)}" for label, (lo, hi) in sorted(source.windows.items())) or "no records"
        print(f"{name}: {windows}; excluded {results[name][4]} sessions loading more than {args.max_skills_per_session} distinct skills", file=sys.stderr)

    if args.wide or (wanted and not args.long):
        print_wide(results, wanted, args.paths)
    else:
        print_long(results, wanted, args.paths)


if __name__ == "__main__":
    main()
