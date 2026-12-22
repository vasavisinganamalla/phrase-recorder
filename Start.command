#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/3.14/bin:$PATH"
trap 'read -rp "Press Return to close. " _' EXIT
set -e
envdir="$HOME/Library/Application Support/PhraseRecorder/venv"
if ! "$envdir/bin/python" -c 'import playwright,openpyxl,imageio_ffmpeg' 2>/dev/null; then
  echo "Setting up Phrase Recorder for this Mac…"
  python3 -m venv "$envdir"
  "$envdir/bin/python" -m pip install playwright==1.66.1 openpyxl==3.1.5 imageio-ffmpeg==0.8.2
fi
"$envdir/bin/python" -B recorder.py
