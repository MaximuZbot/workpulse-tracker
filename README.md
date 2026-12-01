# WorkPulse — Local-First Windows Activity, Tab & Call Tracker

WorkPulse is a local-first Windows productivity tracker and FastAPI web dashboard that captures active application windows, Chrome/Edge tab metadata, idle breaks, explicit work intent, and active calls — storing everything locally in SQLite WAL mode with zero external telemetry.

---

## How It Works (Architecture)

```mermaid
flowchart LR
    A[Win32 Window & Idle Hooks\nGetForegroundWindow / GetLastInputInfo] --> C[backend/tracker.py\nActivity Interval Engine]
    B[Windows UI Automation\nChrome Omnibox & Tab Strip] --> C
    C --> D[SQLite WAL Database\nactivity_logs, calls, tasks, settings]
    D --> E[FastAPI Server\n127.0.0.1:8765]
    E --> F[Vanilla JS Dashboard\nTimeline, Editor, Standup Export]
```

### Key Subsystems
1. **Win32 Activity & Idle Engine ([`backend/tracker.py`](backend/tracker.py))**
   - Uses `ctypes` Win32 API (`GetForegroundWindow`, `GetWindowTextW`, `QueryFullProcessImageNameW`, `GetLastInputInfo`) to measure active application focus and separate active keyboard/mouse periods from idle breaks (`> 60s`).
2. **Browser Tab & Workspace Context ([`backend/tracker.py`](backend/tracker.py))**
   - Uses `uiautomation` on Windows to read the active Chrome URL and open tab list while mapping workspace windows into project categories.
3. **Call Mode & Intent Tagging ([`backend/main.py`](backend/main.py))**
   - Exposes REST endpoints for intent tags (`/api/intent`), call start/end/edit (`/api/call/*`) with automatic idle-pause during calls, and task tracking (`/api/task/*`).
4. **SQLite WAL Persistence & Standup Exporter ([`backend/database.py`](backend/database.py))**
   - Persists intervals locally in `data/activity_tracker.db` (excluded from Git) and generates Markdown standup summaries (`/api/report/standup`).

---

## Quick Start

### Prerequisites
- Python 3.10+ (Windows 10/11 required for live Win32/UI Automation hooking)

### Install & Run
```bash
pip install -r requirements.txt
python run_app.py
```
Or double-click `Launch_WorkTracker.bat` on Windows to start the FastAPI backend on `http://127.0.0.1:8765`.

### Run Tests
```bash
python tests/test_tracker.py
python -m unittest discover -s tests
```

### Package Portable `.exe`
```bash
pip install pyinstaller
pyinstaller WorkPulse.spec
```

---

## Privacy & Local Storage
All telemetry stays on your local disk under `data/activity_tracker.db` (ignored by `.gitignore`). Nothing is sent to external servers.

## License
Released under the [MIT License](LICENSE).
