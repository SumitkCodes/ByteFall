@echo off
echo Building LAN Arena standalone executable...
.venv\Scripts\pyinstaller --onefile --windowed main.py --name LANArena --add-data "assets;assets"
echo.
echo Build complete. Check the dist/ folder.
pause
