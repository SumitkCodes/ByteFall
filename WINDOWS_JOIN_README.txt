BYTEFALL - Windows LAN join

You need Windows 10/11 and Python 3.11 or later. Get Python from python.org
and select "Add Python to PATH" during installation.

1. Copy the entire BYTEFALL-GAME folder to the Windows computer.
2. Double-click JOIN_ON_WINDOWS.bat in that folder. The first run installs
   the game dependencies and may take a few minutes.
3. Connect both computers to the same Wi-Fi network. Avoid guest Wi-Fi.
4. On the Mac, start BYTEFALL, select HOST GAME, an operator, and a map.
5. On Windows, select JOIN GAME, choose the detected host, select an operator,
   and join. If the host is not detected, enter the Mac's Wi-Fi IPv4 address.

Allow BYTEFALL / Python through Windows Firewall for Private networks if
Windows asks. The game uses UDP port 5554 for discovery and UDP port 5555
for gameplay. No internet service or router port forwarding is required.

Controls: WASD move; mouse aim; left click fire; E ability; R reload;
Space dash; T or Enter chat; Esc pause; F11 fullscreen.

If the launcher fails, open Command Prompt in the game folder and run:
  py -3 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  .venv\Scripts\python.exe main.py
