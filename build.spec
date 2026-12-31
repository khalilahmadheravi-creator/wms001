# -*- mode: python ; coding: utf-8 -*-
"""
فایل مشخصات PyInstaller برای ساخت WMS.exe تکی.

ساخت:
    pyinstaller build.spec
یا معادل دستی:
    pyinstaller --onefile --windowed --name "WMS" --icon=assets/icon.ico main.py

نکته: فایل‌های assets (فونت‌ها و آیکن) به‌صورت داده‌ی همراه بسته‌بندی می‌شوند
تا برنامه روی هر کامپیوتری یکسان نمایش داده شود.
"""
import os

block_cipher = None

# مسیر پوشه‌ی assets نسبت به همین فایل spec
ASSETS = os.path.join(os.getcwd(), "assets")

datas = [
    (os.path.join(ASSETS, "fonts"), "assets/fonts"),
    (os.path.join(ASSETS, "icon.ico"), "assets"),
    (os.path.join(ASSETS, "icon.png"), "assets"),
]

# ماژول‌های پنهانی که PyInstaller ممکن است خودکار پیدا نکند
hiddenimports = [
    "PySide6.QtSvg",
    "PySide6.QtPrintSupport",
    "PySide6.QtNetwork",
    "matplotlib.backends.backend_qtagg",
    "matplotlib.backends.backend_qtagg_agg",
    "openpyxl",
    "jdatetime",
    "arabic_reshaper",
    "bidi",
    "bidi.algorithm",
    "PIL",
    "PIL.Image",
]

a = Analysis(
    ["main.py"],
    pathex=[os.getcwd()],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
        "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtQuick", "PySide6.QtQml",
        "tkinter", "PyQt5", "PyQt6",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="WMS",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # --windowed : بدون پنجره‌ی کنسول
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(ASSETS, "icon.ico"),
)
