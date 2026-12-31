@echo off
rem Windows. The first run puts pyserial in the folder .venv.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv || python -m venv .venv || goto error
.venv\Scripts\python -c "import serial" 2>nul || .venv\Scripts\python -m pip install -r requirements.txt || goto error
.venv\Scripts\python programmer.py %*
exit /b
:error
echo Something is missing. You need Python 3.9 or newer from python.org, and the internet the first time.
pause
exit /b 1
