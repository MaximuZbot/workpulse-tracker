"""
WorkTracker FastAPI Main Application
Provides REST endpoints and static UI serving for the activity tracker.
"""

import os
import sys
import time
import threading
from datetime import date, datetime
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from backend import database
from backend.tracker import ActivityTracker, minimize_workpulse

# Initialize Database and Tracker
DB_PATH = database.DEFAULT_DB_PATH
database.init_db(DB_PATH)
tracker = ActivityTracker(db_path=DB_PATH)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start background Win32 tracking engine
    tracker.start()
    yield
    # Shutdown: Stop tracking and flush buffers
    tracker.stop()


app = FastAPI(title="WorkPulse Tracker API", lifespan=lifespan)

# Pydantic Request Models
class IntentRequest(BaseModel):
    intent: str


class CallStartRequest(BaseModel):
    contact_name: Optional[str] = ""
    platform: Optional[str] = "Phone"
    reason_why: Optional[str] = ""
    notes: Optional[str] = ""


class CallEndRequest(BaseModel):
    call_id: Optional[int] = None
    outcome: Optional[str] = ""
    notes: Optional[str] = None
    reason_why: Optional[str] = None
    contact_name: Optional[str] = None
    platform: Optional[str] = None


class CallUpdateRequest(BaseModel):
    contact_name: Optional[str] = None
    platform: Optional[str] = None
    reason_why: Optional[str] = None
    notes: Optional[str] = None
    outcome: Optional[str] = None
    duration_sec: Optional[int] = None


class TaskStartRequest(BaseModel):
    title: str
    category: Optional[str] = "Ad Post & Content"
    remarks: Optional[str] = ""
    deliverable_link: Optional[str] = ""


class TaskEndRequest(BaseModel):
    task_id: Optional[int] = None
    remarks: Optional[str] = None
    deliverable_link: Optional[str] = None
    category: Optional[str] = None
    title: Optional[str] = None


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    remarks: Optional[str] = None
    deliverable_link: Optional[str] = None
    duration_sec: Optional[int] = None


class ActivityUpdateRequest(BaseModel):
    category: Optional[str] = None
    intent_why: Optional[str] = None
    notes: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration_sec: Optional[int] = None


class ManualActivityRequest(BaseModel):
    start_time: str
    end_time: str
    app_name: Optional[str] = "Manual Work"
    window_title: Optional[str] = "Offline Task"
    category: Optional[str] = "General"
    intent_why: Optional[str] = ""
    notes: Optional[str] = ""


# --- Status & Intent Endpoints ---

@app.get("/api/status")
def get_status():
    status = tracker.get_current_status()
    today_summary = database.get_daily_summary(date.today().isoformat(), DB_PATH)
    return {
        "tracker": status,
        "today": {
            "work_hours": today_summary["active_hours_formatted"],
            "call_hours": today_summary["call_hours_formatted"],
            "idle_hours": today_summary["idle_hours_formatted"],
            "work_sec": today_summary["total_work_sec"],
            "call_sec": today_summary["total_call_sec"],
            "idle_sec": today_summary["total_idle_sec"]
        }
    }


@app.post("/api/intent")
def set_intent(req: IntentRequest):
    database.set_setting("current_intent", req.intent.strip(), DB_PATH)
    return {"status": "ok", "intent": req.intent.strip()}


# --- Call Management Endpoints ---

@app.post("/api/call/toggle")
def toggle_call(req: Optional[CallStartRequest] = None):
    active = database.get_active_call(DB_PATH)
    if active:
        # Currently on call -> Stop call
        ended = database.end_call(db_path=DB_PATH)
        return {"action": "ended", "call": ended}
    else:
        # Start new call
        contact = req.contact_name if req else ""
        platform = req.platform if req else "Phone"
        reason = req.reason_why if req else ""
        notes = req.notes if req else ""
        call_id = database.start_call(contact, platform, reason, notes, DB_PATH)
        active_call = database.get_call_by_id(call_id, DB_PATH)
        return {"action": "started", "call": active_call}


@app.post("/api/call/start")
def start_call_endpoint(req: CallStartRequest):
    call_id = database.start_call(
        contact_name=req.contact_name or "",
        platform=req.platform or "Phone",
        reason_why=req.reason_why or "",
        notes=req.notes or "",
        db_path=DB_PATH
    )
    return {"status": "started", "call": database.get_call_by_id(call_id, DB_PATH)}


@app.post("/api/call/end")
def end_call_endpoint(req: CallEndRequest):
    ended = database.end_call(
        call_id=req.call_id,
        outcome=req.outcome or "",
        notes=req.notes,
        reason_why=req.reason_why,
        contact_name=req.contact_name,
        platform=req.platform,
        db_path=DB_PATH
    )
    if not ended:
        raise HTTPException(status_code=400, detail="No active call found or invalid call ID")
    return {"status": "ended", "call": ended}


