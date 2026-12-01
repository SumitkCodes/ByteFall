@echo off
echo Building BYTEFALL standalone executable...
.venv\Scripts\pyinstaller --noconfirm --clean --onefile --windowed main.py --name BYTEFALL --icon assets\bytefall.ico --add-data "assets;assets" --collect-submodules scenes --collect-submodules core --collect-submodules net
if errorlevel 1 (
  echo Build failed.
  exit /b 1
)
echo.
echo Build complete: dist\BYTEFALL.exe
pause
