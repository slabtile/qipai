#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python tools/build_module.py
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
if [ -z "$SDK" ]; then
  echo "ERROR: set ANDROID_SDK_ROOT or ANDROID_HOME." >&2
  exit 2
fi
BT="$SDK/build-tools/36.0.0"
AJ="$SDK/platforms/android-35/android.jar"
if [ ! -f "$AJ" ]; then echo "ERROR: missing $AJ" >&2; exit 2; fi
for tool in d8 aapt2 zipalign apksigner; do
  if [ ! -f "$BT/$tool.bat" ] && [ ! -f "$BT/$tool" ] && [ ! -f "$BT/$tool.exe" ]; then
    echo "ERROR: missing Android build tool $tool under $BT" >&2; exit 2
  fi
done
API="${XPOSED_API_JAR:-$ROOT/build/api_classes}"
if [ ! -f "$API" ] && [ ! -d "$API" ]; then
  echo "ERROR: set XPOSED_API_JAR to an LSPosed/Xposed API jar, or provide build/api_classes." >&2
  exit 2
fi
if [[ "$(uname -s)" == MINGW* || "$(uname -s)" == MSYS* || "$(uname -s)" == CYGWIN* ]]; then SEP=';'; else SEP=':'; fi
rm -rf build/classes build/dex
mkdir -p build/classes build/dex
rm -f build/ddz-ai-unsigned.apk build/ddz-ai-aligned.apk build/DDZ_AI_Enhance.apk
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options \
  -cp "$AJ$SEP$API" -d build/classes \
  android/src/ddz/aienhance/DDZAIEnhanceEntry.java \
  android/src/ddz/aienhance/AIEnhancePrelude.java
if [ -f "$BT/d8.bat" ]; then D8="$BT/d8.bat"; else D8="$BT/d8"; fi
if [ -f "$BT/aapt2.exe" ]; then AAPT2="$BT/aapt2.exe"; elif [ -f "$BT/aapt2.bat" ]; then AAPT2="$BT/aapt2.bat"; else AAPT2="$BT/aapt2"; fi
if [ -f "$BT/zipalign.exe" ]; then ZIPALIGN="$BT/zipalign.exe"; elif [ -f "$BT/zipalign.bat" ]; then ZIPALIGN="$BT/zipalign.bat"; else ZIPALIGN="$BT/zipalign"; fi
if [ -f "$BT/apksigner.bat" ]; then APKSIGNER="$BT/apksigner.bat"; elif [ -f "$BT/apksigner.exe" ]; then APKSIGNER="$BT/apksigner.exe"; else APKSIGNER="$BT/apksigner"; fi
MSYS2_ARG_CONV_EXCL='*' "$D8" --release --lib "$AJ" --min-api 26 --output build/dex $(find build/classes -name '*.class')
MSYS2_ARG_CONV_EXCL='*' "$AAPT2" link -o build/ddz-ai-unsigned.apk -I "$AJ" \
  --manifest android/AndroidManifest.xml -A android/assets \
  --min-sdk-version 26 --target-sdk-version 34 --version-code 1 --version-name 1.0.0
PYTHONIOENCODING=utf-8 python - <<'PY'
import zipfile
apk='build/ddz-ai-unsigned.apk'
with zipfile.ZipFile(apk,'a',zipfile.ZIP_DEFLATED) as z:
    z.write('build/dex/classes.dex','classes.dex')
PY
MSYS2_ARG_CONV_EXCL='*' "$ZIPALIGN" -f -p 4 build/ddz-ai-unsigned.apk build/ddz-ai-aligned.apk
if [ ! -f build/ddz-ai.keystore ]; then
  keytool -genkeypair -keystore build/ddz-ai.keystore -storepass ddzai123 -keypass ddzai123 \
    -alias ddzai -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=DDZ AI Enhance, OU=Local, O=DDZ, L=Local, ST=Local, C=CN"
fi
MSYS2_ARG_CONV_EXCL='*' "$APKSIGNER" sign --ks build/ddz-ai.keystore \
  --ks-pass pass:ddzai123 --key-pass pass:ddzai123 \
  --out build/DDZ_AI_Enhance.apk build/ddz-ai-aligned.apk
MSYS2_ARG_CONV_EXCL='*' "$APKSIGNER" verify build/DDZ_AI_Enhance.apk
ls -lh build/DDZ_AI_Enhance.apk
