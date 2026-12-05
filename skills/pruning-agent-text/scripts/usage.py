#!/usr/bin/env python3
"""Count skill loads and command invocations from local agent session history.

Sources:
  anvil        ~/.local/share/anvil/anvil.db (or ANVIL_GLOBAL_DATA/anvil.db)
  claude-code  ~/.claude/projects/*/*.jsonl

Prints one tab-separated row per name: kind, name, calls, sessions, last used,
source. Only top-level sessions count for commands; skill loads include
subagents and are reported separately so preload-heavy agents don't hide.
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


class Tally:
    def __init__(self):
        self.calls = collections.Counter()
        self.sessions = collections.defaultdict(set)
        self.last = {}

    def add(self, key, session, when):
        self.calls[key] += 1
        self.sessions[key].add(session)
        if when and when > self.last.get(key, 0):
            self.last[key] = when


def seconds(value):
    if not value:
        return 0
    return value / 1000 if value > 1e11 else value


def skill_from_view(raw_input):
    try:
        args = json.loads(raw_input) if isinstance(raw_input, str) else raw_input
    except json.JSONDecodeError:
        return None
    if not isinstance(args, dict):
        return None
    if args.get("skill_name"):
        return args["skill_name"]
    path = args.get("file_path", "")
    if path.endswith("/SKILL.md"):
        return os.path.basename(os.path.dirname(path))
    return None


def anvil(tally, since):
    data = os.environ.get("ANVIL_GLOBAL_DATA", os.path.expanduser("~/.local/share/anvil"))
    path = os.path.join(data, "anvil.db")
    if not os.path.exists(path):
        print(f"anvil: no database at {path}", file=sys.stderr)
        return
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    rows = db.execute(
        "select m.session_id, m.role, m.created_at, m.parts, coalesce(s.parent_session_id, '') "
        "from messages m join sessions s on s.id = m.session_id "
        "where m.role in ('user', 'assistant')"
    )
    for session, role, created, parts, parent in rows:
        when = seconds(created)
        if when < since:
            continue
        try:
            decoded = json.loads(parts)
        except json.JSONDecodeError:
            continue
        for part in decoded:
            data = part.get("data") or {}
            if role == "assistant" and part.get("type") == "tool_call" and data.get("name") == "view":
                name = skill_from_view(data.get("input"))
                if name:
                    tally.add(("skill", name, "subagent" if parent else "top"), session, when)
            if role == "user" and part.get("type") == "text" and not parent:
                text = data.get("text", "")
                names = set(COMMAND_EXPANSION.findall(text))
                match = LEADING_SLASH.match(text)
                if match:
                    names.add(match.group(1))
                for name in names:
                    tally.add(("command", name, "top"), session, when)


def claude_code(tally, since):
    # Claude Code prunes transcripts after about 30 days, but history.jsonl
    # keeps every typed prompt, so commands come from there.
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
                match = LEADING_SLASH.match(entry.get("display", ""))
                if match:
                    tally.add(("command", match.group(1).split(":")[-1], "top"), f"{entry.get('project')}@{when}", when)
    for path in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
        if os.path.getmtime(path) < since:
            continue
        session = os.path.basename(path)
        with open(path, errors="replace") as handle:
            for line in handle:
                if '"Skill"' not in line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                when = 0
                stamp = entry.get("timestamp")
                if isinstance(stamp, str):
                    try:
                        when = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
                    except ValueError:
                        when = 0
                if when and when < since:
                    continue
                scope = "subagent" if entry.get("isSidechain") else "top"
                content = (entry.get("message") or {}).get("content")
                if isinstance(content, list):
                    for block in content:
                        if block.get("type") == "tool_use" and block.get("name") == "Skill":
                            name = (block.get("input") or {}).get("skill", "")
                            if name:
                                tally.add(("skill", name.split(":")[-1], scope), session, when)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", choices=["anvil", "claude-code", "all"], default="all")
    parser.add_argument("--since", help="ISO date; default is all history")
    parser.add_argument("--names", help='file of "skill <name>" or "command <name>" lines; report only these, including zeros')
    args = parser.parse_args()

    since = datetime.datetime.fromisoformat(args.since).timestamp() if args.since else 0
    sources = ["anvil", "claude-code"] if args.source == "all" else [args.source]
    tallies = {}
    for source in sources:
        tally = Tally()
        (anvil if source == "anvil" else claude_code)(tally, since)
        tallies[source] = tally

    wanted = set()
    if args.names:
        with open(args.names) as handle:
            for line in handle:
                fields = line.split()
                if len(fields) == 2 and fields[0] in ("skill", "command"):
                    wanted.add((fields[0], fields[1]))

    print("kind\tname\tscope\tcalls\tsessions\tlast_used\tsource")
    for source, tally in tallies.items():
        keys = set(tally.calls)
        for kind, name in wanted:
            if not any(key[0] == kind and key[1] == name for key in keys):
                keys.add((kind, name, "top"))
        for key in sorted(keys, key=lambda item: (item[0], -tally.calls[item], item[1], item[2])):
            if wanted and (key[0], key[1]) not in wanted:
                continue
            last = tally.last.get(key)
            when = datetime.date.fromtimestamp(last).isoformat() if last else "never"
            print(f"{key[0]}\t{key[1]}\t{key[2]}\t{tally.calls[key]}\t{len(tally.sessions[key])}\t{when}\t{source}")


if __name__ == "__main__":
    main()
