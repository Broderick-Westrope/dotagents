# /wrap scripts

The machinery behind `/wrap` and `/health-check`. The personal half lives in the hub (`$WRAP_HUB`, default `~/dev/topics/hub`): `wrap.md`, the procedure every wrap-up follows, `health-check.md`, the procedure every topic health check follows, plus `state/` and `reports/`. Everything here is the same whichever notes you wrap into.

| Script | When | What it does |
|---|---|---|
| `wrap-launch` | `/wrap` runs it | Detaches, waits for the session's turn to end, closes the herdr tab, then continues the session with `anvil run --session` so the wrap-up has the whole conversation and a warm prompt cache. Closing the tab kills the window, so it then dismisses the session's recovery record (`anvil session recover --clear <id>`, Anvil#174) to keep it off `anvil session recover`. `--close-only` just closes the tab and records the wrap, after a wrap-up run in the session |
| `sweep` | `/today` starts it through `detach` when its dry run finds leftovers | Wraps top-level sessions idle 3h+ whose activity the ledger hasn't covered, from a text-only transcript extract, in a fresh session each. Also wraps an Anvil chief's unclosed leads the same way (read only: it never resumes or closes a lead), skipping leads with an open or proposed question and needing only one user turn from them; the chief's own session is skipped. Skips other subagent, workflow, benchmark and `/tmp` sessions, sessions under 6 messages or 2 user turns, and sessions whose last turn asked to record things in the topic docs. At most 12 a night; a second sweep waits for the first to finish, so it sees the first one's ledger rows (a second health check just exits, since the first covers the same topics) |
| `health-check` | Nightly, 01:00, and from `/today` when the night's run couldn't sign | Runs `health-check.md` on each topic folder (a git repo with an entry file under the hub's parent) with commits since its last check, in a fresh session each, at most once per 20h per topic. First makes a signed probe commit; when 1Password is locked it changes nothing and leaves the topics for `/today`. `--dry-run` lists due topics, `--topic NAME` checks one now |
| `nightly` | Nightly, 23:00 (starts only 23:00-00:59, so a run launchd catches up on wake in the morning does nothing) | One fresh session that follows the tooling topic's `nightly.md` (`NIGHTLY_PROCEDURE`): works the Tonight list, opens PRs on Brodie's own repos, merges green and reviewed ones, runs `task install`, writes `reports/<date> Nightly.md`. Under the guard's `nightly` mode; stops the run (SIGINT, then SIGKILL) at $150 of session spend, when spend can't be read for 5 minutes, at 06:30, or when the script itself is stopped. `gh` runs as `Broderick-Westrope` only (`GH_ACCOUNT`), so the run never holds the work token. Skips the night when commits can't be signed or the preflight fails: `go` (in the Anvil repo) and `task` on the job's PATH (mise shims added), `gh` signed in as `Broderick-Westrope`, and an installed `anvil` built from `DENY_RULES_COMMIT` or later, which keeps deny rules in unattended runs. The 01:00 health check skips the tooling topic while it runs. `--dry-run` checks everything and runs a short read-only session under `nightly-dry` with a $3 cap; `--print` shows the prompt |
| `detach` | `/today`, around the sweep and the health check | Runs the commands it's given one after another in a detached process, so they outlive the `/today` session (an Anvil background job dies with its session). Its log, `logs/detach-<date>.log`, records each command's exit and its stray output; each command still writes its own log |
| `test_wrap_guard.py` | After changing the guard: `python3 -m unittest test_wrap_guard` here | Allow and deny cases for every guard mode |
| `pr_states.py`, `table_check.py` | Health checks run them | The live state of every PR some Markdown files name, and Markdown table rows whose cell count is off |
| `new_topic.py` | A wrap-up or session starting a topic | Makes an empty topic repo: `.gitignore`, stub `CLAUDE.md`, `AGENTS.md` symlink, nothing committed |
| `weekly` | Mondays, 04:00 | One fresh session: `mining-corrections` in bulk, wrap-up quality, health-check results and their open Decisions, hub health, merge and split proposals for topics, and inbox proposals, written to `$WRAP_HUB/reports/weekly-<date>.md`. Its `Do now` and `Inbox` sections are what Brodie sees, through `/today` on Mondays |
| `wrap-guard` | Every tool call, subagents' included (`"subagents": true`); acts only when `HUB_WRAP` is set, and otherwise prints `{"skipped": true}` so Anvil shows the run as skipped (`□`) rather than executed | Non-interactive runs auto-approve every permission prompt, so this allows only reads, `git add <path>` and `git commit`, the Python scripts in this directory, and edits inside `$WRAP_WRITABLE` (default `~/dev/topics:~/vaults/personal`). Health checks may also `git rm` and `git mv` absolute paths there without `--force`. Everything else is denied, including destructive git, shell redirects, writes through `gh` or MCP, and delegation beyond @explorer and @librarian. The nightly run (`nightly`) gets a denylist instead, on top of the user's `deny` rules, which Anvil keeps in auto-approved runs: no `task install-gui`, `open`, `osascript` or `launchctl`, no `--admin` merges, force pushes or pushes to `main`, no `gh` writes outside `Broderick-Westrope` repos, no comments, reviews or issues, no posting MCP tools, and edits only under `~/dev`, the wtp worktrees, the vault and `/tmp`. Its dry run (`nightly-dry`) gets the read list without commits or edits |
| `install` | Once, and after changing jobs | Adds the guard to `~/.config/anvil/anvil.json` (with a backup) and writes and loads the launchd jobs, all pointing at this directory, so run it from the checkout Anvil loads. `--uninstall` removes both |
| `hublib.py` | | Shared helpers: paths, the ledger, notifications, `anvil run` |

Only the weekly review, the nightly health checks and the nightly tooling run are scheduled (launchd runs a missed job on next wake). launchd doesn't read shell profiles, so run `install` from a shell with `GIT_CONFIG_GLOBAL` set when the signing config lives there; without it every job's signing probe fails. The sweep runs while Brodie is at the laptop, so commits are signed normally and a clash with a live session is visible. The health checks commit only after a signing probe passes, and skip files with uncommitted changes.

## State in the hub

`$WRAP_HUB/state/` (keep it out of git):

- `ledger.tsv`: one row per wrap (`session_id`, `wrapped_at` epoch seconds, `mode` wrap/here/sweep, `status` ok (something was committed, or nothing needed recording), partial (exited cleanly but committed nothing; retried), failed:N, skipped-small or skipped-manual, summary). The sweep treats a session as covered up to its latest ok or skipped row; activity after that gets wrapped again.
- `health.tsv`: one row per topic health check (`topic`, `checked_at`, `status` ok/partial/failed:N, `summary`, the run's report line). A topic's last check is the later of its newest ok row and its newest `health:` commit.
- `logs/`: one log per wrap, per night and per week, plus launchd's own output.
- `extracts/<date>/`: the transcripts the sweep fed to each wrap-up.
- `runs/`: the working directory for sweep, health-check and weekly sessions, so the sweep never wraps its own runs.

## Running by hand

```bash
scripts/sweep --dry-run          # what the next sweep would wrap
scripts/sweep --limit 1          # wrap one session now
scripts/health-check --dry-run   # which topics are due a health check
scripts/nightly --dry-run        # check the nightly run can start, read-only, $3 cap
launchctl kickstart gui/$(id -u)/dev.brodie.hub.nightly   # the real job in launchd's environment (outside 23:00-00:59 it only logs)
scripts/weekly --print           # the weekly prompt
launchctl kickstart gui/$(id -u)/dev.brodie.hub.weekly   # run the weekly job now
```
