"""
Test FastAPI HTTP Endpoints
"""

import unittest
from datetime import date
from fastapi.testclient import TestClient
from backend.main import app
from backend import database


class TestAPIEndpoints(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def test_status_endpoint(self):
        response = self.client.get("/api/status")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("tracker", data)
        self.assertIn("today", data)

    def test_intent_endpoint(self):
        response = self.client.post("/api/intent", json={"intent": "Working on documentation"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["intent"], "Working on documentation")

    def test_call_endpoints(self):
        # 1. Start call
        start_res = self.client.post("/api/call/start", json={
            "contact_name": "Test Client",
            "platform": "Zoom",
            "reason_why": "Initial requirements meeting"
        })
        self.assertEqual(start_res.status_code, 200)
        call_data = start_res.json()["call"]
        call_id = call_data["id"]

        # 2. Check call is active in status
        status_res = self.client.get("/api/status")
        self.assertTrue(status_res.json()["tracker"]["is_call"])

        # 3. End call
        end_res = self.client.post("/api/call/end", json={
            "call_id": call_id,
            "outcome": "Meeting successful, scope agreed"
        })
        self.assertEqual(end_res.status_code, 200)

        # 4. Update call later
        update_res = self.client.put(f"/api/call/{call_id}", json={
            "reason_why": "Updated: Initial requirements & budget signoff",
            "notes": "Budget capped at $50k"
        })
        self.assertEqual(update_res.status_code, 200)
        self.assertEqual(update_res.json()["reason_why"], "Updated: Initial requirements & budget signoff")

    def test_manual_activity_and_timeline(self):
        now_str = "2026-10-23T10:00:00"
        end_str = "2026-10-23T10:45:00"

        res = self.client.post("/api/activity/manual", json={
            "start_time": now_str,
            "end_time": end_str,
            "app_name": "Offline Review",
            "window_title": "Printed contract review",
            "category": "Office & Data",
            "intent_why": "Checking clauses"
        })
        self.assertEqual(res.status_code, 200)
        act_id = res.json()["id"]

        # Read timeline
        timeline_res = self.client.get("/api/timeline?date=2026-10-23")
        self.assertEqual(timeline_res.status_code, 200)
        items = timeline_res.json()
        found = any(item["id"] == act_id for item in items)
        self.assertTrue(found)

        # Update activity
        edit_res = self.client.put(f"/api/activity/{act_id}", json={
            "category": "Legal Review",
            "intent_why": "Checking liability clauses"
        })
        self.assertEqual(edit_res.status_code, 200)
        self.assertEqual(edit_res.json()["category"], "Legal Review")

    def test_standup_report(self):
        res = self.client.get("/api/report/standup?date=2026-10-23")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("markdown", data)
        self.assertIn("WorkPulse Daily Summary", data["markdown"])

    def test_task_endpoints(self):
        # 1. Start task
        start_res = self.client.post("/api/task/start", json={
            "title": "Creating Instagram Ad Post",
            "category": "Ad Post & Content",
            "remarks": "Initial draft of visuals and copywriting",
            "deliverable_link": "canva.com/design/ad_post_v1"
        })
        self.assertEqual(start_res.status_code, 200)
        task_data = start_res.json()["task"]
        task_id = task_data["id"]
        self.assertEqual(task_data["title"], "Creating Instagram Ad Post")

        # 2. Check task in status
        status_res = self.client.get("/api/status")
        self.assertEqual(status_res.status_code, 200)
        tracker_status = status_res.json()["tracker"]
        self.assertTrue(tracker_status["is_task"])
        self.assertIsNotNone(tracker_status["active_task"])

        # 3. End task with final remarks
        end_res = self.client.post("/api/task/end", json={
            "task_id": task_id,
            "remarks": "Finalized 3 variations of carousel ad and persuasive headlines",
            "deliverable_link": "canva.com/design/ad_post_final"
        })
        self.assertEqual(end_res.status_code, 200)
        ended_task = end_res.json()["task"]
        self.assertEqual(ended_task["status"], "completed")
        self.assertIn("Finalized 3 variations", ended_task["remarks"])

        # 4. List tasks
        today_str = date.today().isoformat()
        list_res = self.client.get(f"/api/tasks?date={today_str}")
        self.assertEqual(list_res.status_code, 200)
        tasks = list_res.json()
        self.assertTrue(any(t["id"] == task_id for t in tasks))

    def test_report_refresh_endpoint(self):
        today_str = date.today().isoformat()
        res = self.client.post(f"/api/report/refresh?date={today_str}")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "refreshed")
        self.assertIn("refreshed_at", data)
        self.assertIn("report", data)
        self.assertIn("summary", data)

    def test_hide_app_endpoint(self):
        res = self.client.post("/api/app/hide")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "minimized")


if __name__ == "__main__":
    unittest.main()
