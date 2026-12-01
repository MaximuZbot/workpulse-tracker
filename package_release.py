"""
Packages WorkPulse into a clean, standalone, portable release directory and ZIP file.
"""

import os
import sys
import shutil
import zipfile

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = ROOT_DIR
RELEASE_ROOT = os.path.join(ROOT_DIR, "release_output")
RELEASE_APP = os.path.join(RELEASE_ROOT, "WorkPulse")
ZIP_OUTPUT = os.path.join(RELEASE_ROOT, "WorkPulse_Portable.zip")

print("[*] Preparing release directory...")
if os.path.exists(RELEASE_ROOT):
    shutil.rmtree(RELEASE_ROOT)
os.makedirs(RELEASE_APP, exist_ok=True)

# 1. Copy compiled executable and _internal from dist/WorkPulse
dist_dir = os.path.join(SRC_DIR, "dist", "WorkPulse")
if not os.path.exists(dist_dir):
    print("[!] dist/WorkPulse not found! Run build_exe.py first.")
    sys.exit(1)

print("[*] Copying WorkPulse.exe and runtime libraries...")
shutil.copy2(os.path.join(dist_dir, "WorkPulse.exe"), RELEASE_APP)
shutil.copytree(os.path.join(dist_dir, "_internal"), os.path.join(RELEASE_APP, "_internal"))

# 2. Copy frontend directory
print("[*] Copying frontend assets...")
shutil.copytree(
    os.path.join(SRC_DIR, "frontend"),
    os.path.join(RELEASE_APP, "frontend"),
    ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
)

# 3. Copy backend source code (for transparency & developer mode)
print("[*] Copying backend source code...")
shutil.copytree(
    os.path.join(SRC_DIR, "backend"),
    os.path.join(RELEASE_APP, "backend"),
    ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
)

# 4. Copy run_app.py and requirements.txt
shutil.copy2(os.path.join(SRC_DIR, "run_app.py"), RELEASE_APP)
shutil.copy2(os.path.join(SRC_DIR, "requirements.txt"), RELEASE_APP)

# 5. Create empty data directory with placeholder
data_dir = os.path.join(RELEASE_APP, "data")
os.makedirs(data_dir, exist_ok=True)
with open(os.path.join(data_dir, ".empty"), "w") as f:
    f.write("# Clean local database will be automatically created here on first launch\n")

# 6. Create Start_WorkPulse.bat
start_bat_content = """@echo off
title WorkPulse Tracker
cd /d "%~dp0"

echo ======================================================
echo           Starting WorkPulse Tracker...
echo ======================================================

:: 1. If standalone WorkPulse.exe exists, run it directly (zero setup required)
if exist "WorkPulse.exe" (
    start "" "WorkPulse.exe"
    exit /b 0
)

:: 2. Otherwise fallback to Python source if available
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed and WorkPulse.exe was not found.
    echo Please run WorkPulse.exe directly or install Python 3.10+.
    pause
    exit /b 1
)

python -c "import fastapi, uvicorn" 2>nul
if errorlevel 1 (
    echo Installing required packages...
    python -m pip install -r requirements.txt
)

python run_app.py
"""
with open(os.path.join(RELEASE_APP, "Start_WorkPulse.bat"), "w", encoding="utf-8") as f:
    f.write(start_bat_content)

# 7. Create Stop_WorkPulse.bat
stop_bat_content = """@echo off
title Stop WorkPulse Tracker
cd /d "%~dp0"

echo Stopping WorkPulse Tracker background service...

:: 1. Try graceful HTTP shutdown
python -c "import urllib.request; req = urllib.request.Request('http://127.0.0.1:8765/api/app/exit', data=b'', method='POST'); urllib.request.urlopen(req, timeout=2)" >nul 2>&1

:: 2. Use PowerShell to terminate port 8765 and WorkPulse process cleanly
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8765 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }" >nul 2>&1
powershell -NoProfile -Command "Get-Process -Name WorkPulse -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue" >nul 2>&1

echo.
echo WorkPulse has been stopped.
timeout /t 2 >nul
"""
with open(os.path.join(RELEASE_APP, "Stop_WorkPulse.bat"), "w", encoding="utf-8") as f:
    f.write(stop_bat_content)

