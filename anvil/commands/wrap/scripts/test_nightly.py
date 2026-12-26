"""Tests for the nightly runner's pure parts. Run: python3 -m unittest test_nightly (from this directory)."""

import os
import runpy
import sqlite3
import subprocess
import time
import unittest

NIGHTLY = runpy.run_path(os.path.join(os.path.dirname(os.path.realpath(__file__)), "nightly"), run_name="nightly_test")


def at(year, month, day, hour, minute):
    return time.mktime((year, month, day, hour, minute, 0, 0, 0, -1))


class Deadline(unittest.TestCase):
    def test_next_morning(self):
        self.assertEqual(NIGHTLY["deadline_after"](at(2026, 12, 22, 23, 0)), at(2026, 12, 23, 6, 30))

    def test_after_midnight(self):
        self.assertEqual(NIGHTLY["deadline_after"](at(2026, 12, 23, 0, 30)), at(2026, 12, 23, 6, 30))

    def test_month_end(self):
        self.assertEqual(NIGHTLY["deadline_after"](at(2026, 12, 31, 23, 0)), at(2027, 1, 1, 6, 30))


class ReportDate(unittest.TestCase):
    def test_evening_names_the_morning(self):
        self.assertEqual(NIGHTLY["report_date"](at(2026, 12, 22, 23, 0)), "2026-12-23")

    def test_after_midnight_names_today(self):
        self.assertEqual(NIGHTLY["report_date"](at(2026, 12, 23, 0, 30)), "2026-12-23")


class BuiltCommit(unittest.TestCase):
    def test_formats(self):
        parse = NIGHTLY["built_commit"]
        self.assertEqual(parse("anvil version v0.67.1-0.20261221142207-94c22392ce53"), "94c22392ce53")
        self.assertEqual(parse("anvil version v0.67.1-0.20261221142207-94c22392ce53+dirty"), "94c22392ce53")
        self.assertEqual(parse("anvil version v0.67.1-5-g94c22392c"), "94c22392c")
        self.assertEqual(parse("anvil version v0.67.1"), "")
        self.assertEqual(parse(""), "")


class SleptNote(unittest.TestCase):
    def test_awake_says_nothing(self):
        self.assertEqual(NIGHTLY["slept_note"](0.0, None), "")

    def test_names_length_and_start(self):
        note = NIGHTLY["slept_note"](6 * 3600 + 41 * 60 + 5, at(2026, 12, 22, 23, 33))
        self.assertEqual(note, "the Mac slept 6h41m during the run, from 23:33")


class SleptDuring(unittest.TestCase):
    def test_gap_boundaries(self):
        slept_during = NIGHTLY["slept_during"]
        for gap, want in ((60, 0.0), (179, 0.0), (180, 120), (959, 899)):
            self.assertEqual(slept_during(1000.0, 1000.0 + gap), want, gap)


class Power(unittest.TestCase):
    def test_battery_and_charge(self):
        power_state = NIGHTLY["power_state"]
        self.assertEqual(power_state("Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t69%; discharging; 3:10 remaining present: true"), (True, 69))
        self.assertEqual(power_state("Now drawing from 'AC Power'\n -InternalBattery-0 (id=1)\t100%; charged; 0:00 remaining present: true"), (False, 100))
        self.assertIsNone(power_state(None), "a failed probe keeps the last known state")
        self.assertIsNone(power_state(""))

    def test_lid(self):
        lid_sleeps = NIGHTLY["lid_sleeps"]
        self.assertTrue(lid_sleeps('  |   "AppleClamshellCausesSleep" = Yes\n  |   "AppleClamshellState" = Yes'))
        self.assertFalse(lid_sleeps('  |   "AppleClamshellCausesSleep" = Yes\n  |   "AppleClamshellState" = No'))
        self.assertFalse(lid_sleeps('  |   "AppleClamshellCausesSleep" = No\n  |   "AppleClamshellState" = Yes'), "an external display keeps a shut Mac awake")
        self.assertFalse(lid_sleeps(""))

    def test_failed_probes_never_block(self):
        original = NIGHTLY["power_problem"].__globals__["subprocess"].run

        def broken(command, **kwargs):
            raise subprocess.TimeoutExpired(command, 30) if command[0] == "pmset" else OSError(command[0])

        NIGHTLY["power_problem"].__globals__["subprocess"].run = broken
        try:
            self.assertEqual(NIGHTLY["power_problem"](), ("", "battery, lid"))
        finally:
            NIGHTLY["power_problem"].__globals__["subprocess"].run = original


