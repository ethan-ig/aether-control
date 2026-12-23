#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'kill "${server:-}" 2>/dev/null || true; rm -rf "$tmp"' EXIT
export PYTHONPATH=.
"${PYTHON:-python3}" tests/native_updater_fixture.py >"$tmp/server.log" 2>&1 &
server=$!
for i in $(seq 1 35); do
  url=$(sed -n 's/^http:\/\//http:\/\//p' "$tmp/server.log" | head -1)
  [ -z "$url" ] || break
  sleep .1
done
: "${url:?Fixture did not launch}"
export TEST_URL="$url" QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_OPENGL=software LIBGL_ALWAYS_SOFTWARE=1
export QT_QPA_PLATFORM_PLUGIN_PATH=/usr/lib/x86_64-linux-gnu/qt5/plugins/platforms
mkdir -m 700 "$tmp/runtime"
export XDG_RUNTIME_DIR="$tmp/runtime" XDG_CONFIG_HOME="$tmp/config" XDG_DATA_HOME="$tmp/data" XDG_CACHE_HOME="$tmp/cache"
 /opt/slicer/5.12.4/Slicer --no-splash --no-main-window --disable-cli-modules \
 --disable-loadable-modules --disable-scripted-loadable-modules --python-script tests/qt_native_updater.py \
 >"$tmp/browser.log" 2>&1 || { tail -c 3000 "$tmp/browser.log"; exit 1; }
grep 'NATIVE_UPDATER_RESULT' "$tmp/browser.log"
grep -q 'NATIVE_UPDATER_RESULT PASS' "$tmp/browser.log"
