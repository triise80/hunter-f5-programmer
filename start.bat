@echo off
rem Windows. The first run puts pyserial in the folder .venv.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv || python -m venv .venv || goto error
.venv\Scripts\python -c "import serial" 2>nul || .venv\Scripts\python -m pip install -r requirements.txt || goto error
.venv\Scripts\python programmer.py %*
exit /b
:error
echo Python 3.9 or newer from python.org is needed.
pause
exit /b 1
