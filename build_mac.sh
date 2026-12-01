#!/usr/bin/env bash
set -euo pipefail

.venv/bin/pyinstaller --noconfirm --clean --windowed \
  --name BYTEFALL \
  --icon assets/bytefall.icns \
  --add-data 'assets:assets' \
  --collect-submodules scenes \
  --collect-submodules core \
  --collect-submodules net \
  main.py

echo "Build complete: dist/BYTEFALL.app"
