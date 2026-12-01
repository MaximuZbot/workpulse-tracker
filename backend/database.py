"""
WorkTracker Database Layer
Handles SQLite persistence for activities, Chrome tab tracking, calls, and daily summaries.
"""

import sqlite3
import os
import sys
from datetime import datetime, date
from typing import Optional, List, Dict, Any


def get_base_dir() -> str:
    """Returns the root directory for the app, handling PyInstaller frozen runtime."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


DEFAULT_DB_PATH = os.path.join(
    get_base_dir(),
    "data",
    "activity_tracker.db"
)


def get_db_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    conn = get_db_connection(db_path)
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TEXT NOT NULL,
                end_time TEXT,
                duration_sec INTEGER DEFAULT 0,
                contact_name TEXT DEFAULT '',
                platform TEXT DEFAULT 'Phone',
                reason_why TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                outcome TEXT DEFAULT '',
                status TEXT DEFAULT 'completed',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                duration_sec INTEGER NOT NULL,
                process_name TEXT NOT NULL,
                app_name TEXT NOT NULL,
                window_title TEXT NOT NULL,
                tab_title TEXT DEFAULT '',
                domain TEXT DEFAULT '',
                active_url TEXT DEFAULT '',
                open_tabs_json TEXT DEFAULT '[]',
                active_folder TEXT DEFAULT '',
                project_name TEXT DEFAULT '',
                is_antigravity INTEGER DEFAULT 0,
                category TEXT DEFAULT 'General',
                intent_why TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                is_idle INTEGER DEFAULT 0,
                is_call INTEGER DEFAULT 0,
                call_id INTEGER,
                is_manual INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (call_id) REFERENCES calls(id) ON DELETE SET NULL
            );
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT 'Ad Post & Content',
                start_time TEXT NOT NULL,
                end_time TEXT,
                duration_sec INTEGER DEFAULT 0,
                remarks TEXT DEFAULT '',
                deliverable_link TEXT DEFAULT '',
                status TEXT DEFAULT 'completed',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)

        # Schema migrations for existing DB
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(activity_logs)").fetchall()]
        if "active_url" not in cols:
            conn.execute("ALTER TABLE activity_logs ADD COLUMN active_url TEXT DEFAULT '';")
        if "open_tabs_json" not in cols:
            conn.execute("ALTER TABLE activity_logs ADD COLUMN open_tabs_json TEXT DEFAULT '[]';")
        if "active_folder" not in cols:
            conn.execute("ALTER TABLE activity_logs ADD COLUMN active_folder TEXT DEFAULT '';")
        if "project_name" not in cols:
            conn.execute("ALTER TABLE activity_logs ADD COLUMN project_name TEXT DEFAULT '';")
        if "is_antigravity" not in cols:
            conn.execute("ALTER TABLE activity_logs ADD COLUMN is_antigravity INTEGER DEFAULT 0;")
        if "task_id" not in cols:
            conn.execute("ALTER TABLE activity_logs ADD COLUMN task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL;")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)

        # Indexes for fast timeline queries
        conn.execute("CREATE INDEX IF NOT EXISTS idx_activity_start ON activity_logs(start_time);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_calls_start ON calls(start_time);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_start ON tasks(start_time);")
    conn.close()


def set_setting(key: str, value: str, db_path: str = DEFAULT_DB_PATH) -> None:
    now = datetime.now().isoformat()
    conn = get_db_connection(db_path)
    with conn:
        conn.execute("""
            INSERT INTO app_settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at;
        """, (key, value, now))
    conn.close()


def get_setting(key: str, default: str = "", db_path: str = DEFAULT_DB_PATH) -> str:
    conn = get_db_connection(db_path)
    row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


# --- Call Management ---

def start_call(
    contact_name: str = "",
    platform: str = "Phone",
    reason_why: str = "",
    notes: str = "",
    db_path: str = DEFAULT_DB_PATH
) -> int:
    now = datetime.now().isoformat()
    conn = get_db_connection(db_path)
    with conn:
        # Close any lingering active calls first
        cursor = conn.execute(
            "SELECT id, start_time FROM calls WHERE status = 'active'"
        )
        for row in cursor.fetchall():
            try:
                st = datetime.fromisoformat(row["start_time"])
                dur = max(0, int((datetime.now() - st).total_seconds()))
            except Exception:
                dur = 0
            conn.execute(
                "UPDATE calls SET status='completed', end_time=?, duration_sec=?, updated_at=? WHERE id=?",
                (now, dur, now, row["id"])
            )

        cursor = conn.execute("""
            INSERT INTO calls (start_time, end_time, duration_sec, contact_name, platform, reason_why, notes, outcome, status, created_at, updated_at)
            VALUES (?, NULL, 0, ?, ?, ?, ?, '', 'active', ?, ?)
        """, (now, contact_name, platform, reason_why, notes, now, now))
        call_id = cursor.lastrowid
    conn.close()
    return call_id


def end_call(
    call_id: Optional[int] = None,
    outcome: str = "",
    notes: Optional[str] = None,
    reason_why: Optional[str] = None,
    contact_name: Optional[str] = None,
    platform: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH
) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    with conn:
        if call_id is None:
            row = conn.execute("SELECT id, start_time, notes, reason_why, contact_name, platform FROM calls WHERE status = 'active' ORDER BY id DESC LIMIT 1").fetchone()
            if not row:
                conn.close()
                return None
            call_id = row["id"]
            orig_start = row["start_time"]
            curr_notes = row["notes"]
            curr_reason = row["reason_why"]
            curr_contact = row["contact_name"]
            curr_platform = row["platform"]
        else:
            row = conn.execute("SELECT id, start_time, notes, reason_why, contact_name, platform FROM calls WHERE id = ?", (call_id,)).fetchone()
            if not row:
                conn.close()
                return None
            orig_start = row["start_time"]
            curr_notes = row["notes"]
            curr_reason = row["reason_why"]
            curr_contact = row["contact_name"]
            curr_platform = row["platform"]

        now = datetime.now().isoformat()
        try:
            st = datetime.fromisoformat(orig_start)
            duration = max(1, int((datetime.now() - st).total_seconds()))
        except Exception:
            duration = 1

        final_notes = notes if notes is not None else curr_notes
        final_reason = reason_why if reason_why is not None else curr_reason
        final_contact = contact_name if contact_name is not None else curr_contact
        final_platform = platform if platform is not None else curr_platform

        conn.execute("""
            UPDATE calls
            SET end_time = ?, duration_sec = ?, outcome = ?, notes = ?, reason_why = ?,
                contact_name = ?, platform = ?, status = 'completed', updated_at = ?
            WHERE id = ?
        """, (now, duration, outcome, final_notes, final_reason, final_contact, final_platform, now, call_id))

        # Sync remarks and outcome to linked activity logs
        remarks_text = f"Remarks: {final_notes}" if final_notes else ""
        if outcome:
            remarks_text = f"{remarks_text} | Outcome: {outcome}" if remarks_text else f"Outcome: {outcome}"
        if remarks_text:
            conn.execute("""
                UPDATE activity_logs
                SET notes = ?, updated_at = ?
                WHERE call_id = ?
            """, (remarks_text.strip(), now, call_id))

    conn.close()
    return get_call_by_id(call_id, db_path)


def get_active_call(db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    row = conn.execute("SELECT * FROM calls WHERE status = 'active' ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    if row:
        d = dict(row)
        try:
            st = datetime.fromisoformat(d["start_time"])
            d["duration_sec"] = max(0, int((datetime.now() - st).total_seconds()))
        except Exception:
            pass
        return d
    return None


def get_call_by_id(call_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    row = conn.execute("SELECT * FROM calls WHERE id = ?", (call_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_call(
    call_id: int,
    contact_name: Optional[str] = None,
    platform: Optional[str] = None,
    reason_why: Optional[str] = None,
    notes: Optional[str] = None,
    outcome: Optional[str] = None,
    duration_sec: Optional[int] = None,
    db_path: str = DEFAULT_DB_PATH
) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    now = datetime.now().isoformat()
    with conn:
        fields = []
        vals = []
        if contact_name is not None:
            fields.append("contact_name = ?")
            vals.append(contact_name)
        if platform is not None:
            fields.append("platform = ?")
            vals.append(platform)
        if reason_why is not None:
            fields.append("reason_why = ?")
            vals.append(reason_why)
        if notes is not None:
            fields.append("notes = ?")
            vals.append(notes)
        if outcome is not None:
            fields.append("outcome = ?")
            vals.append(outcome)
        if duration_sec is not None:
            fields.append("duration_sec = ?")
            vals.append(duration_sec)

        if fields:
            fields.append("updated_at = ?")
            vals.append(now)
            vals.append(call_id)
            query = f"UPDATE calls SET {', '.join(fields)} WHERE id = ?"
            conn.execute(query, tuple(vals))
    conn.close()
    return get_call_by_id(call_id, db_path)


def delete_call(call_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    conn = get_db_connection(db_path)
    with conn:
        conn.execute("DELETE FROM calls WHERE id = ?", (call_id,))
    conn.close()
    return True


def get_calls_by_date(target_date: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    if not target_date:
        target_date = date.today().isoformat()
    conn = get_db_connection(db_path)
    cursor = conn.execute(
        "SELECT * FROM calls WHERE start_time LIKE ? ORDER BY start_time DESC",
        (f"{target_date}%",)
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


# --- Task & Custom Work Management (e.g. Ad Post, Graphic Design, Content) ---

def start_task(
    title: str,
    category: str = "Ad Post & Content",
    remarks: str = "",
    deliverable_link: str = "",
    db_path: str = DEFAULT_DB_PATH
) -> int:
    now = datetime.now().isoformat()
    conn = get_db_connection(db_path)
    with conn:
        # Close any lingering active tasks first
        cursor = conn.execute("SELECT id, start_time FROM tasks WHERE status = 'active'")
        for row in cursor.fetchall():
            try:
                st = datetime.fromisoformat(row["start_time"])
                dur = max(0, int((datetime.now() - st).total_seconds()))
            except Exception:
                dur = 0
            conn.execute(
                "UPDATE tasks SET status='completed', end_time=?, duration_sec=?, updated_at=? WHERE id=?",
                (now, dur, now, row["id"])
            )

        cursor = conn.execute("""
            INSERT INTO tasks (title, category, start_time, end_time, duration_sec, remarks, deliverable_link, status, created_at, updated_at)
            VALUES (?, ?, ?, NULL, 0, ?, ?, 'active', ?, ?)
        """, (title, category, now, remarks, deliverable_link, now, now))
        task_id = cursor.lastrowid
    conn.close()
    return task_id


def end_task(
    task_id: Optional[int] = None,
    remarks: Optional[str] = None,
    deliverable_link: Optional[str] = None,
    category: Optional[str] = None,
    title: Optional[str] = None,
    db_path: str = DEFAULT_DB_PATH
) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    with conn:
        if task_id is None:
            row = conn.execute("SELECT * FROM tasks WHERE status = 'active' ORDER BY id DESC LIMIT 1").fetchone()
            if not row:
                conn.close()
                return None
            task_id = row["id"]
            orig_start = row["start_time"]
            curr_remarks = row["remarks"]
            curr_link = row["deliverable_link"]
            curr_cat = row["category"]
            curr_title = row["title"]
        else:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            if not row:
                conn.close()
                return None
            orig_start = row["start_time"]
            curr_remarks = row["remarks"]
            curr_link = row["deliverable_link"]
            curr_cat = row["category"]
            curr_title = row["title"]

        now = datetime.now().isoformat()
        try:
            st = datetime.fromisoformat(orig_start)
            duration = max(1, int((datetime.now() - st).total_seconds()))
        except Exception:
            duration = 1

        final_remarks = remarks if remarks is not None else curr_remarks
        final_link = deliverable_link if deliverable_link is not None else curr_link
        final_cat = category if category is not None else curr_cat
        final_title = title if title is not None else curr_title

        conn.execute("""
            UPDATE tasks
            SET end_time = ?, duration_sec = ?, remarks = ?, deliverable_link = ?, category = ?, title = ?, status = 'completed', updated_at = ?
            WHERE id = ?
        """, (now, duration, final_remarks, final_link, final_cat, final_title, now, task_id))

        # Sync remarks to linked activity logs
        if final_remarks:
            conn.execute("""
                UPDATE activity_logs
                SET notes = CASE WHEN notes = '' THEN ? ELSE notes || ' | ' || ? END, updated_at = ?
                WHERE task_id = ?
            """, (f"Task Remarks: {final_remarks}", f"Task Remarks: {final_remarks}", now, task_id))

    conn.close()
    return get_task_by_id(task_id, db_path)


def get_active_task(db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    row = conn.execute("SELECT * FROM tasks WHERE status = 'active' ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    if row:
        d = dict(row)
        try:
            st = datetime.fromisoformat(d["start_time"])
            d["duration_sec"] = max(0, int((datetime.now() - st).total_seconds()))
        except Exception:
            pass
        return d
    return None


def get_task_by_id(task_id: int, db_path: str = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_tasks_by_date(target_date: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    if not target_date:
        target_date = date.today().isoformat()
    conn = get_db_connection(db_path)
    cursor = conn.execute(
        "SELECT * FROM tasks WHERE start_time LIKE ? ORDER BY start_time DESC",
        (f"{target_date}%",)
    )
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def update_task(
    task_id: int,
    title: Optional[str] = None,
    category: Optional[str] = None,
    remarks: Optional[str] = None,
    deliverable_link: Optional[str] = None,
    duration_sec: Optional[int] = None,
    db_path: str = DEFAULT_DB_PATH
) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    now = datetime.now().isoformat()
    with conn:
        fields = []
        vals = []
        if title is not None:
            fields.append("title = ?")
            vals.append(title)
        if category is not None:
            fields.append("category = ?")
            vals.append(category)
        if remarks is not None:
            fields.append("remarks = ?")
            vals.append(remarks)
        if deliverable_link is not None:
            fields.append("deliverable_link = ?")
            vals.append(deliverable_link)
        if duration_sec is not None:
            fields.append("duration_sec = ?")
            vals.append(duration_sec)

        if fields:
            fields.append("updated_at = ?")
            vals.append(now)
            vals.append(task_id)
            query = f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?"
            conn.execute(query, tuple(vals))
    conn.close()
    return get_task_by_id(task_id, db_path)


def delete_task(task_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    conn = get_db_connection(db_path)
    with conn:
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.close()
    return True


# --- Activity Logging ---

def record_activity_interval(
    start_time: str,
    end_time: str,
    duration_sec: int,
    process_name: str,
    app_name: str,
    window_title: str,
    tab_title: str = "",
    domain: str = "",
    active_url: str = "",
    open_tabs_json: str = "[]",
    active_folder: str = "",
    project_name: str = "",
    is_antigravity: bool = False,
    category: str = "General",
    intent_why: str = "",
    notes: str = "",
    is_idle: bool = False,
    is_call: bool = False,
    call_id: Optional[int] = None,
    task_id: Optional[int] = None,
    is_manual: bool = False,
    db_path: str = DEFAULT_DB_PATH
) -> int:
    if duration_sec <= 0:
        return -1
    now = datetime.now().isoformat()
    conn = get_db_connection(db_path)
    with conn:
        cursor = conn.execute("""
            INSERT INTO activity_logs (
                start_time, end_time, duration_sec, process_name, app_name,
                window_title, tab_title, domain, active_url, open_tabs_json,
                active_folder, project_name, is_antigravity, category, intent_why,
                notes, is_idle, is_call, call_id, task_id, is_manual, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            start_time, end_time, duration_sec, process_name, app_name,
            window_title, tab_title, domain, active_url, open_tabs_json,
            active_folder, project_name, 1 if is_antigravity else 0, category, intent_why,
            notes, 1 if is_idle else 0, 1 if is_call else 0, call_id, task_id,
            1 if is_manual else 0, now, now
        ))
        row_id = cursor.lastrowid
    conn.close()
    return row_id


