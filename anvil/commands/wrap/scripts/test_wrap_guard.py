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


def run_guard(mode, tool, tool_input, stderr=None):
    env = dict(os.environ, ANVIL_TOOL_NAME=tool)
    env.pop("ANVIL_TOOL_INPUT_COMMAND", None)
    env.pop("ANVIL_TOOL_INPUT_FILE_PATH", None)
    if mode:
        env["HUB_WRAP"] = mode
    else:
        env.pop("HUB_WRAP", None)
    result = subprocess.run(["python3", GUARD], input=json.dumps({"tool_input": tool_input}), env=env, capture_output=True, text=True, check=False)
    if stderr is not None:
        stderr.append(result.stderr)
    return result.returncode


class GuardCase(unittest.TestCase):
    def check(self, mode, cases, directory=OWN_REPO):
        for case in cases:
            command, want = case[0], case[1]
            with self.subTest(mode=mode, command=command):
                errors = []
                self.assertEqual(run_guard(mode, "bash", {"command": command, "working_dir": directory}, errors), want, errors)
                if len(case) > 2:
                    self.assertIn(case[2], errors[0])


class NightlyBash(GuardCase):
    def test_allows_the_work(self):
        self.check("nightly", [
            ("task install", ALLOW),
            ("go test ./... 2>&1 | tail -5 && echo ok", ALLOW),
            ("git status &&\ngit log -1", ALLOW),
            ("git push -u origin feat/x", ALLOW),
            ("git push --force-with-lease origin feat/x", ALLOW),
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
            ("gh pr merge 300 --squash --delete-branch", DENY, "checks"),
            ("echo \" #\" ; gh pr merge 5 --admin", DENY, "--admin"),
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
            ("rm -rf ~", DENY, "writing ~"),
            ("git push origin 2>&1", DENY, "from main"),
            ("git push -u origin 2>&1 | tail -3", DENY, "from main"),
            ("git push origin :feature", DENY, "delete refspec"),
            ("git push origin +feat", DENY, "force"),
            ("cat <<< x\ngit push origin main", DENY, "main"),
            ("echo \"x << y\"\ngh pr merge 5 --admin", DENY, "--admin"),
            ("bash <<'EOF'\ntask install-gui\nEOF", DENY, "install-gui"),
            ("env -i gh pr merge 5 --admin", DENY, "--admin"),
            ("caffeinate -i task install-gui", DENY, "install-gui"),
            ("gh pr merge 5 --auto --squash", DENY, "--auto"),
            ("cd " + os.path.join(HOME, "dev/helse/claude-essentials/anvil/commands/wrap/scripts") + " && echo x > wrap-guard", DENY, "guardrails"),
            ("cd ~/dev/topics/tooling && sed -i '' s/a/b/ nightly.md", DENY, "guardrails"),
            ("cd ~/dev/topics/tooling && cp /tmp/x nightly.md", DENY, "guardrails"),
            ("cd ~/.config/anvil && echo x > anvil.json", DENY, "anvil.json"),
            ("echo x > $HOME/.config/anvil/anvil.json", DENY, "anvil.json"),
            ("tee ~/Library/LaunchAgents/x.plist", DENY, "LaunchAgents"),
            ("cp open.md /Users/Shared/open.md", DENY, "Shared"),
            ("rm -rf ~/dev/topics/tooling", DENY, "repository"),
            ("git branch -D feat/old", DENY, "branch"),
            ("git reflog expire --all", DENY, "history"),
            ("wtp remove --force-branch feat/x", DENY, "forced"),
        ])

    def test_pr_create_owner_comes_from_the_repo_not_the_body(self):
        work = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", work], check=True)
        subprocess.run(["git", "-C", work, "remote", "add", "origin", "git@github.com:eucalyptusvc/sample.git"], check=True)
        self.check("nightly", [("gh pr create --title x --body \"see https://github.com/Broderick-Westrope/anvil/pull/301\"", DENY, "own repos")], directory=work)
        self.check("nightly", [("gh pr create --title x --body \"see https://github.com/charmbracelet/fantasy/pull/3\"", ALLOW)])

    def test_discards_need_a_clean_tree(self):
        self.check("nightly", [("git reset --hard origin/main", ALLOW), ("git clean -fd", ALLOW)])
        dirty = os.path.join(OWN_REPO, "dirty.txt")
        with open(dirty, "w") as handle:
            handle.write("x")
        try:
            self.check("nightly", [("git reset --hard", DENY, "uncommitted"), ("git clean -fd", DENY, "uncommitted"), ("git checkout -- .", DENY, "uncommitted"), ("git checkout dirty.txt", DENY, "uncommitted"), ("git checkout -b feat/y", ALLOW), ("git status", ALLOW)])
        finally:
            os.remove(dirty)

    def test_agent_shapes_still_work(self):
        self.check("nightly", [
            ("cd " + OWN_REPO + " && git push -u origin feat/x 2>&1 | tail -20", ALLOW),
            ("# run the tests\ngo test ./... # it's quick", ALLOW),
            ("git commit -m \"$(cat <<'EOF'\nFix it\n\nIt's done.\nEOF\n)\"", ALLOW),
            ("mkdir -p /tmp/x && cp a.txt /tmp/x/", ALLOW),
            ("go build -o /dev/null ./... > /tmp/build.log 2>&1", ALLOW),
            ("path=\"$(git rev-parse --show-toplevel)\" && git -C \"$path\" status", ALLOW),
            ("git commit -m \"$(cat <<'EOF'\nUse `foo` and $(bar)\nEOF\n)\"", ALLOW),
            ("git commit -m \"$(cat <<'EOF'\nUse `gh pr merge`, not `gh pr merge --auto`\nEOF\n)\"", ALLOW),
            ("git commit -m \"Fix\n\nCloses #12\n# heading\"", ALLOW),
            ("rg -n \"foo|bar\" . && cat > /tmp/x <<'EOF'\nhi\nEOF", ALLOW),
            ("sed -i '' 's/foo$/bar/' /tmp/main.go", ALLOW),
            ("sed -i '' -e 's/a/b/' /tmp/main.go", ALLOW),
            ("export GOFLAGS=-count=1 && go test ./...", ALLOW),
            ("python3 - <<'EOF'\nopen('/tmp/x','w').write('y')\nEOF", ALLOW),
        ])

    def test_substitutions_and_heredocs_are_checked(self):
        self.check("nightly", [
            ("cd \"$(git rev-parse --show-toplevel)\" && task install-gui", DENY, "install-gui"),
            ("x=$(gh pr merge 5 --admin)", DENY, "--admin"),
            ("cat > /tmp/r.md <<EOF\nInstall: `task install-gui`\nEOF", DENY, "install-gui"),
            ("cd /tmp && bash <<'EOF'\ngit push --force origin x\nEOF", DENY, "force"),
            ("export GH_ACCOUNT=brodie-euc", DENY, "protected"),
            ("gh pr create -Reucalyptusvc/skills --title x --body y", DENY, "own repos"),
            ("gh pr merge 1 --squash && gh pr merge 2 --squash", DENY, "one merge"),
            ("rm -rf '" + os.path.dirname(os.path.dirname(GUARD)) + "'", DENY, "guardrails"),
            ("cp /tmp/nightly.md ~/dev/topics/tooling/", DENY, "nightly.md"),
            ("sed -i '' 's/a/b/' ~/dev/topics/tooling/nightly.md", DENY, "guardrails"),
            ("cat <<EOF\nIt's $(task install-gui)\nEOF", DENY, "install-gui"),
            ("echo \"$(cat <<'EOF' && task install-gui\nmessage\nEOF\n)\"", DENY, "install-gui"),
            ("gh -R Broderick-Westrope/a pr merge 12 && gh -R Broderick-Westrope/b pr merge 13", DENY, "one merge"),
            ("cd \"$(wtp cd feat/x)\" && git checkout tracked.txt", DENY, "couldn't find"),
        ])

    def test_folder_holding_a_repo(self):
        parent = tempfile.mkdtemp()
        os.makedirs(os.path.join(parent, "project", ".git"))
        self.check("nightly", [("rm -rf " + parent, DENY, "repository"), ("mv " + parent + " /tmp/elsewhere", DENY, "repository"), ("rm -rf " + os.path.join(parent, "project", "x"), ALLOW)])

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
        self.assertEqual(run_guard("nightly", "call_mcp_tool", {"server": "slack", "tool": "slack_add_list_comment"}), DENY)
        self.assertEqual(run_guard("nightly", "call_mcp_tool", {"server": "linear", "tool": "get_issue"}), ALLOW)
        self.assertEqual(run_guard("nightly", "task", {"subagent_type": "fixer"}), ALLOW)


