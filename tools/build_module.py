#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "src/bid_evaluator.js").read_text(encoding="utf-8")
play_evaluator = (ROOT / "src/play_evaluator.js").read_text(encoding="utf-8")
runtime_state = (ROOT / "src/runtime_state.js").read_text(encoding="utf-8")
pattern_generator = (ROOT / "src/pattern_generator.js").read_text(encoding="utf-8")
play_search = (ROOT / "src/play_search.js").read_text(encoding="utf-8")
hook = (ROOT / "src/runtime_hook.js").read_text(encoding="utf-8")
prelude = "(function(){\n" + "\n".join([source, play_evaluator, runtime_state, pattern_generator, play_search, hook]) + "\n})();\n"
(ROOT / "src/ai_prelude.js").write_text(prelude, encoding="utf-8")


def java_escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
    )


# Keep each constant comfortably below the JVM 65,535-byte CONSTANT_Utf8 limit.
# JS is assembled at class initialization, so the compiler never folds the whole
# injected prelude into one oversized String constant.
chunk_chars = 8000
chunks = [prelude[i:i + chunk_chars] for i in range(0, len(prelude), chunk_chars)]
if not chunks:
    chunks = [""]

fields = []
for index, chunk in enumerate(chunks):
    fields.append(
        "    private static final String PART_" + str(index) + ' = "' + java_escape(chunk) + '";'
    )
append_lines = [
    "        out.append(PART_" + str(index) + ");"
    for index in range(len(chunks))
]
java = (
    "package ddz.aienhance;\n\n"
    "/** Generated from src/*.js; do not edit by hand. */\n"
    "final class AIEnhancePrelude {\n"
    "    private AIEnhancePrelude() {}\n\n"
    + "\n".join(fields)
    + "\n\n"
    "    static final String JS = build();\n\n"
    "    private static String build() {\n"
    "        StringBuilder out = new StringBuilder(" + str(len(prelude)) + ");\n"
    + "\n".join(append_lines)
    + "\n        return out.toString();\n"
    "    }\n"
    "}\n"
)
(ROOT / "android/src/ddz/aienhance/AIEnhancePrelude.java").write_text(java, encoding="utf-8")
print(
    f"generated {ROOT / 'src/ai_prelude.js'} ({len(prelude)} chars); "
    f"{len(chunks)} Java string chunks; generated {ROOT / 'android/src/ddz/aienhance/AIEnhancePrelude.java'}"
)