def get_timeline(target_date: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    if not target_date:
        target_date = date.today().isoformat()
    conn = get_db_connection(db_path)
    cursor = conn.execute("""
        SELECT a.*, 
               c.contact_name, c.platform, c.reason_why AS call_reason, c.outcome AS call_outcome, c.notes AS call_notes,
               t.title AS task_title, t.remarks AS task_remarks, t.deliverable_link AS task_deliverable, t.category AS task_category
        FROM activity_logs a
        LEFT JOIN calls c ON a.call_id = c.id
        LEFT JOIN tasks t ON a.task_id = t.id
        WHERE a.start_time LIKE ?
        ORDER BY a.start_time ASC
    """, (f"{target_date}%",))
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def update_activity(
    activity_id: int,
    category: Optional[str] = None,
    intent_why: Optional[str] = None,
    notes: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    duration_sec: Optional[int] = None,
    db_path: str = DEFAULT_DB_PATH
) -> Optional[Dict[str, Any]]:
    conn = get_db_connection(db_path)
    now = datetime.now().isoformat()
    with conn:
        fields = []
        vals = []
        if category is not None:
            fields.append("category = ?")
            vals.append(category)
        if intent_why is not None:
            fields.append("intent_why = ?")
            vals.append(intent_why)
        if notes is not None:
            fields.append("notes = ?")
            vals.append(notes)
        if start_time is not None:
            fields.append("start_time = ?")
            vals.append(start_time)
        if end_time is not None:
            fields.append("end_time = ?")
            vals.append(end_time)
        if duration_sec is not None:
            fields.append("duration_sec = ?")
            vals.append(duration_sec)

        if fields:
            fields.append("updated_at = ?")
            vals.append(now)
            vals.append(activity_id)
            query = f"UPDATE activity_logs SET {', '.join(fields)} WHERE id = ?"
            conn.execute(query, tuple(vals))
    conn.close()

    conn = get_db_connection(db_path)
    row = conn.execute("SELECT * FROM activity_logs WHERE id = ?", (activity_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_activity(activity_id: int, db_path: str = DEFAULT_DB_PATH) -> bool:
    conn = get_db_connection(db_path)
    with conn:
        conn.execute("DELETE FROM activity_logs WHERE id = ?", (activity_id,))
    conn.close()
    return True


def add_manual_activity(
    start_time: str,
    end_time: str,
    app_name: str = "Manual Entry",
    window_title: str = "Offline Task",
    category: str = "General",
    intent_why: str = "",
    notes: str = "",
    db_path: str = DEFAULT_DB_PATH
) -> int:
    try:
        st = datetime.fromisoformat(start_time)
        et = datetime.fromisoformat(end_time)
        duration = max(1, int((et - st).total_seconds()))
    except Exception:
        duration = 60

    return record_activity_interval(
        start_time=start_time,
        end_time=end_time,
        duration_sec=duration,
        process_name="manual",
        app_name=app_name,
        window_title=window_title,
        tab_title="",
        domain="",
        category=category,
        intent_why=intent_why,
        notes=notes,
        is_idle=False,
        is_call=False,
        call_id=None,
        task_id=None,
        is_manual=True,
        db_path=db_path
    )


# --- Daily Summary Analytics ---

def get_daily_summary(target_date: Optional[str] = None, db_path: str = DEFAULT_DB_PATH) -> Dict[str, Any]:
    if not target_date:
        target_date = date.today().isoformat()
    conn = get_db_connection(db_path)

    # 1. Total Active, Call, and Idle seconds
    totals = conn.execute("""
        SELECT
            COALESCE(SUM(CASE WHEN is_idle = 0 AND is_call = 0 THEN duration_sec ELSE 0 END), 0) AS active_sec,
            COALESCE(SUM(CASE WHEN is_call = 1 THEN duration_sec ELSE 0 END), 0) AS call_sec,
            COALESCE(SUM(CASE WHEN is_idle = 1 THEN duration_sec ELSE 0 END), 0) AS idle_sec,
            COALESCE(SUM(duration_sec), 0) AS total_sec
        FROM activity_logs
        WHERE start_time LIKE ?
    """, (f"{target_date}%",)).fetchone()

    active_sec = totals["active_sec"]
    call_sec = totals["call_sec"]
    idle_sec = totals["idle_sec"]
    work_sec = active_sec + call_sec

    # 2. Software Breakdown (non-idle, EXCLUDING WorkPulse background tool)
    apps_cursor = conn.execute("""
        SELECT app_name, SUM(duration_sec) AS duration_sec
        FROM activity_logs
        WHERE start_time LIKE ? AND is_idle = 0
          AND LOWER(app_name) NOT LIKE '%workpulse%'
          AND LOWER(process_name) NOT LIKE '%workpulse%'
        GROUP BY app_name
        ORDER BY duration_sec DESC
    """, (f"{target_date}%",))
    apps = []
    for r in apps_cursor.fetchall():
        d_sec = r["duration_sec"]
        pct = round((d_sec / work_sec * 100), 1) if work_sec > 0 else 0
        apps.append({
            "app_name": r["app_name"],
            "duration_sec": d_sec,
            "percentage": pct
        })

    # 3. Chrome Tabs Breakdown (when app is Chrome or Edge and tab_title is non-empty)
    tabs_cursor = conn.execute("""
        SELECT
            CASE WHEN tab_title != '' THEN tab_title ELSE window_title END AS title,
            domain,
            SUM(duration_sec) AS duration_sec
        FROM activity_logs
        WHERE start_time LIKE ? AND is_idle = 0
          AND (LOWER(process_name) LIKE '%chrome%' OR LOWER(process_name) LIKE '%edge%' OR LOWER(app_name) LIKE '%chrome%')
        GROUP BY title, domain
        ORDER BY duration_sec DESC
        LIMIT 25
    """, (f"{target_date}%",))
    tabs = [dict(r) for r in tabs_cursor.fetchall()]

    # 4. Category Breakdown
    cat_cursor = conn.execute("""
        SELECT category, SUM(duration_sec) AS duration_sec
        FROM activity_logs
        WHERE start_time LIKE ? AND is_idle = 0
        GROUP BY category
        ORDER BY duration_sec DESC
    """, (f"{target_date}%",))
    categories = [dict(r) for r in cat_cursor.fetchall()]

    # 5. Intents / "Why Am I Doing What" Breakdown
    intent_cursor = conn.execute("""
        SELECT
            CASE WHEN intent_why != '' THEN intent_why ELSE 'Unspecified focus' END AS intent,
            SUM(duration_sec) AS duration_sec,
            COUNT(*) as session_count
        FROM activity_logs
        WHERE start_time LIKE ? AND is_idle = 0
        GROUP BY intent
        ORDER BY duration_sec DESC
    """, (f"{target_date}%",))
    intents = [dict(r) for r in intent_cursor.fetchall()]

    # 6. Antigravity & Folder Breakdown
    ag_row = conn.execute("""
        SELECT COALESCE(SUM(duration_sec), 0) AS ag_sec
        FROM activity_logs
        WHERE start_time LIKE ? AND is_idle = 0 AND is_antigravity = 1
    """, (f"{target_date}%",)).fetchone()
    antigravity_sec = ag_row["ag_sec"]

    folder_cursor = conn.execute("""
        SELECT
            CASE WHEN active_folder != '' THEN active_folder ELSE project_name END AS folder,
            SUM(duration_sec) AS duration_sec
        FROM activity_logs
        WHERE start_time LIKE ? AND is_idle = 0 AND (active_folder != '' OR project_name != '')
        GROUP BY folder
        ORDER BY duration_sec DESC
    """, (f"{target_date}%",))
    folders = [dict(r) for r in folder_cursor.fetchall()]

    # 7. Dedicated Tasks list (e.g. Ad Post, Graphic Design, Content)
    tasks_cursor = conn.execute("""
        SELECT * FROM tasks
        WHERE start_time LIKE ?
        ORDER BY start_time ASC
    """, (f"{target_date}%",))
    tasks = [dict(r) for r in tasks_cursor.fetchall()]
    total_task_sec = sum(t.get("duration_sec", 0) for t in tasks)

    # 8. Calls list
    calls_cursor = conn.execute("""
        SELECT * FROM calls
        WHERE start_time LIKE ?
        ORDER BY start_time ASC
    """, (f"{target_date}%",))
    calls = [dict(r) for r in calls_cursor.fetchall()]

    # 9. Hourly Breakdown (0-23 hours)
    hourly_active = [0] * 24
    hourly_call = [0] * 24
    hourly_idle = [0] * 24

    hour_cursor = conn.execute("""
        SELECT
            CAST(strftime('%H', start_time) AS INTEGER) AS hour_val,
            SUM(CASE WHEN is_idle = 0 AND is_call = 0 THEN duration_sec ELSE 0 END) AS h_active,
            SUM(CASE WHEN is_call = 1 THEN duration_sec ELSE 0 END) AS h_call,
            SUM(CASE WHEN is_idle = 1 THEN duration_sec ELSE 0 END) AS h_idle
        FROM activity_logs
        WHERE start_time LIKE ?
        GROUP BY hour_val
    """, (f"{target_date}%",))
    for r in hour_cursor.fetchall():
        h = r["hour_val"]
        if 0 <= h < 24:
            hourly_active[h] = round(r["h_active"] / 60, 1) # minutes
            hourly_call[h] = round(r["h_call"] / 60, 1)
            hourly_idle[h] = round(r["h_idle"] / 60, 1)

    conn.close()

    return {
        "date": target_date,
        "total_active_sec": active_sec,
        "total_call_sec": call_sec,
        "total_work_sec": work_sec,
        "total_idle_sec": idle_sec,
        "total_task_sec": total_task_sec,
        "task_hours_formatted": format_seconds(total_task_sec),
        "antigravity_sec": antigravity_sec,
        "antigravity_formatted": format_seconds(antigravity_sec),
        "active_hours_formatted": format_seconds(work_sec),
        "call_hours_formatted": format_seconds(call_sec),
        "idle_hours_formatted": format_seconds(idle_sec),
        "apps": apps,
        "chrome_tabs": tabs,
        "categories": categories,
        "intents": intents,
        "folders": folders,
        "tasks": tasks,
        "calls": calls,
        "hourly": {
            "hours": [f"{h:02d}:00" for h in range(24)],
            "active_min": hourly_active,
            "call_min": hourly_call,
            "idle_min": hourly_idle
        }
    }


def format_seconds(seconds: int) -> str:
    hrs = seconds // 3600
    mins = (seconds % 3600) // 60
    if hrs > 0:
        return f"{hrs}h {mins}m"
    return f"{mins}m"
