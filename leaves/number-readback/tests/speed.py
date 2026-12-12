#!/usr/bin/env python3
"""Each port must read a hostile page quickly: no step may cost time that grows
with the square of the page length. Fails if any port takes over 1 second on
any input. Runs the JavaScript and Lua ports too when node and luajit (or lua)
are on the path.

  python3 leaves/number-readback/tests/speed.py
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

LEAF = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LEAF / "py"))
import number_readback as nr  # noqa: E402

LIMIT = 1.0
LANGS = ["en", "fr", "es", "es-ES"]
# (name, unit, count, tail): the text is unit * count + tail
INPUTS = [
    ("digits and spaces", "1 ", 20000, ""),
    ("narrow no-break spaces", "1 ", 20000, "x"),
    ("commas", "1,", 20000, ""),
    ("points", "1.", 20000, ""),
    ("French hours", "9h", 20000, ""),
    ("one long number", "9", 100000, ""),
    ("mixed", "12 345,6.", 5000, ""),
]

JS = """
import { annotate } from %r
const [inputs, langs] = process.argv.slice(-2).map(a => JSON.parse(a))
let worst = 0
for (const [name, unit, n, tail] of inputs) for (const lang of langs) {
  const t = unit.repeat(n) + tail, s = performance.now(); annotate(t, 'u', lang)
  worst = Math.max(worst, (performance.now() - s) / 1000) }
console.log(worst)
"""

LUA = """
package.path = %r .. "/?.lua;" .. package.path
local nr = require("number_readback")
local worst = 0
for line in io.lines() do
  local unit, n, tail, lang = line:match("^(.-)\\t(%%d+)\\t(.-)\\t(.+)$")
  local t = string.rep(unit, tonumber(n)) .. tail
  local s = os.clock(); nr.annotate(t, "u", lang); worst = math.max(worst, os.clock() - s)
end
print(worst)
"""


def python_worst():
    worst = 0.0
    for _, unit, n, tail in INPUTS:
        for lang in LANGS:
            t = unit * n + tail
            s = time.perf_counter()
            nr.annotate(t, "u", lang)
            worst = max(worst, time.perf_counter() - s)
    return worst


def js_worst():
    import json
    node = shutil.which("node")
    if not node:
        return None
    src = JS % str(LEAF / "js" / "number-readback.mjs")
    out = subprocess.run([node, "--input-type=module", "-e", src, json.dumps(INPUTS), json.dumps(LANGS)],
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def lua_worst():
    lua = shutil.which("luajit") or shutil.which("lua")
    if not lua:
        return None
    lines = "".join(f"{u}\t{n}\t{t}\t{lang}\n" for _, u, n, t in INPUTS for lang in LANGS)
    out = subprocess.run([lua, "-e", LUA % str(LEAF / "lua")], input=lines,
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def main():
    failed = False
    for name, fn in (("python", python_worst), ("javascript", js_worst), ("lua", lua_worst)):
        worst = fn()
        if worst is None:
            print(f"SKIP {name}: not installed")
            continue
        ok = worst <= LIMIT
        failed |= not ok
        print(f"{'PASS' if ok else 'FAIL'} {name}: slowest hostile page took {worst:.2f} s (limit {LIMIT:.0f} s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
