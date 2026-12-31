@echo off
chcp 65001 >nul
REM ============================================================
REM  ساخت WMS.exe روی ویندوز (Python 3.11+ لازم است)
REM  خروجی: dist\WMS.exe  (تک‌فایل، بدون نیاز به پایتون روی سیستم مقصد)
REM ============================================================

echo [1/4] ساخت محیط مجازی...
if not exist .venv (
    py -3.11 -m venv .venv || python -m venv .venv
)
call .venv\Scripts\activate.bat

echo [2/4] نصب وابستگی‌ها...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo [3/4] ساخت آیکن (در صورت نبود)...
if not exist assets\icon.ico (
    python -c "import os; os.environ['QT_QPA_PLATFORM']='offscreen'; from PySide6.QtWidgets import QApplication; app=QApplication([]); from ui import icons; icons.write_ico('assets/icon.ico'); icons.make_app_pixmap(256).save('assets/icon.png')"
)

echo [4/4] ساخت فایل اجرایی با PyInstaller...
pyinstaller --noconfirm --clean build.spec

echo.
echo ============================================================
echo  ساخت تمام شد: dist\WMS.exe
echo  برای ساخت نصب‌کننده (اختیاری): iscc installer.iss
echo ============================================================
pause