@app.get("/api/calls")
def list_calls(target_date: Optional[str] = Query(None, alias="date")):
    d = target_date or date.today().isoformat()
    return database.get_calls_by_date(d, DB_PATH)


@app.put("/api/call/{call_id}")
def update_call_endpoint(call_id: int, req: CallUpdateRequest):
    updated = database.update_call(
        call_id=call_id,
        contact_name=req.contact_name,
        platform=req.platform,
        reason_why=req.reason_why,
        notes=req.notes,
        outcome=req.outcome,
        duration_sec=req.duration_sec,
        db_path=DB_PATH
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Call record not found")
    return updated


@app.delete("/api/call/{call_id}")
def delete_call_endpoint(call_id: int):
    database.delete_call(call_id, DB_PATH)
    return {"status": "deleted", "id": call_id}


# --- Task & Custom Work Endpoints (e.g. Ad Post, Graphic Design, Content) ---

@app.post("/api/task/start")
def start_task_endpoint(req: TaskStartRequest):
    task_id = database.start_task(
        title=req.title,
        category=req.category or "Ad Post & Content",
        remarks=req.remarks or "",
        deliverable_link=req.deliverable_link or "",
        db_path=DB_PATH
    )
    return {"status": "started", "task": database.get_task_by_id(task_id, DB_PATH)}


@app.post("/api/task/end")
def end_task_endpoint(req: TaskEndRequest):
    ended = database.end_task(
        task_id=req.task_id,
        remarks=req.remarks,
        deliverable_link=req.deliverable_link,
        category=req.category,
        title=req.title,
        db_path=DB_PATH
    )
    if not ended:
        raise HTTPException(status_code=400, detail="No active task found or invalid task ID")
    tracker.flush()
    return {"status": "ended", "task": ended}


@app.get("/api/tasks")
def list_tasks(target_date: Optional[str] = Query(None, alias="date")):
    d = target_date or date.today().isoformat()
    return database.get_tasks_by_date(d, DB_PATH)


@app.put("/api/task/{task_id}")
def update_task_endpoint(task_id: int, req: TaskUpdateRequest):
    updated = database.update_task(
        task_id=task_id,
        title=req.title,
        category=req.category,
        remarks=req.remarks,
        deliverable_link=req.deliverable_link,
        duration_sec=req.duration_sec,
        db_path=DB_PATH
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Task record not found")
    return updated


@app.delete("/api/task/{task_id}")
def delete_task_endpoint(task_id: int):
    database.delete_task(task_id, DB_PATH)
    return {"status": "deleted", "id": task_id}


# --- WorkPulse Background / Window Minimization & Exit ---

@app.post("/api/app/hide")
def hide_app_endpoint():
    success = minimize_workpulse()
    return {"status": "minimized", "success": success}


@app.post("/api/app/exit")
def exit_app_endpoint():
    """Stops the tracker and cleanly terminates the background process."""
    def shutdown_process():
        time.sleep(0.2)
        try:
            tracker.stop()
        except Exception:
            pass
        time.sleep(0.2)
        os._exit(0)

    threading.Thread(target=shutdown_process, daemon=True).start()
    return {"status": "shutting_down", "message": "WorkPulse is stopping..."}


# --- Timeline & Activity Editing Endpoints ---

@app.get("/api/timeline")
def get_timeline_endpoint(target_date: Optional[str] = Query(None, alias="date")):
    d = target_date or date.today().isoformat()
    return database.get_timeline(d, DB_PATH)


@app.put("/api/activity/{activity_id}")
def update_activity_endpoint(activity_id: int, req: ActivityUpdateRequest):
    updated = database.update_activity(
        activity_id=activity_id,
        category=req.category,
        intent_why=req.intent_why,
        notes=req.notes,
        start_time=req.start_time,
        end_time=req.end_time,
        duration_sec=req.duration_sec,
        db_path=DB_PATH
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Activity record not found")
    return updated


@app.delete("/api/activity/{activity_id}")
def delete_activity_endpoint(activity_id: int):
    database.delete_activity(activity_id, DB_PATH)
    return {"status": "deleted", "id": activity_id}


@app.post("/api/activity/manual")
def add_manual_activity_endpoint(req: ManualActivityRequest):
    row_id = database.add_manual_activity(
        start_time=req.start_time,
        end_time=req.end_time,
        app_name=req.app_name or "Manual Work",
        window_title=req.window_title or "Offline Task",
        category=req.category or "General",
        intent_why=req.intent_why or "",
        notes=req.notes or "",
        db_path=DB_PATH
    )
    return {"status": "created", "id": row_id}


# --- Summary & Standup Report Endpoints ---

@app.get("/api/summary")
def get_summary_endpoint(target_date: Optional[str] = Query(None, alias="date")):
    d = target_date or date.today().isoformat()
    return database.get_daily_summary(d, DB_PATH)


@app.post("/api/report/refresh")
def refresh_report_endpoint(target_date: Optional[str] = Query(None, alias="date")):
    d = target_date or date.today().isoformat()
    # Force tracker flush immediately so real-time seconds are saved to SQLite DB
    tracker.flush()
    summary = database.get_daily_summary(d, DB_PATH)
    report = get_standup_report(d)
    return {
        "status": "refreshed",
        "date": d,
        "refreshed_at": datetime.now().strftime("%I:%M:%S %p"),
        "summary": summary,
        "report": report
    }


@app.get("/api/report/standup")
def get_standup_report(target_date: Optional[str] = Query(None, alias="date")):
    d = target_date or date.today().isoformat()
    summary = database.get_daily_summary(d, DB_PATH)

    lines = [
        f"📊 **WorkPulse Daily Summary - {d}**",
        f"⏱️ **Total Work Time**: {summary['active_hours_formatted']} (Active: {database.format_seconds(summary['total_active_sec'])}, Calls: {summary['call_hours_formatted']})",
        f"☕ **Breaks / Idle**: {summary['idle_hours_formatted']}",
        f"⚡ **Antigravity Time**: {summary.get('antigravity_formatted', '0m')}",
    ]

    if summary.get("task_hours_formatted") and summary.get("total_task_sec", 0) > 0:
        lines.append(f"🎯 **Dedicated Task Time (e.g. Ad Posts)**: {summary['task_hours_formatted']}")

    lines.append("")
    lines.append("🎯 **Key Focus & Accomplishments ('Why I did what'):**")
    for item in summary["intents"][:6]:
        dur = database.format_seconds(item["duration_sec"])
        lines.append(f"• **{item['intent']}**: {dur}")

    # Dedicated Tasks Section (e.g. Ad Post, Graphic Design, Content)
    if summary.get("tasks"):
        lines.append("")
        lines.append("🎨 **Dedicated Tasks & Deliverables:**")
        for t in summary["tasks"]:
            dur = database.format_seconds(t["duration_sec"])
            cat = t.get("category") or "Task"
            title = t.get("title") or "Ad Post"
            task_line = f"• **{title}** ({cat}, {dur})"
            if t.get("remarks"):
                task_line += f"\n    📝 Remarks: {t['remarks']}"
            if t.get("deliverable_link"):
                task_line += f"\n    🔗 Deliverable: {t['deliverable_link']}"
            lines.append(task_line)

    if summary.get("folders"):
        lines.append("")
        lines.append("📁 **Workspaces & Project Folders Worked In:**")
        for f in summary["folders"][:5]:
            dur = database.format_seconds(f["duration_sec"])
            lines.append(f"• `{f['folder']}`: {dur}")

    if summary["calls"]:
        lines.append("")
        lines.append("📞 **Client & Team Calls Made:**")
        for c in summary["calls"]:
            dur = database.format_seconds(c["duration_sec"])
            contact = c.get("contact_name") or "Team/Client"
            platform = c.get("platform") or "Call"
            reason = c.get("reason_why") or "Discussion"
            call_entry = f"• **{contact}** ({platform}, {dur}): {reason}"
            if c.get("notes"):
                call_entry += f"\n    📝 Remarks: {c['notes']}"
            if c.get("outcome"):
                call_entry += f"\n    🎯 Outcome: {c['outcome']}"
            lines.append(call_entry)

    if summary["apps"]:
        lines.append("")
        lines.append("💻 **Top Softwares Used:**")
        for a in summary["apps"][:6]:
            lines.append(f"• **{a['app_name']}**: {database.format_seconds(a['duration_sec'])} ({a['percentage']}%)")

    if summary["chrome_tabs"]:
        lines.append("")
        lines.append("🌐 **Key Web Research & Chrome Tabs Active:**")
        for t in summary["chrome_tabs"][:6]:
            lines.append(f"• **{t['title'][:60]}** ({t['domain']}): {database.format_seconds(t['duration_sec'])}")

    report_markdown = "\n".join(lines)
    return {
        "date": d,
        "markdown": report_markdown
    }


# Static frontend files resolution
def get_frontend_dir() -> str:
    """Locates the frontend directory across development, PyInstaller onefile, and onedir modes."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundled = os.path.join(sys._MEIPASS, "frontend")
        if os.path.isdir(bundled):
            return bundled
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
        internal_dir = os.path.join(exe_dir, "_internal", "frontend")
        if os.path.isdir(internal_dir):
            return internal_dir
        local_dir = os.path.join(exe_dir, "frontend")
        if os.path.isdir(local_dir):
            return local_dir
    source_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
    if os.path.isdir(source_dir):
        return source_dir
    return "frontend"


FRONTEND_DIR = get_frontend_dir()

if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
