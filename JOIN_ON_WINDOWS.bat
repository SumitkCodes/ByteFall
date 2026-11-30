@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto python_error
)

".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto install_error

".venv\Scripts\python.exe" main.py
if errorlevel 1 goto game_error
exit /b 0

:python_error
echo Python 3 is required. Install it from python.org and try again.
pause
exit /b 1

:install_error
echo Could not install game dependencies. Check the internet connection and retry.
pause
exit /b 1

:game_error
echo BYTEFALL exited with an error. Check BYTEFALL-crash.log in your user folder.
pause
exit /b 1