class NightlyDry(GuardCase):
    def test_reads_only(self):
        self.check("nightly-dry", [("git log -3", ALLOW), ("git commit -m x", DENY), ("git add open.md", DENY), ("python3 '" + os.path.join(os.path.dirname(GUARD), "new_topic.py") + "' x", DENY), ("python3 '" + os.path.join(os.path.dirname(GUARD), "table_check.py") + "' open.md", ALLOW)])
        self.assertEqual(run_guard("nightly-dry", "edit", {"file_path": os.path.join(HOME, "dev/topics/tooling/open.md")}), DENY)


class WrapAndHealth(GuardCase):
    def test_posting_mcp_tools(self):
        self.assertEqual(run_guard("wrap", "call_mcp_tool", {"server": "slack", "tool": "slack_add_list_comment"}), DENY)

    def test_unchanged_allowlist(self):
        self.check("health", [
            ("git status && git log -2", ALLOW),
            ("git commit -m 'x'", ALLOW),
            ("git commit \\\n -m 'x'", ALLOW),
            ("git status\nrm -rf /tmp/x", DENY),
            ("rg foo # c\nrm -rf /tmp/x", DENY),
            ("# note\ngit status", ALLOW),
            ("git commit -m \"Fix\n\nCloses #12\"", ALLOW),
            ("git push", DENY),
        ])

    def test_skipped_without_mode(self):
        self.assertEqual(run_guard("", "bash", {"command": "rm -rf x"}), ALLOW)


if __name__ == "__main__":
    unittest.main()
