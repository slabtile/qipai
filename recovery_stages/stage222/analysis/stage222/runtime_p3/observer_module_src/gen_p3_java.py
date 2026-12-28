from pathlib import Path

base = Path(__file__).resolve().parent
js = (base / 'p3_prelude.js').read_text(encoding='utf-8')
lines = js.splitlines()


def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"').replace('\t', '\\t')


parts = []
for i, ln in enumerate(lines):
    suffix = '\\n' if i < len(lines) - 1 else ''
    parts.append('            + "' + esc(ln) + suffix + '"')
out = (
    'package ddz.stage222.observer;\n\n'
    '/** Stage222 P3 prelude JS: runtime export-getter proxy + SetLoadDefs passthrough wrapper. */\n'
    'final class P3Prelude {\n'
    '    private P3Prelude() {}\n\n'
    '    static final String JS = ""\n'
    + '\n'.join(parts)
    + ';\n}\n'
)
dst = base / 'observer_module' / 'src' / 'ddz' / 'stage222' / 'observer' / 'P3Prelude.java'
dst.write_text(out, encoding='utf-8')
print('lines', len(lines), 'bytes', len(out), '->', dst)