# 8. Create user-friendly README.md
readme_content = """# 🚀 WorkPulse - Personal Activity, Tab & Call Tracker

**WorkPulse** is a lightweight, 100% private desktop productivity tracker for Windows. It provides transparent, automatic "Proof of Work" so your team, managers, or clients know exactly what you accomplished without any manual timesheet headaches.

---

## ⚡ Quick Start (Zero Setup Needed!)

### Step 1: Extract the ZIP
Unzip `WorkPulse_Portable.zip` into any folder on your computer (e.g., `Desktop` or `Documents`).

### Step 2: Run WorkPulse
Double-click:
👉 **`WorkPulse.exe`** (or `Start_WorkPulse.bat`)

**That's it!** WorkPulse will automatically open in a desktop window (using Chrome or Edge app mode) and immediately start tracking your work session in the background.

> 💡 **No Python required!** `WorkPulse.exe` is completely standalone and works on any modern Windows 10 or Windows 11 PC out of the box.

---

## 🌟 Key Features

1. **⏱️ Automatic Real-Time Tracking**:
   - Accurately tracks active focus time vs. breaks / away time.
   - Identifies active software (e.g., Photoshop, VS Code, Google Docs, Excel).
   - Detects all open Chrome tabs and active URLs via native Windows UI Automation (zero mockups).

2. **🎯 Dedicated Task Timer (e.g., "Ad Post", Content, Design)**:
   - Click **"🎯 Start Task"** in the top bar to track specific projects like Ad Posts, Creative Design, or Copywriting.
   - When finished, click **"Finish Task"** to attach your final remarks, deliverables, or link (e.g., Canva or Figma URL).

3. **📞 Call Tracking with Post-Call Remarks**:
   - Toggle **"📞 Start Call"** when taking client or team calls.
   - When finishing the call, log your **Discussion Remarks & Outcomes** (e.g., budget agreements, follow-up dates).
   - Remarks are permanently saved and highlighted in the standup report.

4. **🔄 1-Click Instant Report Refresher**:
   - In the **Proof of Work Report** tab, click **"🔄 Refresh Report Now"** to generate an up-to-the-second Markdown summary ready to copy into Slack, Teams, WhatsApp, or Email.

5. **👻 Hide Tracker to Background**:
   - Click **"👻 Hide Tracker"** to minimize the window. WorkPulse runs silently in the background without cluttering your screen.
   - WorkPulse itself is strictly excluded from software usage rankings so it never shows up in productivity metrics.

6. **🛑 How to Stop WorkPulse**:
   - Double-click **`Stop_WorkPulse.bat`**, or close the app window.

---

## 🔒 100% Privacy & Local Storage
- All tracked data is stored exclusively on your own computer in a local SQLite file (`data/activity_tracker.db`).
- **No data is ever sent to the cloud or third parties.**
"""
with open(os.path.join(RELEASE_APP, "README.md"), "w", encoding="utf-8") as f:
    f.write(readme_content)

# 9. Create the ZIP archive
print(f"[*] Compressing into {ZIP_OUTPUT}...")
if os.path.exists(ZIP_OUTPUT):
    os.remove(ZIP_OUTPUT)

with zipfile.ZipFile(ZIP_OUTPUT, "w", zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(RELEASE_ROOT):
        for file in files:
            full_path = os.path.join(root, file)
            rel_path = os.path.relpath(full_path, RELEASE_ROOT)
            zipf.write(full_path, rel_path)

zip_size_mb = os.path.getsize(ZIP_OUTPUT) / (1024 * 1024)
print(f"\n[+] SUCCESS! Created shareable zip: {ZIP_OUTPUT}")
print(f"[+] Zip file size: {zip_size_mb:.2f} MB")
