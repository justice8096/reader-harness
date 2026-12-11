#!/usr/bin/env python3
"""Check every port of every tool against that tool's case file.

Tools are listed in tools/tools.json. Each case item is a list in this
order: start, end, text, kind, label, suggestion. A case may give only the
first few fields; only those are compared. A case may set "lang" (the
document language tag) for tools that read numbers in several languages. A missing runtime is reported
as SKIP, not as a pass. Exit code 1 on any failure.

Usage: conformance.py [TOOL ...]   (default: all tools)
"""
import importlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "tools" / "tools.json").read_text(encoding="utf-8"))["tools"]
FIELDS = ["start", "end", "text", "kind", "label", "suggestion"]


def row(item):
    return [item.get(f) if f in item else None for f in FIELDS]


def run_py(spec, text, lang="en"):
    sys.path.insert(0, str(ROOT / spec["py"][0]))
    mod = importlib.import_module(spec["py"][1])
    r = mod.annotate(text, "unit", lang) if lang != "en" else mod.annotate(text)
    return [row(i) for i in r["items"]], r["unit"]["length"]


def run_js(spec, text, lang="en"):
    node = shutil.which("node")
    if not node:
        return None
    script = (
        "import { annotate } from " + json.dumps((ROOT / spec["js"]).as_uri()) + ";"
        "let t='';process.stdin.on('data',d=>t+=d).on('end',()=>{const r=annotate(t,'unit'," + json.dumps(lang) + ");"
        "console.log(JSON.stringify([r.items.map(({_u16,...i})=>i),r.unit.length]))})"
    )
    out = subprocess.run([node, "--input-type=module", "-e", script], input=text,
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    items, length = json.loads(out)
    return [row(i) for i in items], length


def run_lua(spec, text, lang="en"):
    lua = shutil.which("luajit") or shutil.which("lua5.1") or shutil.which("lua")
    if not lua:
        return None
    out = subprocess.run([lua, str(ROOT / "tools" / "lua_case.lua"), str(ROOT / spec["lua"][0]), spec["lua"][1], lang],
                         input=text, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    items, length = [], None
    for line in out.splitlines():
        p = line.split("\t")
        if p[0] == "length":
            length = int(p[1])
        else:
            items.append([int(p[0]), int(p[1]), p[2], p[3] or None, p[4] or None, p[5] or None])
    return items, length


def compare(got, want):
    """Compare only the fields the case gives; a null suggestion means none."""
    if len(got) != len(want):
        return False
    for g, w in zip(got, want):
        for k, wv in enumerate(w):
            if g[k] != wv:
                return False
    return True


def main():
    names = sys.argv[1:] or list(REGISTRY)
    failures = 0
    for name in names:
        spec = REGISTRY[name]
        cases = json.loads((ROOT / spec["cases"]).read_text(encoding="utf-8"))["cases"]
        for port, fn in (("python", run_py), ("javascript", run_js), ("lua", run_lua)):
            if fn(spec, cases[0]["text"]) is None:
                print(f"SKIP {name} {port}: runtime not found")
                continue
            bad = 0
            for case in cases:
                try:
                    items, length = fn(spec, case["text"], case.get("lang", "en"))
                except subprocess.CalledProcessError as e:
                    items, length = [f"crashed: {(e.stderr or '').strip()[-200:]}"], None
                if not compare(items, case["items"]) or length != len(case["text"]):
                    bad += 1
                    print(f"FAIL {name} {port} [{case['name']}]:\n  got  {items}\n  want {case['items']}")
            print(f"{'PASS' if not bad else 'FAIL'} {name} {port}: {len(cases) - bad} of {len(cases)} cases")
            failures += bad
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