REAL_OAUTH_STDERR = (
    "\n=== 2026-12-24 23:25:44 anvil run (guard nightly, cap $150)\n"
    "01:03:44 the Mac was asleep for about 96 minutes\n01:03:44 spent $0.21\n"
    "          \n   ERROR  \n          \n"
    "  Agent processing failed: failed to start agent processing stream: retry error: unauthorized: POST                   \n"
    '  "https://api.anthropic.com/v1/messages": 401 Unauthorized (Request-ID: req_011CiLbfjwXmvEi3ebxkciuQ)                \n'
    '  {"type":"error","error":{"type":"authentication_error","message":"OAuth access token has expired. Re-authenticate to\n'
    '  continue."},"request_id":"req_011CiLbfjwXmvEi3ebxkciuQ"}.                                                           \n'
    "\n01:19:39 the Mac was asleep for about 14 minutes\n01:19:39 spent $0.21\n"
)


class StopReason(unittest.TestCase):
    def test_order_and_thresholds(self):
        stop = NIGHTLY["stop_reason"]
        self.assertEqual(stop(False, 10, 5.0, 150, 0, 100, 200, "nightly"), "", "on AC a low charge doesn't matter")
        self.assertEqual(stop(True, 16, 5.0, 150, 0, 100, 200, "nightly"), "")
        self.assertEqual(stop(True, 15, 5.0, 150, 0, 100, 200, "nightly"), "the Mac was unplugged and the battery fell to 15%")
        self.assertEqual(stop(True, None, 5.0, 150, 0, 100, 200, "nightly"), "", "an unknown charge never stops the run")
        self.assertEqual(stop(False, 100, 150.0, 150, 0, 100, 200, "nightly"), "spend cap $150 reached ($150.00)")
        self.assertEqual(stop(False, 100, 5.0, 150, 5, 100, 200, "nightly"), "spend unreadable for 5 minutes, so the cap couldn't be enforced")
        self.assertEqual(stop(False, 100, 5.0, 150, 0, 200, 200, "nightly"), "deadline 06:30 reached")
        self.assertEqual(stop(False, 100, 0.5, 3, 0, 200, 200, "nightly-dry"), "time limit reached")


class Unfinished(unittest.TestCase):
    def test_reasons(self):
        reason = NIGHTLY["unfinished_reason"]
        self.assertEqual(reason(0, "Nightly: merged two PRs", "", True), "")
        self.assertEqual(reason(1, "", "deadline 06:30 reached", True), "stopped by the nightly script: deadline 06:30 reached")
        self.assertEqual(reason(1, "", "", False), "the run failed (exit 1)")
        self.assertEqual(reason(0, "Third review pass.", "", False), "the run ended early without writing its report")
        self.assertEqual(reason(0, "Third review pass.", "", True), "the run ended early, without its closing `Nightly:` line")

    def test_closing_line(self):
        closing_line = NIGHTLY["closing_line"]
        self.assertEqual(closing_line("Wrote the report to /t/reports/2026-12-26 Nightly.md but was denied."), "Wrote the report to /t/reports/2026-12-26 Nightly.md but was denied.")
        self.assertEqual(closing_line("See the Nightly procedure.Third review pass."), "See the Nightly procedure.Third review pass.")
        self.assertEqual(closing_line("Recorded it.Nightly: merged #317 and #318; slice 2 half done."), "Nightly: merged #317 and #318; slice 2 half done.")
        self.assertEqual(closing_line("x\nNightly dry run: would take none"), "Nightly dry run: would take none")
        self.assertEqual(closing_line(""), "")
        quoted = "I'll end with a `Nightly:` line when done.Creating the report.Cancelled with no further work"
        self.assertFalse(closing_line(quoted).startswith("Nightly:"), "a quoted mention isn't the closing line")
        for mention in ('I will end with a "Nightly:" line.Creating the report.Cancelled with no further work', "Plan: finish with Nightly: when done.Creating the report.Cancelled"):
            self.assertFalse(closing_line(mention).startswith("Nightly:"), mention)
        self.assertEqual(closing_line("Merged #318 (State split). Nightly: two merged."), "Nightly: two merged.")
        self.assertEqual(closing_line("Report updated.Nightly: merged #317 (fixes tea.Msg handling); #318 open."), "Nightly: merged #317 (fixes tea.Msg handling); #318 open.")
        self.assertFalse(closing_line("Nightly: " + "x" * 900).startswith("Nightly:"))
        self.assertNotEqual(NIGHTLY["unfinished_reason"](0, closing_line("Updated 2026-12-26 Nightly.md."), "", True), "")

    def test_last_error_joins_the_wrapped_banner(self):
        self.assertEqual(
            NIGHTLY["last_error"](REAL_OAUTH_STDERR),
            'Agent processing failed: failed to start agent processing stream: retry error: unauthorized: POST '
            '"https://api.anthropic.com/v1/messages": 401 Unauthorized (Request-ID: req_011CiLbfjwXmvEi3ebxkciuQ) '
            '{"type":"error","error":{"type":"authentication_error","message":"OAuth access token has expired. Re-authenticate to '
            'continue."},"request_id":"req_011CiLbfjwXmvEi3ebxkciuQ"}.',
        )
        self.assertEqual(NIGHTLY["last_error"]("01:00:00 spent $1.00\n"), "")
        self.assertEqual(NIGHTLY["last_error"]("panic: tool failed\n01:00:00 spent $1.00\n"), "panic: tool failed")


