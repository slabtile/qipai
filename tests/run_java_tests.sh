#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
OUT="$ROOT/build/java_test"
rm -rf "$OUT"
mkdir -p "$OUT/classes" "$OUT/app-full" "$OUT/app-badsig" "$OUT/app-noexec"
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -d "$OUT/classes" \
  $(find tests/java_stubs -name '*.java') \
  android/src/ddz/aienhance/DDZAIEnhanceEntry.java \
  android/src/ddz/aienhance/AIEnhancePrelude.java
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -d "$OUT/app-full" \
  $(find tests/java_test/appsrc_full -name '*.java')
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -d "$OUT/app-badsig" \
  $(find tests/java_test/appsrc_badsig -name '*.java')
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -d "$OUT/app-noexec" \
  $(find tests/java_test/appsrc_noexec -name '*.java')
javac -encoding UTF-8 -source 8 -target 8 -Xlint:-options -cp "$OUT/classes" -d "$OUT/classes" \
  $(find tests/java_test/src -name '*.java')
java -cp "$OUT/classes" ddz.aienhance.DDZAIEnhanceEntryTest \
  "$OUT/app-full" "$OUT/app-badsig" "$OUT/app-noexec"
