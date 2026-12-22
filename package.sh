#!/bin/bash
set -eu
cd "$(dirname "$0")"
app="${1:-$HOME/Desktop/Phrase Recorder.app}"
test ! -e "$app" || { echo "Destination already exists"; exit 1; }
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp app.py recorder.py teach.js share.html README.md "$app/Contents/Resources/"
lib=$(python3 -c 'import sysconfig;print(sysconfig.get_path("purelib"))')
cp -R "$lib" "$app/Contents/Resources/packages"
py=$(python3 -c 'import sys;print(sys._base_executable)')
cat > "$app/Contents/MacOS/PhraseRecorder" <<LAUNCH
#!/bin/bash
cd "\$(dirname "\$0")/../Resources" || exit 1
export PYTHONPATH="\$PWD/packages"
exec "$py" -Bs "\$PWD/app.py" "\$@"
LAUNCH
chmod +x "$app/Contents/MacOS/PhraseRecorder"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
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
