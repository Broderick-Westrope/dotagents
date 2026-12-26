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
        self.assertEqual(power_state(""), (False, None))

    def test_lid(self):
        lid_sleeps = NIGHTLY["lid_sleeps"]
        self.assertTrue(lid_sleeps('  |   "AppleClamshellCausesSleep" = Yes\n  |   "AppleClamshellState" = Yes'))
        self.assertFalse(lid_sleeps('  |   "AppleClamshellCausesSleep" = Yes\n  |   "AppleClamshellState" = No'))
        self.assertFalse(lid_sleeps('  |   "AppleClamshellCausesSleep" = No\n  |   "AppleClamshellState" = Yes'), "an external display keeps a shut Mac awake")
        self.assertFalse(lid_sleeps(""))


class Unfinished(unittest.TestCase):
    def test_reasons(self):
        reason = NIGHTLY["unfinished_reason"]
        self.assertEqual(reason(0, "Nightly: merged two PRs", "", True), "")
        self.assertEqual(reason(1, "", "deadline 06:30 reached", True), "stopped by the nightly script: deadline 06:30 reached")
        self.assertEqual(reason(1, "", "", False), "the run failed (exit 1)")
        self.assertEqual(reason(0, "Third review pass.", "", False), "the run ended early without writing its report")
        self.assertEqual(reason(0, "Third review pass.", "", True), "the run ended early, without its closing `Nightly:` line")

    def test_last_error_skips_own_lines(self):
        log = (
            "\n=== 2026-12-24 23:25:44 anvil run (guard nightly, cap $150)\n"
            "01:03:44 the Mac was asleep for about 96 minutes\n01:03:44 spent $0.21\n"
            "   ERROR  \n  Agent processing failed: 401 Unauthorized OAuth access token has expired.\n"
            "01:19:39 spent $0.21\n"
        )
        self.assertEqual(NIGHTLY["last_error"](log), "Agent processing failed: 401 Unauthorized OAuth access token has expired.")
        self.assertEqual(NIGHTLY["last_error"]("01:00:00 spent $1.00\n"), "")

    def test_note_writes_report_with_commits(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as topic:
            subprocess.run(["git", "init", "-q", topic], check=True)
            (Path(topic) / "reports").mkdir()
            report = Path(topic) / "reports" / "2026-12-24 Nightly.md"
            NIGHTLY["note_unfinished"](report, "the run failed (exit 1)", 0.21, "OAuth expired", "- abc123 T88: landed")
            text = report.read_text()
            self.assertIn("**Run unfinished, the run failed (exit 1); spent about $0.**", text)
            self.assertIn("Last error: OAuth expired", text)
            self.assertIn("- abc123 T88: landed", text)

    def test_note_heads_an_existing_report(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as topic:
            (Path(topic) / "reports").mkdir()
            report = Path(topic) / "reports" / "2026-12-26 Nightly.md"
            report.write_text("# Nightly, 2026-12-26\n\n- **Changed:** anvil#317\n")
            NIGHTLY["note_unfinished"](report, "stopped by the nightly script: deadline 06:30 reached", 67.4, "", "")
            lines = report.read_text().splitlines()
            self.assertEqual(lines[0], "# Nightly, 2026-12-26")
            self.assertTrue(lines[2].startswith("**Run unfinished, stopped by the nightly script"))
            self.assertIn("- **Changed:** anvil#317", lines)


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
