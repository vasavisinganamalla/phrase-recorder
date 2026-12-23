#!/bin/bash
set -eu
if [[ "${1:-}" != "" && "$1" != /* ]]; then set -- "$PWD/$1"; fi
cd "$(dirname "$0")"
python3 -c 'import sys,platform,tkinter,playwright,openpyxl,imageio_ffmpeg; assert sys.prefix!=sys.base_prefix and platform.machine()=="arm64" and sys.version_info[:2]==(3,14), "Activate a dedicated Apple silicon Python 3.14 venv first"'
python3 -m pip check
app="${1:-$HOME/Desktop/Phrase Recorder.app}"
test ! -e "$app" || { echo "Destination already exists"; exit 1; }
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp -R extension "$app/Contents/Resources/"
cp bridge.py "$app/Contents/Resources/"
cp results.py inputs.py app.py native.py detect.js recorder.py teach.js share.html README.md "$app/Contents/Resources/"
python3 build_icon.py "$app/Contents/Resources/Phrase.icns"
swiftc -parse-as-library -target arm64-apple-macos15.0 Native.swift -o "$app/Contents/Resources/Native"
swiftc -parse-as-library -target arm64-apple-macos15.0 ChromeAudio.swift -o "$app/Contents/Resources/ChromeAudio"
lib=$(python3 -c 'import sysconfig;print(sysconfig.get_path("purelib"))')
mkdir "$app/Contents/Resources/packages"
for name in et_xmlfile greenlet imageio_ffmpeg openpyxl playwright; do
  cp -R "$lib/$name" "$lib/$name"-*.dist-info "$app/Contents/Resources/packages/"
done
py=$(python3 -c 'import sys;print(sys._base_executable)')
clang "-DPYTHON=\"$py\"" launcher.c -o "$app/Contents/MacOS/PhraseRecorder"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleIconFile</key><string>Phrase.icns</string>
<key>CFBundleName</key><string>Phrase Recorder</string>
<key>CFBundleIdentifier</key><string>local.phraserecorder.desktop</string>
<key>CFBundleExecutable</key><string>PhraseRecorder</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
plutil -lint "$app/Contents/Info.plist"
