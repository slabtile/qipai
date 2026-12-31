#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [ -z "$SDK" ]; then
  echo "ERROR: set ANDROID_SDK_ROOT or ANDROID_HOME to your Android SDK directory." >&2
  exit 2
fi
BT="$SDK/build-tools/36.0.0"
AJ="$SDK/platforms/android-35/android.jar"
if [ ! -x "$BT/d8.bat" ] && [ ! -x "$BT/d8" ]; then
  echo "ERROR: Android build-tools 36.0.0 not found under: $BT" >&2
  exit 2
fi
if [ ! -f "$AJ" ]; then
  echo "ERROR: Android platform android-35/android.jar not found under: $SDK" >&2
  exit 2
fi
rm -rf build/module_classes build/dex build/base-unsigned.apk build/base-aligned.apk build/stage222-observer-p1.apk build/stage222-observer-p1.apk.idsig
mkdir -p build/module_classes build/dex
javac -J-Duser.language=en -encoding UTF-8 -source 8 -target 8 -Xlint:-options -cp "$AJ;build/api_classes" -d build/module_classes src/ddz/stage222/observer/Stage222Entry.java src/ddz/stage222/observer/P3Prelude.java
if [ -x "$BT/d8.bat" ]; then D8="$BT/d8.bat"; else D8="$BT/d8"; fi
if [ -x "$BT/aapt2.exe" ]; then AAPT2="$BT/aapt2.exe"; else AAPT2="$BT/aapt2"; fi
if [ -x "$BT/zipalign.exe" ]; then ZIPALIGN="$BT/zipalign.exe"; else ZIPALIGN="$BT/zipalign"; fi
if [ -x "$BT/apksigner.bat" ]; then APKSIGNER="$BT/apksigner.bat"; else APKSIGNER="$BT/apksigner"; fi
MSYS2_ARG_CONV_EXCL='*' "$D8" --release --lib "$AJ" --min-api 26 --output build/dex $(find build/module_classes -name '*.class')
MSYS2_ARG_CONV_EXCL='*' "$AAPT2" link -o build/base-unsigned.apk -I "$AJ" --manifest AndroidManifest.xml -A assets --min-sdk-version 26 --target-sdk-version 34 --version-code 1 --version-name 1.0-p1
PYTHONIOENCODING=utf-8 py -3 -c "
import zipfile
z=zipfile.ZipFile('build/base-unsigned.apk','a',zipfile.ZIP_DEFLATED)
z.write('build/dex/classes.dex','classes.dex')
z.close()
print(zipfile.ZipFile('build/base-unsigned.apk').namelist())
"
MSYS2_ARG_CONV_EXCL='*' "$ZIPALIGN" -f -p 4 build/base-unsigned.apk build/base-aligned.apk
MSYS2_ARG_CONV_EXCL='*' "$APKSIGNER" sign --ks build/stage222.keystore --ks-pass pass:stage222pass --key-pass pass:stage222pass --out build/stage222-observer-p1.apk build/base-aligned.apk
MSYS2_ARG_CONV_EXCL='*' "$APKSIGNER" verify build/stage222-observer-p1.apk
echo SIGN_OK
ls -la build/*.apk
