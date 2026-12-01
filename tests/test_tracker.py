"""
Unit & Integration Tests for WorkPulse Tracker
Verifies Database CRUD, Call Management, Activity Editing, and Analytics Summaries.
"""

import os
import unittest
import tempfile
import shutil
from datetime import datetime, date, timedelta

from backend import database
from backend.tracker import clean_browser_tab


class TestWorkPulse(unittest.TestCase):

    def setUp(self):
        # Create temporary database directory
        self.test_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.test_dir, "test_tracker.db")
        database.init_db(self.db_path)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_database_initialization(self):
        conn = database.get_db_connection(self.db_path)
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        conn.close()
        self.assertIn("activity_logs", tables)
        self.assertIn("calls", tables)
        self.assertIn("app_settings", tables)

    def test_record_and_get_activity(self):
        today = date.today().isoformat()
        now = datetime.now()
        start = now.isoformat()
        end = (now + timedelta(minutes=15)).isoformat()

        row_id = database.record_activity_interval(
            start_time=start,
            end_time=end,
            duration_sec=900,
            process_name="code.exe",
            app_name="Visual Studio Code",
            window_title="main.py - WorkTracker",
            tab_title="",
            domain="",
            category="Development",
            intent_why="Building tracker features",
            notes="Initial implementation",
            db_path=self.db_path
        )
        self.assertGreater(row_id, 0)

        timeline = database.get_timeline(today, self.db_path)
        self.assertEqual(len(timeline), 1)
        self.assertEqual(timeline[0]["app_name"], "Visual Studio Code")
        self.assertEqual(timeline[0]["intent_why"], "Building tracker features")
        self.assertEqual(timeline[0]["category"], "Development")

    def test_retroactive_activity_editing(self):
        now = datetime.now()
        row_id = database.record_activity_interval(
            start_time=now.isoformat(),
            end_time=(now + timedelta(minutes=5)).isoformat(),
            duration_sec=300,
            process_name="chrome.exe",
            app_name="Google Chrome",
            window_title="GitHub - Antigravity",
            category="General",
            intent_why="Random browsing",
            db_path=self.db_path
        )

        # Edit activity retroactively
        updated = database.update_activity(
            activity_id=row_id,
            category="Research",
            intent_why="Investigating Win32 API docs for client project",
            notes="Found documentation on GetLastInputInfo",
            db_path=self.db_path
        )
        self.assertIsNotNone(updated)
        self.assertEqual(updated["category"], "Research")
        self.assertEqual(updated["intent_why"], "Investigating Win32 API docs for client project")
        self.assertEqual(updated["notes"], "Found documentation on GetLastInputInfo")

    def test_call_lifecycle_and_reason_editing(self):
        today = date.today().isoformat()

        # 1. Start Call
        call_id = database.start_call(
            contact_name="Acme Corp / Sarah",
            platform="Zoom",
            reason_why="Weekly progress sync",
            notes="Discuss deliverables",
            db_path=self.db_path
        )
        self.assertGreater(call_id, 0)

        active = database.get_active_call(self.db_path)
        self.assertIsNotNone(active)
        self.assertEqual(active["contact_name"], "Acme Corp / Sarah")
        self.assertEqual(active["status"], "active")

        # 2. End Call
        ended = database.end_call(
            call_id=call_id,
            outcome="Approved design, next review on Tuesday",
            notes="Deliverable review passed",
            db_path=self.db_path
        )
        self.assertIsNotNone(ended)
        self.assertEqual(ended["status"], "completed")
        self.assertEqual(ended["outcome"], "Approved design, next review on Tuesday")

        # 3. Edit Call later (add or update reasons / details)
        updated_call = database.update_call(
            call_id=call_id,
            reason_why="Crucial contract renewal & milestone 2 signoff",
            notes="Discussed scope expansion for Q4",
            duration_sec=1800,
            db_path=self.db_path
        )
        self.assertEqual(updated_call["reason_why"], "Crucial contract renewal & milestone 2 signoff")
        self.assertEqual(updated_call["duration_sec"], 1800)

        # Verify call appears in daily calls list
        calls = database.get_calls_by_date(today, self.db_path)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["contact_name"], "Acme Corp / Sarah")

    def test_daily_summary_and_proof_of_work(self):
        today = date.today().isoformat()
        now = datetime.now()

        # Add 1 hour coding
        database.record_activity_interval(
            start_time=now.isoformat(),
            end_time=(now + timedelta(hours=1)).isoformat(),
            duration_sec=3600,
            process_name="code.exe",
            app_name="Visual Studio Code",
            window_title="server.py",
            category="Development",
            intent_why="Backend API development",
            db_path=self.db_path
        )

        # Add 30 mins Chrome on Jira
        database.record_activity_interval(
            start_time=(now + timedelta(hours=1)).isoformat(),
            end_time=(now + timedelta(hours=1, minutes=30)).isoformat(),
            duration_sec=1800,
            process_name="chrome.exe",
            app_name="Google Chrome",
            window_title="Sprint 14 Board - Jira - Google Chrome",
            tab_title="Sprint 14 Board - Jira",
            domain="jira / atlassian",
            category="Productivity & Notes",
            intent_why="Updating sprint tickets",
            db_path=self.db_path
        )

        # Add 20 min Call
        cid = database.start_call("Engineering Team", "Google Meet", "Sprint Planning", db_path=self.db_path)
        database.end_call(call_id=cid, outcome="Assigned 4 tickets", db_path=self.db_path)
        database.update_call(call_id=cid, duration_sec=1200, db_path=self.db_path)
        # Log the call activity
        database.record_activity_interval(
            start_time=(now + timedelta(hours=1, minutes=30)).isoformat(),
            end_time=(now + timedelta(hours=1, minutes=50)).isoformat(),
            duration_sec=1200,
            process_name="chrome.exe",
            app_name="Google Meet",
            window_title="Google Meet - Sprint Planning",
            is_call=True,
            call_id=cid,
            category="Calls & Meetings",
            intent_why="Call: Sprint Planning",
            db_path=self.db_path
        )

        # Add 10 min break / idle
        database.record_activity_interval(
            start_time=(now + timedelta(hours=1, minutes=50)).isoformat(),
            end_time=(now + timedelta(hours=2)).isoformat(),
            duration_sec=600,
            process_name="system.exe",
            app_name="Idle / Away",
            window_title="Screen locked",
            is_idle=True,
            category="Break / Idle",
            db_path=self.db_path
        )

        # Calculate Summary
        summary = database.get_daily_summary(today, self.db_path)
        self.assertEqual(summary["total_work_sec"], 3600 + 1800 + 1200) # 6600 sec = 1h 50m
        self.assertEqual(summary["total_call_sec"], 1200) # 20m
        self.assertEqual(summary["total_idle_sec"], 600)  # 10m

        # Verify apps breakdown
        app_names = [a["app_name"] for a in summary["apps"]]
        self.assertIn("Visual Studio Code", app_names)
        self.assertIn("Google Chrome", app_names)

        # Verify Chrome tabs breakdown
        tab_domains = [t["domain"] for t in summary["chrome_tabs"]]
        self.assertIn("jira / atlassian", tab_domains)

    def test_antigravity_and_chrome_open_tabs(self):
        today = date.today().isoformat()
        now = datetime.now()

        # Log an Antigravity activity with folder
        row_id = database.record_activity_interval(
            start_time=now.isoformat(),
            end_time=(now + timedelta(minutes=25)).isoformat(),
            duration_sec=1500,
            process_name="antigravity.exe",
            app_name="Antigravity IDE",
            window_title="Personal Activity and Time Tracker",
            active_folder="~/projects/sample-workspace",
            project_name="sample-workspace",
            is_antigravity=True,
            category="Antigravity AI Development",
            intent_why="Building tracker features",
            db_path=self.db_path
        )
        self.assertGreater(row_id, 0)

        # Log a Chrome activity with open tabs and active URL
        open_tabs_sample = [
            "(11) Team Chat",
            "fastapi documentation - Google Search",
            "Quarterly_Logistics_Report.xlsx - Google Sheets"
        ]
        import json
        c_row_id = database.record_activity_interval(
            start_time=(now + timedelta(minutes=25)).isoformat(),
            end_time=(now + timedelta(minutes=45)).isoformat(),
            duration_sec=1200,
            process_name="chrome.exe",
            app_name="Google Chrome",
            window_title="Quarterly_Logistics_Report.xlsx - Google Sheets - Google Chrome",
            tab_title="Quarterly_Logistics_Report.xlsx - Google Sheets",
            domain="docs.google.com",
            active_url="docs.google.com/spreadsheets/d/example-sheet-id/edit",
            open_tabs_json=json.dumps(open_tabs_sample),
            category="Office & Data",
            db_path=self.db_path
        )
        self.assertGreater(c_row_id, 0)

        # Verify timeline records
        timeline = database.get_timeline(today, self.db_path)
        ag_record = next(r for r in timeline if r["id"] == row_id)
        self.assertEqual(ag_record["is_antigravity"], 1)
        self.assertEqual(ag_record["active_folder"], "~/projects/sample-workspace")
        self.assertEqual(ag_record["project_name"], "sample-workspace")

        chrome_record = next(r for r in timeline if r["id"] == c_row_id)
        self.assertIn("docs.google.com", chrome_record["active_url"])
        recorded_tabs = json.loads(chrome_record["open_tabs_json"])
        self.assertEqual(len(recorded_tabs), 3)
        self.assertEqual(recorded_tabs[0], "(11) Team Chat")

        # Verify daily summary includes Antigravity and folder stats
        summary = database.get_daily_summary(today, self.db_path)
        self.assertEqual(summary["antigravity_sec"], 1500)
        self.assertTrue(any(f["folder"] == "~/projects/sample-workspace" for f in summary["folders"]))


if __name__ == "__main__":
    unittest.main()
