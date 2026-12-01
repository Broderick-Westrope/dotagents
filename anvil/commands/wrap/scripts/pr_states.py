#!/usr/bin/env python3
"""Print the live GitHub state of every PR the given Markdown files name, one per line:

  <owner>/<repo>#<n>  <STATE> [draft] [mergedAt] <reviewDecision>

A lookup that fails prints gh's error, or a lowercase reason such as
`unknown (gh timed out after 60s)`, in place of the state.

A health check runs it on the files that track PRs. It finds full PR URLs and
short `repo#123` refs; short refs are looked up under DEFAULT_OWNER.

  pr_states.py <file>...
"""

import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

DEFAULT_OWNER = "eucalyptusvc"
URL = re.compile(r"github\.com/([A-Za-z0-9._-]+)/([A-Za-z0-9._-]+)/pull/(\d+)")
SHORT = re.compile(r"(?<![\w/.-])([a-z][a-z0-9.-]*[a-z0-9])#(\d+)\b")
NOT_REPOS = {"stack", "wave"}
GH_TIMEOUT = 60
JQ = '[.state,(if .isDraft then "draft" else "" end),(.mergedAt//""),.reviewDecision]|join(" ")'


def refs(paths):
    found = set()
    for path in paths:
        try:
            text = open(path).read()
        except OSError as error:
            print("{}: {}".format(path, error), file=sys.stderr)
            continue
        found.update((owner, repo, int(number)) for owner, repo, number in URL.findall(text))
        found.update((DEFAULT_OWNER, repo, int(number)) for repo, number in SHORT.findall(text) if repo not in NOT_REPOS)
    return sorted(found)


def state(owner, repo, number):
    try:
        result = subprocess.run(
            ["gh", "pr", "view", str(number), "-R", "{}/{}".format(owner, repo), "--json", "state,isDraft,mergedAt,reviewDecision", "--jq", JQ],
            capture_output=True, text=True, check=False, timeout=GH_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return "unknown (gh timed out after {}s)".format(GH_TIMEOUT)
    except OSError as error:
        return "unknown ({})".format(error)
    output = (result.stdout or result.stderr).strip().splitlines()
    return output[0] if output else "no output"


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    found = refs(sys.argv[1:])
    with ThreadPoolExecutor(max_workers=8) as pool:
        states = pool.map(lambda ref: state(*ref), found)
        for (owner, repo, number), line in zip(found, states):
            print("{}/{}#{}  {}".format(owner, repo, number, line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
