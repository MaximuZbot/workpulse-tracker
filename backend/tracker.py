"""
WorkTracker Win32 Activity, Antigravity Workspace & Chrome Tab Tracking Engine
Captures foreground windows, Antigravity IDE folder/task state, all opened Chrome tabs and active URL,
idle time, and call status with 100% real live system data.
"""

import ctypes
from ctypes import wintypes
import time
import os
import json
import sqlite3
import urllib.parse
import threading
from datetime import datetime
from typing import Dict, Any, Optional, List, Tuple

try:
    import uiautomation as auto
except ImportError:
    auto = None

from backend import database

# Win32 Constants
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
DESKTOP_ACCESS = 0x01FF  # Full desktop access rights

_windll = getattr(ctypes, "windll", None)
user32 = _windll.user32 if _windll else None
kernel32 = _windll.kernel32 if _windll else None
ole32 = _windll.ole32 if _windll else None


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwTime", wintypes.DWORD)
    ]


APP_NAMES = {
    "chrome.exe": "Google Chrome",
    "msedge.exe": "Microsoft Edge",
    "firefox.exe": "Mozilla Firefox",
    "brave.exe": "Brave Browser",
    "code.exe": "Visual Studio Code",
    "devenv.exe": "Visual Studio",
    "pycharm64.exe": "PyCharm",
    "idea64.exe": "IntelliJ IDEA",
    "slack.exe": "Slack",
    "teams.exe": "Microsoft Teams",
    "ms-teams.exe": "Microsoft Teams",
    "zoom.exe": "Zoom",
    "discord.exe": "Discord",
    "whatsapp.exe": "WhatsApp",
    "telegram.exe": "Telegram",
    "excel.exe": "Microsoft Excel",
    "winword.exe": "Microsoft Word",
    "powerpnt.exe": "Microsoft PowerPoint",
    "notion.exe": "Notion",
    "obsidian.exe": "Obsidian",
    "photoshop.exe": "Adobe Photoshop",
    "illustrator.exe": "Adobe Illustrator",
    "figma.exe": "Figma",
    "explorer.exe": "Windows Explorer",
    "windowsterminal.exe": "Windows Terminal",
    "powershell.exe": "PowerShell",
    "cmd.exe": "Command Prompt",
    "antigravity.exe": "Antigravity IDE",
}

APP_CATEGORIES = {
    "code.exe": "Development",
    "devenv.exe": "Development",
    "pycharm64.exe": "Development",
    "idea64.exe": "Development",
    "windowsterminal.exe": "Development",
    "powershell.exe": "Development",
    "cmd.exe": "Development",
    "antigravity.exe": "Antigravity AI Development",
    "slack.exe": "Communication",
    "teams.exe": "Communication",
    "ms-teams.exe": "Communication",
    "zoom.exe": "Calls & Meetings",
    "discord.exe": "Communication",
    "whatsapp.exe": "Communication",
    "telegram.exe": "Communication",
    "chrome.exe": "Browsing & Research",
    "msedge.exe": "Browsing & Research",
    "firefox.exe": "Browsing & Research",
    "brave.exe": "Browsing & Research",
    "excel.exe": "Office & Data",
    "winword.exe": "Documentation",
    "powerpnt.exe": "Presentations",
    "notion.exe": "Productivity & Notes",
    "obsidian.exe": "Productivity & Notes",
    "photoshop.exe": "Design",
    "illustrator.exe": "Design",
    "figma.exe": "Design",
    "explorer.exe": "Files & System",
}

DOMAIN_PATTERNS = [
    ("github.com", ["github", "pull request", "commit", "issue", "repo"]),
    ("jira / atlassian", ["jira", "atlassian", "confluence"]),
    ("mail.google.com", ["gmail", "google mail", "inbox"]),
    ("docs.google.com", ["google docs", "google sheets", "google slides"]),
    ("stackoverflow.com", ["stack overflow", "stack exchange"]),
    ("notion.so", ["notion"]),
    ("figma.com", ["figma"]),
    ("slack.com", ["slack"]),
    ("linkedin.com", ["linkedin"]),
    ("youtube.com", ["youtube"]),
    ("chatgpt.com", ["chatgpt", "openai"]),
    ("claude.ai", ["claude"]),
    ("gemini.google.com", ["gemini"]),
    ("reddit.com", ["reddit"]),
    ("twitter.com", ["twitter", "x.com"]),
    ("meet.google.com", ["google meet"]),
]


