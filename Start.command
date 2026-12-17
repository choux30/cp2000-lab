#!/bin/bash
cd "$(dirname "$0")" || exit 1
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
  echo 'Please install Python 3.12 from https://www.python.org/downloads/macos/ and reopen this launcher.'
  read -r -p 'Press Return to close.'
  exit 1
fi
exec python3 launch.py
