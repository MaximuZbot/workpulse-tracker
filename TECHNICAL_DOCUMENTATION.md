# WorkPulse — Technical Documentation

## 1. Technology Stack
- **Backend**: Python 3.12, FastAPI, Uvicorn, SQLite3 (`data/activity_tracker.db`)
- **System Automation**: `pywin32` (`win32gui`, `win32process`, `win32api`), `uiautomation`
- **Frontend**: Vanilla HTML5, CSS3, JavaScript (borderless dashboard on `http://127.0.0.1:8765`)
- **Packaging**: PyInstaller (`WorkPulse.spec`, `build_exe.py`, `package_release.py`)

## 2. Core Architecture
- `backend/tracker.py`: Windows background thread capturing active windows, Chrome URLs, and idle state.
- `backend/database.py`: Thread-safe SQLite database manager with WAL mode.
- `backend/main.py`: FastAPI REST API surfacing real-time stats and timeline charts.
- `frontend/app.js`: Auto-refreshing web dashboard.
