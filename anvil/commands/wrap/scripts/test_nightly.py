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
