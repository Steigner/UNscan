#!/usr/bin/env bash
# Pack the PyInstaller folder dist/Unscan into dist/Unscan-x86_64.AppImage (Linux, x86_64).
# Run from the repository root after PyInstaller:  bash packaging/appimage.sh
# appimagetool and the AppImage runtime are downloaded once into build/appimage/ and checked
# against the SHA-256 sums below. To update them, change a version and its sum together.
set -euo pipefail

TOOL_URL=https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage
TOOL_SHA256=ed4ce84f0d9caff66f50bcca6ff6f35aae54ce8135408b3fa33abfc3cb384eb0
RUNTIME_URL=https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64
RUNTIME_SHA256=2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d

tools=build/appimage
appdir=dist/Unscan.AppDir
output=dist/Unscan-x86_64.AppImage

fetch() {  # url, sha256, file
  if [ ! -f "$3" ] || ! echo "$2  $3" | sha256sum --check --status; then
    curl --fail --location --silent --show-error --output "$3" "$1"
    echo "$2  $3" | sha256sum --check
  fi
}

mkdir -p "$tools"
fetch "$TOOL_URL" "$TOOL_SHA256" "$tools/appimagetool"
fetch "$RUNTIME_URL" "$RUNTIME_SHA256" "$tools/runtime"
chmod +x "$tools/appimagetool"

rm -rf "$appdir" "$output"
mkdir -p "$appdir/usr/lib"
cp -a dist/Unscan "$appdir/usr/lib/unscan"
cp packaging/unscan.desktop "$appdir/unscan.desktop"
cp src/unscan/assets/icon.png "$appdir/unscan.png"
ln -s unscan.png "$appdir/.DirIcon"
cat > "$appdir/AppRun" <<'EOF'
#!/bin/sh
here="$(dirname "$(readlink -f "$0")")"
exec "$here/usr/lib/unscan/Unscan" "$@"
EOF
chmod +x "$appdir/AppRun"

# APPIMAGE_EXTRACT_AND_RUN: run appimagetool without FUSE, which build machines often lack.
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$tools/appimagetool" --no-appstream \
  --runtime-file "$tools/runtime" "$appdir" "$output"
rm -rf "$appdir"
ls -l "$output"
