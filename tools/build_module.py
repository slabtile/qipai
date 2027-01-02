#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "src/bid_evaluator.js").read_text(encoding="utf-8")
play_evaluator = (ROOT / "src/play_evaluator.js").read_text(encoding="utf-8")
play_search = (ROOT / "src/play_search.js").read_text(encoding="utf-8")
hook = (ROOT / "src/runtime_hook.js").read_text(encoding="utf-8")
prelude = "(function(){\n" + "\n".join([source, play_evaluator, play_search, hook]) + "\n})();\n"
(ROOT / "src/ai_prelude.js").write_text(prelude, encoding="utf-8")

def java_escape(line: str) -> str:
    return line.replace("\\", "\\\\").replace('"', '\\"').replace("\t", "\\t")

lines = prelude.splitlines()
parts = []
for i, line in enumerate(lines):
    suffix = "\\n" if i < len(lines) - 1 else ""
    parts.append('            + "' + java_escape(line) + suffix + '"')
java = (
    "package ddz.aienhance;\n\n"
    "/** Generated from src/ai_prelude.js; do not edit by hand. */\n"
    "final class AIEnhancePrelude {\n"
    "    private AIEnhancePrelude() {}\n\n"
    '    static final String JS = ""\n'
    + "\n".join(parts)
    + ";\n}\n"
)
(ROOT / "android/src/ddz/aienhance/AIEnhancePrelude.java").write_text(java, encoding="utf-8")
print(f"generated {ROOT / 'src/ai_prelude.js'} ({len(prelude)} chars)")
print(f"generated {ROOT / 'android/src/ddz/aienhance/AIEnhancePrelude.java'} ({len(java)} chars)")
