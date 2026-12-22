#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ ! -d ".venv" ]]; then python3.14 -m venv .venv; fi
source .venv/bin/activate
python3 -m pip install -r requirements.txt
./package.sh "$PWD/Phrase Recorder.app"
open "$PWD/Phrase Recorder.app"
