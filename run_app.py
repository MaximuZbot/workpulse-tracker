"""
WorkPulse - Standalone Desktop Launcher
Starts the embedded FastAPI server and opens the native desktop app window.
"""

import os
import sys
import time
import subprocess
import threading
import webbrowser
import urllib.request
import multiprocessing

# Windows multiprocessing support for PyInstaller
multiprocessing.freeze_support()

# Add application directory to sys.path
if getattr(sys, "frozen", False):
    APP_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    sys.path.insert(0, APP_DIR)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, APP_DIR)

import uvicorn
from backend.main import app

HOST = "127.0.0.1"
PORT = 8765
URL = f"http://{HOST}:{PORT}"


def is_server_ready(timeout_sec: float = 1.0) -> bool:
    """Checks if the WorkPulse HTTP server is responding."""
    try:
        req = urllib.request.urlopen(f"{URL}/api/status", timeout=timeout_sec)
        return req.getcode() == 200
    except Exception:
        return False


def open_desktop_window():
    """
    Launches WorkPulse in native Chrome/Edge app window mode.
    Falls back to the default web browser if neither browser is found.
    """
    chrome_paths = [
        os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    edge_paths = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
        os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"),
    ]

    for p in chrome_paths + edge_paths:
        if os.path.exists(p):
            try:
                subprocess.Popen([p, f"--app={URL}"])
                return
            except Exception:
                pass

    webbrowser.open(URL)


def start_uvicorn():
    """Runs the uvicorn ASGI server."""
    config = uvicorn.Config(
        app=app,
        host=HOST,
        port=PORT,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    server.run()


def main():
    # If already running, simply focus the app window and exit this launcher instance
    if is_server_ready(timeout_sec=0.5):
        print(f"WorkPulse is already running at {URL}. Opening window...")
        open_desktop_window()
        return

    print("==================================================")
    print("   WorkPulse Activity & Call Tracker (Live)       ")
    print("==================================================")
    print(f"[*] Starting local server on {URL}...")

    # Start server in background thread
    server_thread = threading.Thread(target=start_uvicorn, daemon=True)
    server_thread.start()

    # Wait up to 6 seconds for server to be ready
    ready = False
    for _ in range(30):
        if is_server_ready(timeout_sec=0.2):
            ready = True
            break
        time.sleep(0.2)

    if not ready:
        print("[!] Server failed to start within timeout.")
        return

    print("[*] Opening WorkPulse Desktop Application...")
    open_desktop_window()

    print("[+] WorkPulse is now running live!")
    print("[*] All movements, apps, Chrome tabs, and calls are being tracked.")
    print("[*] To stop WorkPulse, run Stop_WorkPulse.bat or close this window.")
    print("==================================================")

    try:
        while server_thread.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping WorkPulse gracefully...")


if __name__ == "__main__":
    main()
