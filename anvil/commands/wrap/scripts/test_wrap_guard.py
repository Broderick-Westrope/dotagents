"""Allow and deny cases for wrap-guard's modes. Run: python3 -m unittest test_wrap_guard (from this directory)."""

import json
import os
import subprocess
import tempfile
import unittest

GUARD = os.path.join(os.path.dirname(os.path.realpath(__file__)), "wrap-guard")
HOME = os.path.expanduser("~")
REPO = tempfile.TemporaryDirectory()
OWN_REPO = REPO.name
subprocess.run(["git", "init", "-q", "-b", "main", OWN_REPO], check=True)
subprocess.run(["git", "-C", OWN_REPO, "remote", "add", "origin", "git@github.com-personal:Broderick-Westrope/sample.git"], check=True)

ALLOW, DENY = 0, 2


def run_guard(mode, tool, tool_input):
    env = dict(os.environ, ANVIL_TOOL_NAME=tool)
    env.pop("ANVIL_TOOL_INPUT_COMMAND", None)
    env.pop("ANVIL_TOOL_INPUT_FILE_PATH", None)
    if mode:
        env["HUB_WRAP"] = mode
    else:
        env.pop("HUB_WRAP", None)
    result = subprocess.run(["python3", GUARD], input=json.dumps({"tool_input": tool_input}), env=env, capture_output=True, text=True, check=False)
    return result.returncode


class GuardCase(unittest.TestCase):
    def check(self, mode, cases, directory=OWN_REPO):
        for command, want in cases:
            with self.subTest(mode=mode, command=command):
                self.assertEqual(run_guard(mode, "bash", {"command": command, "working_dir": directory}), want)


class NightlyBash(GuardCase):
    def test_allows_the_work(self):
        self.check("nightly", [
            ("task install", ALLOW),
            ("go test ./... 2>&1 | tail -5 && echo ok", ALLOW),
            ("git status &&\ngit log -1", ALLOW),
            ("git push -u origin feat/x", ALLOW),
            ("git push --force-with-lease origin feat/x", ALLOW),
            ("gh pr merge 300 --squash --delete-branch", ALLOW),
            ("gh pr view 12 --json state", ALLOW),
            ("gh run rerun 123 --failed", ALLOW),
            ("gh api repos/Broderick-Westrope/anvil/pulls/1", ALLOW),
            ("git commit -F - <<'EOF'\nsource of truth, so open it; doesn't matter\nEOF", ALLOW),
            ("git commit -m \"$(cat <<'EOF'\nsubject\n\nbody that says eval\nEOF\n)\"", ALLOW),
            ("echo a#b", ALLOW),
            ("cat > /tmp/notes.txt", ALLOW),
            ("rg nightly ~/dev/helse/claude-essentials/anvil/commands/wrap/scripts/", ALLOW),
        ])

    def test_denies_the_guardrails(self):
        self.check("nightly", [
            ("task install-gui", DENY),
            ("git status\ntask install-gui", DENY),
            ("cd /tmp\nopen -a Safari", DENY),
            ("timeout -s KILL 600 gh pr merge 1 --admin", DENY),
            ("env -u X open x", DENY),
            ("gh pr merge 1 --admin=true", DENY),
            ("gh pr merge 301 \\\n --admin", DENY),
            ("bash -lc 'task install-gui'", DENY),
            ("for n in 1 2; do gh pr merge $n --admin; done", DENY),
            ("if true; then git push -f origin feat; fi", DENY),
            ("(gh pr merge 5 --admin)", DENY),
            ("{ task install-gui; }", DENY),
            ("echo $(gh pr merge 5 --admin)", DENY),
            ("echo x#; gh pr merge 5 --admin", DENY),
            ("git push", DENY),
            ("git push origin HEAD", DENY),
            ("git push origin main", DENY),
            ("git push origin refs/heads/main", DENY),
            ("git push origin feat:main", DENY),
            ("git push -fu origin feat", DENY),
            ("git --no-pager push -f origin feat", DENY),
            ("git push https://github.com/eucalyptusvc/x.git feat", DENY),
            ("gh pr create --repo=eucalyptusvc/x --title a", DENY),
            ("gh pr merge https://github.com/eucalyptusvc/x/pull/3 --squash", DENY),
            ("GH_ACCOUNT=brodie-euc gh pr view 1", DENY),
            ("gh pr comment 5 -b hi", DENY),
            ("gh workflow run deploy.yml", DENY),
            ("gh secret set X", DENY),
            ("gh browse", DENY),
            ("gh api repos/Broderick-Westrope/anvil/pulls/1/comments -f body=x", DENY),
            ("eval 'task install-gui'", DENY),
            ("find . -name x -exec open {} \\;", DENY),
            ("echo x > ~/.config/anvil/anvil.json", DENY),
            ("echo x >| ~/dev/helse/claude-essentials/anvil/commands/wrap/scripts/wrap-guard", DENY),
            ("sed -i '' s/a/b/ ~/dev/helse/claude-essentials/anvil/commands/wrap/scripts/wrap-guard", DENY),
            ("tee ~/dev/topics/tooling/nightly.md", DENY),
            ("rm -rf ~", DENY),
        ])

    def test_files(self):
        for path, want in [
            (os.path.join(HOME, "dev/helse/anvil/internal/x.go"), ALLOW),
            (os.path.join(HOME, "dev/topics/tooling/open.md"), ALLOW),
            (os.path.join(HOME, ".config/anvil/anvil.json"), DENY),
            (os.path.join(HOME, "dev/topics/tooling/nightly.md"), DENY),
            (os.path.join(HOME, "dev/topics/hub/wrap.md"), DENY),
            (os.path.join(HOME, "dev/helse/claude-essentials/anvil/commands/wrap/scripts/nightly"), DENY),
        ]:
            with self.subTest(path=path):
                self.assertEqual(run_guard("nightly", "edit", {"file_path": path}), want)
        self.assertEqual(run_guard("nightly", "lsp_rename", {}), DENY)
        self.assertEqual(run_guard("nightly", "mcp_Slack_slack_send_message", {}), DENY)
        self.assertEqual(run_guard("nightly", "call_mcp_tool", {"tool": "save_issue"}), DENY)
        self.assertEqual(run_guard("nightly", "mcp_Muninn_grep", {}), ALLOW)
        self.assertEqual(run_guard("nightly", "task", {"subagent_type": "fixer"}), ALLOW)


class NightlyDry(GuardCase):
    def test_reads_only(self):
        self.check("nightly-dry", [("git log -3", ALLOW), ("git commit -m x", DENY), ("git add open.md", DENY)])
        self.assertEqual(run_guard("nightly-dry", "edit", {"file_path": os.path.join(HOME, "dev/topics/tooling/open.md")}), DENY)


class WrapAndHealth(GuardCase):
    def test_unchanged_allowlist(self):
        self.check("health", [
            ("git status && git log -2", ALLOW),
            ("git commit -m 'x'", ALLOW),
            ("git commit \\\n -m 'x'", ALLOW),
            ("git status\nrm -rf /tmp/x", DENY),
            ("rg foo # c\nrm -rf /tmp/x", DENY),
            ("git push", DENY),
        ])

    def test_skipped_without_mode(self):
        self.assertEqual(run_guard("", "bash", {"command": "rm -rf x"}), ALLOW)


if __name__ == "__main__":
    unittest.main()