class Reports(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        self.tmp = tempfile.TemporaryDirectory()
        topic = Path(self.tmp.name)
        self.env = {"GIT_CONFIG_GLOBAL": str(topic / "gitconfig"), "GIT_CONFIG_NOSYSTEM": "1"}
        (topic / "gitconfig").write_text("[user]\n\tname = t\n\temail = t@example.com\n[commit]\n\tgpgsign = false\n")
        self.old_env = {name: os.environ.get(name) for name in self.env}
        os.environ.update(self.env)
        subprocess.run(["git", "init", "-q", str(topic)], check=True)
        (topic / "reports").mkdir()
        self.topic = topic
        self.report = topic / "reports" / "2026-12-26 Nightly.md"

    def tearDown(self):
        for name, value in self.old_env.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        self.tmp.cleanup()

    def agent_report(self):
        self.report.write_text("# Nightly, 2026-12-26\n\n- **Changed:** anvil#317\n")

    def test_stub_with_error_and_commits(self):
        NIGHTLY["note_unfinished"](self.report, "the run failed (exit 1)", 0.21, "OAuth expired", "- abc123 T88: landed")
        text = self.report.read_text()
        self.assertTrue(text.startswith("# Nightly, 2026-12-26\n\n" + NIGHTLY["NOTE_OPEN"]))
        self.assertIn("**Run unfinished, the run failed (exit 1); spent about $0.** What follows may be partial; check open PRs and worktrees. Last error: OAuth expired", text)
        self.assertIn("- abc123 T88: landed", text)
        self.assertEqual(NIGHTLY["commit_report"](self.report, "Nightly: run unfinished"), "")
        log = subprocess.run(["git", "-C", str(self.topic), "log", "--format=%s"], capture_output=True, text=True).stdout.splitlines()
        self.assertEqual(log, ["Nightly: run unfinished"])

    def test_commit_failure_is_reported(self):
        self.report.write_text("x")
        self.assertEqual(NIGHTLY["commit_report"](self.report, "first"), "")
        failed = NIGHTLY["commit_report"](self.report, "nothing changed")
        self.assertTrue(failed.startswith("`commit -q` exited 1"), failed)

    def test_heading_after_blank_line_isnt_doubled(self):
        self.report.write_text("\n# Nightly, 2026-12-26\n\n- done\n")
        NIGHTLY["note_unfinished"](self.report, "r", 1, "", "")
        self.assertEqual(self.report.read_text().count("# Nightly"), 1)

    def test_orphan_marker_isnt_a_change(self):
        self.report.write_text("# Nightly, 2026-12-26\n\n" + NIGHTLY["NOTE_OPEN"] + "\n- done\n")
        self.assertFalse(NIGHTLY["drop_note"](self.report))

    def test_unreadable_commits_say_so(self):
        NIGHTLY["note_unfinished"](self.report, "the run failed (exit 1)", 0.0, "", None)
        self.assertIn("Couldn't read the topic's git log", self.report.read_text())

    def test_heads_the_runs_own_report(self):
        self.agent_report()
        NIGHTLY["note_unfinished"](self.report, "the run failed (exit 1)", 67.4, "401", "")
        text = self.report.read_text()
        self.assertTrue(text.startswith("# Nightly, 2026-12-26\n\n" + NIGHTLY["NOTE_OPEN"] + "\n**Run unfinished, the run failed (exit 1)"))
        self.assertIn("Last error: 401", text)
        self.assertNotIn(NIGHTLY["STUB_LINE"], text)
        self.assertTrue(text.endswith("- **Changed:** anvil#317\n"))

    def test_second_attempt_replaces_not_stacks(self):
        self.agent_report()
        NIGHTLY["note_unfinished"](self.report, "first", 1, "", "")
        NIGHTLY["note_unfinished"](self.report, "second", 2, "", "")
        text = self.report.read_text()
        self.assertEqual(text.count("**Run unfinished"), 1)
        self.assertIn("**Run unfinished, second;", text)

    def test_agent_edits_an_earlier_stub_in_place(self):
        NIGHTLY["note_unfinished"](self.report, "first", 1, "", "")
        self.report.write_text(self.report.read_text() + "\n- **Changed:** anvil#1\n")
        NIGHTLY["note_unfinished"](self.report, "second", 2, "", "")
        text = self.report.read_text()
        self.assertIn("- **Changed:** anvil#1", text, "the agent's work survives")
        self.assertNotIn(NIGHTLY["STUB_LINE"], text)
        self.assertNotIn("first", text)

    def test_finished_run_drops_old_note(self):
        NIGHTLY["note_skipped"](self.report, "preflight failed: x")
        self.report.write_text(self.report.read_text() + "- **Changed:** anvil#317\n")
        self.assertTrue(NIGHTLY["drop_note"](self.report))
        self.assertEqual(self.report.read_text(), "# Nightly, 2026-12-26\n\n- **Changed:** anvil#317\n")
        self.assertFalse(NIGHTLY["drop_note"](self.report))

    def test_skip_note(self):
        self.assertTrue(NIGHTLY["note_skipped"](self.report, "the Mac is on battery (69%); plug it in"))
        self.assertIn("**Run skipped: the Mac is on battery (69%); plug it in.**", self.report.read_text())
        self.agent_report()
        self.assertFalse(NIGHTLY["note_skipped"](self.report, "again"), "a report the run wrote is left alone")


class Notify(unittest.TestCase):
    def test_failing_notifier_never_raises(self):
        hublib = NIGHTLY["hublib"]
        original = hublib.subprocess.run
        tried = []

        def failing(command, **kwargs):
            tried.append(command[0])
            raise subprocess.TimeoutExpired(command, 10) if command[0] == "herdr" else FileNotFoundError(command[0])

        hublib.subprocess.run = failing
        original_exists = hublib.os.path.exists
        hublib.os.path.exists = lambda path: True
        try:
            hublib.notify("title", "body")
        finally:
            hublib.subprocess.run = original
            hublib.os.path.exists = original_exists
        self.assertEqual(tried, ["herdr", "osascript"])


class RunCost(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("create table sessions (id text, parent_session_id text, working_dir text, created_at integer, cost real, cost_rolled_up real)")
        self.started = int(time.time())
        run_dir = str(NIGHTLY["RUN_DIR"])
        self.conn.executemany("insert into sessions values (?, ?, ?, ?, ?, ?)", [
            ("root", None, run_dir, self.started, 10.0, 0),
            ("done-child", "root", run_dir, self.started, 4.0, 4.0),
            ("running-child", "root", run_dir, self.started, 2.0, 0),
            ("grandchild", "running-child", run_dir, self.started, 0.5, 0),
            ("other-run", None, "/elsewhere", self.started, 99.0, 0),
            ("yesterday", None, run_dir, self.started - 86400, 50.0, 0),
        ])
        conn = self.conn

        class Unclosing:
            def __getattr__(self, name):
                return getattr(conn, name)

            def close(self):
                pass

        self.hublib = NIGHTLY["hublib"]
        self.original = self.hublib.connect
        self.hublib.connect = lambda: Unclosing()

    def tearDown(self):
        self.hublib.connect = self.original

    def test_counts_each_dollar_once(self):
        self.assertAlmostEqual(NIGHTLY["run_cost"](self.started), 12.5)

    def test_no_session_yet_is_unreadable(self):
        self.assertIsNone(NIGHTLY["run_cost"](self.started + 3600))


if __name__ == "__main__":
    unittest.main()