def clean_browser_tab(title: str, process_name: str) -> tuple[str, str, str]:
    """Cleans browser title and identifies tab title and web domain/service."""
    cleaned = title
    proc_lower = process_name.lower()

    suffixes = [
        " - Google Chrome",
        " - Personal - Microsoft​ Edge",
        " - Work - Microsoft​ Edge",
        " - Microsoft​ Edge",
        " - Microsoft Edge",
        " - Mozilla Firefox",
        " - Brave",
    ]
    for s in suffixes:
        if cleaned.endswith(s):
            cleaned = cleaned[:-len(s)].strip()
            break

    title_lower = cleaned.lower()
    matched_domain = "Web Browsing"
    category = "Browsing & Research"

    for domain, keywords in DOMAIN_PATTERNS:
        if any(kw in title_lower for kw in keywords):
            matched_domain = domain
            if domain in ["github.com", "stackoverflow.com"]:
                category = "Development"
            elif domain in ["mail.google.com", "slack.com", "meet.google.com"]:
                category = "Communication"
            elif domain in ["docs.google.com", "notion.so", "jira / atlassian"]:
                category = "Productivity & Notes"
            elif domain in ["figma.com"]:
                category = "Design"
            break

    return cleaned, matched_domain, category


def get_antigravity_info() -> Dict[str, Any]:
    """
    Extracts Antigravity active conversation title, workspace folder, and project name
    from Antigravity's local configuration.
    """
    user_home = os.path.expanduser("~")
    db_path = os.path.join(user_home, ".gemini", "antigravity", "conversation_summaries.db")
    if not os.path.exists(db_path):
        return {"is_antigravity": False, "folder": "", "project": "", "title": ""}

    try:
        conn = sqlite3.connect(db_path, timeout=1.0)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT conversation_id, title, workspace_uris, project_id 
            FROM conversation_summaries 
            WHERE status != 'killed'
            ORDER BY last_modified_time DESC 
            LIMIT 1
        """)
        row = cursor.fetchone()
        conn.close()

        if not row:
            return {"is_antigravity": False, "folder": "", "project": "", "title": ""}

        cid, title, uris_raw, pid = row
        folder = ""
        try:
            uris = json.loads(uris_raw)
            if uris and len(uris) > 0:
                u = uris[0]
                if u.startswith("file:///"):
                    folder = urllib.parse.unquote(u[8:])
        except Exception:
            pass

        project = ""
        if pid:
            p_path = os.path.join(user_home, ".gemini", "config", "projects", f"{pid}.json")
            if os.path.exists(p_path):
                try:
                    with open(p_path, "r", encoding="utf-8") as fp:
                        project = json.load(fp).get("name", "")
                except Exception:
                    pass

        return {
            "is_antigravity": True,
            "folder": folder,
            "project": project or (os.path.basename(folder) if folder else ""),
            "title": title
        }
    except Exception:
        return {"is_antigravity": False, "folder": "", "project": "", "title": ""}


def get_chrome_tabs_and_url() -> Tuple[str, List[str]]:
    """
    Extracts the active Omnibox URL and list of all currently open Chrome tabs
    using Windows UI Automation.
    """
    active_url = ""
    open_tabs: List[str] = []

    if auto is None:
        return active_url, open_tabs

    try:
        root = auto.GetRootControl()
        for c in root.GetChildren():
            if "Google Chrome" in c.Name:
                # 1. Omnibox URL
                tb = c.ToolBarControl(ClassName="ToolbarView")
                if tb.Exists(0, 0):
                    for ch in tb.GetChildren():
                        if ch.ClassName == "LocationBarView":
                            for sub in ch.GetChildren():
                                if sub.ControlTypeName == "EditControl":
                                    try:
                                        active_url = sub.GetValuePattern().Value
                                    except Exception:
                                        pass
                                    break
                            break

                # 2. Open Tab Items
                tab_ctrl = c.TabControl(ClassName="TabContainerImpl")
                if not tab_ctrl.Exists(0, 0):
                    tab_ctrl = c.PaneControl(ClassName="TabContainerImpl")
                if tab_ctrl.Exists(0, 0):
                    for t in tab_ctrl.GetChildren():
                        name = t.Name.split(" - Memory usage - ")[0].strip()
                        if name and name not in open_tabs:
                            open_tabs.append(name)
                break
    except Exception:
        pass

    return active_url, open_tabs


def minimize_workpulse() -> bool:
    """Minimizes the WorkPulse window so it runs silently in the background."""
    found = []

    def enum_cb(hwnd, extra):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                if "WorkPulse" in buff.value:
                    user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE = 6
                    found.append(hwnd)
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
    return len(found) > 0


class ActivityTracker:
    def __init__(self, db_path: str = database.DEFAULT_DB_PATH, idle_threshold_sec: int = 60):
        self.db_path = db_path
        self.idle_threshold_sec = idle_threshold_sec
        self.running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Current live state
        self.current_state = {
            "is_tracking": False,
            "process_name": "None",
            "app_name": "Waiting for activity...",
            "window_title": "",
            "tab_title": "",
            "domain": "",
            "active_url": "",
            "open_tabs": [],
            "open_tabs_count": 0,
            "is_antigravity": False,
            "antigravity_task": "",
            "active_folder": "",
            "project_name": "",
            "category": "General",
            "intent_why": "",
            "is_idle": False,
            "idle_seconds": 0,
            "is_call": False,
            "active_call": None,
            "is_task": False,
            "active_task": None,
            "task_timer_sec": 0,
            "session_start": datetime.now().isoformat(),
            "session_duration_sec": 0
        }

        # Last logged block state
        self._curr_interval_start = datetime.now()
        self._curr_process = ""
        self._curr_app = ""
        self._curr_title = ""
        self._curr_tab = ""
        self._curr_domain = ""
        self._curr_url = ""
        self._curr_tabs: List[str] = []
        self._curr_folder = ""
        self._curr_project = ""
        self._curr_is_antigravity = False
        self._curr_cat = ""
        self._curr_intent = ""
        self._curr_idle = False
        self._curr_call_id: Optional[int] = None
        self._curr_task_id: Optional[int] = None

    def start(self):
        if self.running:
            return
        self.running = True
        with self._lock:
            self.current_state["is_tracking"] = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="ActivityTrackerThread")
        self._thread.start()

    def stop(self):
        self.running = False
        with self._lock:
            self.current_state["is_tracking"] = False
        if self._thread:
            self._thread.join(timeout=3)
        self._flush_current_interval()

    def flush(self):
        """Forces immediate flush of current activity interval."""
        with self._lock:
            self._flush_current_interval()

    def get_current_status(self) -> Dict[str, Any]:
        with self._lock:
            self.current_state["is_tracking"] = self.running
            # Refresh live active call status
            active_call = database.get_active_call(self.db_path)
            active_task = database.get_active_task(self.db_path)
            self.current_state["active_call"] = active_call
            self.current_state["is_call"] = active_call is not None
            self.current_state["active_task"] = active_task
            self.current_state["is_task"] = active_task is not None

            if active_task:
                self.current_state["task_timer_sec"] = active_task.get("duration_sec", 0)

            if active_call:
                self.current_state["app_name"] = f"In Call: {active_call.get('contact_name') or 'Meeting'}"
                self.current_state["category"] = "Calls & Meetings"
            elif active_task and (self.current_state["app_name"] == "Waiting for activity..." or "WorkPulse" in self.current_state["app_name"]):
                self.current_state["app_name"] = f"Task: {active_task.get('title')}"
                self.current_state["category"] = active_task.get("category", "Ad Post & Content")

            return dict(self.current_state)

    def _ensure_desktop_access(self):
        """Attaches current thread to user's interactive desktop."""
        try:
            h_input = user32.OpenInputDesktop(0, False, DESKTOP_ACCESS)
            if h_input:
                user32.SetThreadDesktop(h_input)
        except Exception:
            pass

    def _get_idle_seconds(self) -> int:
        lii = LASTINPUTINFO()
        lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if user32.GetLastInputInfo(ctypes.byref(lii)):
            tick = kernel32.GetTickCount()
            diff = max(0, tick - lii.dwTime)
            return diff // 1000
        return 0

    def _get_foreground_info(self) -> tuple[str, str, str, str, str, str, bool, str, str]:
        """
        Returns: (process_name, app_name, window_title, tab_title, domain, category,
                  is_antigravity, active_folder, project_name)
        """
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return "system.exe", "System Idle / Lock Screen", "Lock Screen or Desktop", "", "", "Break / Idle", False, "", ""

        # Get Window Title
        length = user32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buff = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buff, length + 1)
            title = buff.value.strip()

        # Get Process ID
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        # Get Executable Path & Process Name
        process_name = "unknown.exe"
        h_proc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if h_proc:
            p_buff = ctypes.create_unicode_buffer(512)
            p_size = wintypes.DWORD(512)
            if kernel32.QueryFullProcessImageNameW(h_proc, 0, p_buff, ctypes.byref(p_size)):
                full_path = p_buff.value
                process_name = os.path.basename(full_path)
            kernel32.CloseHandle(h_proc)

        proc_lower = process_name.lower()
        app_name = APP_NAMES.get(proc_lower, os.path.splitext(process_name)[0].capitalize())
        category = APP_CATEGORIES.get(proc_lower, "General")

        tab_title = ""
        domain = ""
        is_antigravity = False
        active_folder = ""
        project_name = ""

        # 0. WorkPulse Internal Tracker Detection
        if "workpulse" in proc_lower or "workpulse" in title.lower():
            app_name = "WorkPulse (Background Tracker)"
            category = "System & Utilities"

        # 1. Antigravity Detection
        elif "antigravity" in proc_lower:
            is_antigravity = True
            app_name = "Antigravity IDE"
            category = "Antigravity AI Development"
            ag_info = get_antigravity_info()
            active_folder = ag_info.get("folder", "")
            project_name = ag_info.get("project", "")
            if ag_info.get("title") and not title:
                title = ag_info["title"]

        # 2. File Explorer Folder Detection
        elif "explorer" in proc_lower:
            category = "Files & System"
            # Title is e.g. "WorkTracker - File Explorer" or "Downloads - File Explorer"
            parts = title.split(" - File Explorer")[0].split(" - ")[0]
            project_name = parts
            active_folder = parts

        # 3. Browser Specific Tab Parsing
        elif any(b in proc_lower for b in ["chrome", "edge", "firefox", "brave"]):
            tab_title, domain, browser_cat = clean_browser_tab(title, process_name)
            if browser_cat:
                category = browser_cat

        return process_name, app_name, title, tab_title, domain, category, is_antigravity, active_folder, project_name

    def _flush_current_interval(self):
        """Flushes the accumulated activity interval into the database."""
        now = datetime.now()
        duration = int((now - self._curr_interval_start).total_seconds())

        if duration >= 1 and self._curr_app:
            database.record_activity_interval(
                start_time=self._curr_interval_start.isoformat(),
                end_time=now.isoformat(),
                duration_sec=duration,
                process_name=self._curr_process,
                app_name=self._curr_app,
                window_title=self._curr_title,
                tab_title=self._curr_tab,
                domain=self._curr_domain,
                active_url=self._curr_url,
                open_tabs_json=json.dumps(self._curr_tabs),
                active_folder=self._curr_folder,
                project_name=self._curr_project,
                is_antigravity=self._curr_is_antigravity,
                category=self._curr_cat,
                intent_why=self._curr_intent,
                notes="",
                is_idle=self._curr_idle,
                is_call=self._curr_call_id is not None,
                call_id=self._curr_call_id,
                task_id=self._curr_task_id,
                is_manual=False,
                db_path=self.db_path
            )

        self._curr_interval_start = now

    def _run_loop(self):
        self._ensure_desktop_access()
        try:
            ole32.CoInitialize(None)
        except Exception:
            pass
        self._curr_interval_start = datetime.now()

        # Initial Chrome tab and URL scan
        try:
            cached_chrome_url, cached_chrome_tabs = get_chrome_tabs_and_url()
            last_chrome_scan = time.time()
        except Exception:
            last_chrome_scan = 0
            cached_chrome_url = ""
            cached_chrome_tabs = []

        try:
            while self.running:
                try:
                    self._ensure_desktop_access()

                    # 1. Check Idle Status
                    idle_sec = self._get_idle_seconds()

                    # 2. Check Active Call & Task Status
                    active_call = database.get_active_call(self.db_path)
                    is_call = active_call is not None
                    call_id = active_call["id"] if is_call else None

                    active_task = database.get_active_task(self.db_path)
                    is_task = active_task is not None
                    task_id = active_task["id"] if is_task else None
                    task_timer_sec = active_task.get("duration_sec", 0) if is_task else 0

                    # Call and active task modes override idle
                    is_idle = (idle_sec >= self.idle_threshold_sec) and not is_call and not is_task

                    # 3. Read current intent / why
                    current_intent = database.get_setting("current_intent", default="", db_path=self.db_path)

                    # 4. Foreground Window, Antigravity & Folder
                    proc, app, title, tab, domain, cat, is_ag, folder, project = self._get_foreground_info()

                    # 5. Extract Chrome tabs and URL if Chrome is foreground or every 5s
                    now_ts = time.time()
                    if "chrome" in proc.lower() or (now_ts - last_chrome_scan) >= 4.0:
                        cached_chrome_url, cached_chrome_tabs = get_chrome_tabs_and_url()
                        last_chrome_scan = now_ts

                    if "chrome" in proc.lower() and cached_chrome_url:
                        domain = cached_chrome_url.split("/")[0]

                    if is_call:
                        cat = "Calls & Meetings"
                        if active_call.get("reason_why") and not current_intent:
                            current_intent = f"Call: {active_call.get('reason_why')}"
                    elif is_task:
                        if active_task.get("category"):
                            cat = active_task["category"]
                        if not current_intent:
                            current_intent = f"Task: {active_task.get('title')}"

                    if is_idle:
                        app = "Idle / Away"
                        title = f"Away from computer ({idle_sec}s)"
                        cat = "Break / Idle"

                    # Check if state has changed significantly
                    state_changed = (
                        proc != self._curr_process or
                        title != self._curr_title or
                        is_idle != self._curr_idle or
                        is_call != (self._curr_call_id is not None) or
                        task_id != self._curr_task_id or
                        is_ag != self._curr_is_antigravity or
                        folder != self._curr_folder or
                        current_intent != self._curr_intent
                    )

                    # Periodic flush every 15 seconds
                    elapsed = int((datetime.now() - self._curr_interval_start).total_seconds())

                    if state_changed or elapsed >= 15:
                        if self._curr_app:
                            self._flush_current_interval()

                        # Update current tracking state
                        self._curr_process = proc
                        self._curr_app = app
                        self._curr_title = title
                        self._curr_tab = tab
                        self._curr_domain = domain
                        self._curr_url = cached_chrome_url
                        self._curr_tabs = list(cached_chrome_tabs)
                        self._curr_folder = folder
                        self._curr_project = project
                        self._curr_is_antigravity = is_ag
                        self._curr_cat = cat
                        self._curr_intent = current_intent
                        self._curr_idle = is_idle
                        self._curr_call_id = call_id
                        self._curr_task_id = task_id
                        self._curr_interval_start = datetime.now()

                    # Update live state dictionary for API/UI
                    with self._lock:
                        self.current_state.update({
                            "is_tracking": True,
                            "process_name": proc,
                            "app_name": app,
                            "window_title": title,
                            "tab_title": tab,
                            "domain": domain,
                            "active_url": cached_chrome_url,
                            "open_tabs": list(cached_chrome_tabs),
                            "open_tabs_count": len(cached_chrome_tabs),
                            "is_antigravity": is_ag,
                            "antigravity_task": title if is_ag else "",
                            "active_folder": folder,
                            "project_name": project,
                            "category": cat,
                            "intent_why": current_intent,
                            "is_idle": is_idle,
                            "idle_seconds": idle_sec,
                            "is_call": is_call,
                            "active_call": active_call,
                            "is_task": is_task,
                            "active_task": active_task,
                            "task_timer_sec": task_timer_sec,
                            "session_duration_sec": elapsed
                        })

                except Exception:
                    pass

                time.sleep(1)
        finally:
            try:
                ole32.CoUninitialize()
            except Exception:
                pass
