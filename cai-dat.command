#!/bin/bash
# Cài app Deadline cho tài khoản Mac hiện tại. Không cần mật khẩu admin.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)/app"
BASE="$HOME/Library/Application Support/Deadline"
APP="$HOME/Applications/Deadline.app"

if [ "$(uname)" != "Darwin" ]; then echo "App này chỉ chạy trên Mac."; exit 1; fi

# Tìm Python 3.9 trở lên
PY=""
for p in /opt/homebrew/bin/python3 /usr/local/bin/python3 \
         /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
         "$(command -v python3 || true)" /usr/bin/python3; do
  [ -x "$p" ] || continue
  # Python của Apple chỉ dùng được khi đã có Command Line Tools
  if [ "$p" = /usr/bin/python3 ] && ! xcode-select -p >/dev/null 2>&1; then continue; fi
  if "$p" -c 'import sys, venv, ensurepip; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    PY="$p"; break
  fi
done
if [ -z "$PY" ]; then
  echo "Chưa có Python 3.9 trở lên. Tải tại https://www.python.org/downloads/ rồi chạy lại file này."
  exit 1
fi

echo "Dùng $("$PY" --version). Đang cài, mất khoảng một hai phút..."
mkdir -p "$BASE" "$HOME/Applications"
# Đóng bản đang mở trước khi cập nhật
pkill -f "Deadline/app/main.py" 2>/dev/null || true
rm -rf "$BASE/app" "$BASE/venv"
cp -R "$SRC" "$BASE/app"
"$PY" -m venv "$BASE/venv"
"$BASE/venv/bin/python" -m pip install --quiet --upgrade pip
"$BASE/venv/bin/python" -m pip install --quiet -r "$BASE/app/requirements.txt"
"$BASE/venv/bin/python" -c 'import webview, Vision, AppKit, WebKit'

rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$BASE/app/icon.icns" "$APP/Contents/Resources/icon.icns"
cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Deadline</string>
<key>CFBundleIdentifier</key><string>local.deadline.app</string>
<key>CFBundleExecutable</key><string>Deadline</string>
<key>CFBundleIconFile</key><string>icon</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSArchitecturePriority</key><array><string>arm64</string><string>x86_64</string></array>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
cat > "$APP/Contents/MacOS/Deadline" <<'RUN'
#!/bin/bash
BASE="$HOME/Library/Application Support/Deadline"
exec "$BASE/venv/bin/python" "$BASE/app/main.py" >"$BASE/log.txt" 2>&1
RUN
chmod +x "$APP/Contents/MacOS/Deadline"

echo "Xong. Deadline nằm trong thư mục Applications của bạn."
open "$APP"
