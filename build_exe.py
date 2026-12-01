"""
Build script to compile WorkPulse into a standalone Windows executable.
"""

import os
import sys
import subprocess
import shutil

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")
ENTRY_POINT = os.path.join(ROOT_DIR, "run_app.py")

# PyInstaller command
cmd = [
    sys.executable,
    "-m",
    "PyInstaller",
    "--name=WorkPulse",
    "--noconfirm",
    "--clean",
    "--onedir",
    f"--add-data={FRONTEND_DIR};frontend",
    "--hidden-import=uvicorn.logging",
    "--hidden-import=uvicorn.loops.auto",
    "--hidden-import=uvicorn.protocols.http.auto",
    "--hidden-import=uvicorn.protocols.websockets.auto",
    "--hidden-import=uvicorn.lifespans.on",
    "--hidden-import=uvicorn.lifespans.off",
    "--hidden-import=backend.main",
    "--hidden-import=backend.tracker",
    "--hidden-import=backend.database",
    ENTRY_POINT
]

print("Executing PyInstaller build...")
res = subprocess.run(cmd, cwd=ROOT_DIR)
if res.returncode == 0:
    print("\n[+] PyInstaller build completed successfully!")
else:
    print(f"\n[!] Build failed with exit code {res.returncode}")
