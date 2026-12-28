#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
SDK="C:/Users/17638/AppData/Local/Android/Sdk"
BT="$SDK/build-tools/36.0.0"
AJ="$SDK/platforms/android-35/android.jar"
rm -rf build/module_classes build/dex build/base-unsigned.apk build/base-aligned.apk build/stage222-observer-p1.apk build/stage222-observer-p1.apk.idsig
mkdir -p build/module_classes build/dex
MSYS2_ARG_CONV_EXCL='*' javac -J-Duser.language=en -encoding UTF-8 -source 8 -target 8 -Xlint:-options -cp "$AJ;build/api_classes" -d build/module_classes src/ddz/stage222/observer/Stage222Entry.java src/ddz/stage222/observer/P3Prelude.java
MSYS2_ARG_CONV_EXCL='*' "$BT/d8.bat" --release --lib "$AJ" --min-api 26 --output build/dex $(find build/module_classes -name '*.class')
MSYS2_ARG_CONV_EXCL='*' "$BT/aapt2.exe" link -o build/base-unsigned.apk -I "$AJ" --manifest AndroidManifest.xml -A assets --min-sdk-version 26 --target-sdk-version 34 --version-code 1 --version-name 1.0-p1
PYTHONIOENCODING=utf-8 py -3 -c "
import zipfile
z=zipfile.ZipFile('build/base-unsigned.apk','a',zipfile.ZIP_DEFLATED)
z.write('build/dex/classes.dex','classes.dex')
z.close()
print(zipfile.ZipFile('build/base-unsigned.apk').namelist())
"
MSYS2_ARG_CONV_EXCL='*' "$BT/zipalign.exe" -f -p 4 build/base-unsigned.apk build/base-aligned.apk
MSYS2_ARG_CONV_EXCL='*' "$BT/apksigner.bat" sign --ks build/stage222.keystore --ks-pass pass:stage222pass --key-pass pass:stage222pass --out build/stage222-observer-p1.apk build/base-aligned.apk
MSYS2_ARG_CONV_EXCL='*' "$BT/apksigner.bat" verify build/stage222-observer-p1.apk
echo SIGN_OK
ls -la build/*.apk
