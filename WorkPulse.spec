# -*- mode: python ; coding: utf-8 -*-
import os

ROOT_DIR = os.path.abspath(SPECPATH)

a = Analysis(
    [os.path.join(ROOT_DIR, 'run_app.py')],
    pathex=[ROOT_DIR],
    binaries=[],
    datas=[(os.path.join(ROOT_DIR, 'frontend'), 'frontend')],
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.loops.auto',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespans.on',
        'uvicorn.lifespans.off',
        'backend.main',
        'backend.tracker',
        'backend.database',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='WorkPulse',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='WorkPulse',
)
