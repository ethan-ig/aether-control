#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_OPENGL=software LIBGL_ALWAYS_SOFTWARE=1
export QT_QPA_PLATFORM_PLUGIN_PATH=/usr/lib/x86_64-linux-gnu/qt5/plugins/platforms
for width in 800 1024; do
  height=480; [ "$width" = 800 ] || height=600
  runtime="$tmp/runtime-$width"
  mkdir -m 700 "$runtime"
  export XDG_CONFIG_HOME="$runtime/config" XDG_DATA_HOME="$runtime/data" XDG_CACHE_HOME="$runtime/cache"
  XDG_RUNTIME_DIR="$runtime" TEST_WIDTH="$width" TEST_HEIGHT="$height" TEST_SCREENSHOT="$PWD/Aether-v2-$width.png" \
    /opt/slicer/5.12.4/Slicer --no-splash --no-main-window --disable-cli-modules \
    --disable-loadable-modules --disable-scripted-loadable-modules \
    --python-script tests/qt_v2_snapshot.py >"$tmp/$width.log" 2>&1 || { tail -c 3000 "$tmp/$width.log"; exit 1; }
  grep -oE 'AETHER_V2_RESULT [^"]+' "$tmp/$width.log" | tail -1
  grep -q "AETHER_V2_RESULT $width $height PASS 36" "$tmp/$width.log" || { tail -c 3000 "$tmp/$width.log"; exit 1; }
done
