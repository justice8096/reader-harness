#!/usr/bin/env python3
"""Check every port of probe-numbers against probe/cases.json.

Runs the Python port in process, the JavaScript port with node and the
Lua port with lua or luajit (whichever is on PATH). A missing runtime is
reported as SKIP, not as a pass. Exit code 1 on any failure.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "probe" / "py"))
import probe_numbers  # noqa: E402

CASES = json.loads((ROOT / "probe" / "cases.json").read_text(encoding="utf-8"))["cases"]


def want(case):
    return [tuple(i) for i in case["items"]]


def run_py(case):
    r = probe_numbers.annotate(case["text"])
    return [(i["start"], i["end"], i["text"]) for i in r["items"]], r["unit"]["length"]


def run_js(case):
    node = shutil.which("node")
    if not node:
        return None
    script = (
        "import { annotate } from " + json.dumps((ROOT / "probe/ts/probe-numbers.mjs").as_uri()) + ";"
        "let t='';process.stdin.on('data',d=>t+=d).on('end',()=>{"
        "const r=annotate(t);"
        "console.log(JSON.stringify([r.items.map(i=>[i.start,i.end,i.text]),r.unit.length]))})"
    )
    out = subprocess.run([node, "--input-type=module", "-e", script], input=case["text"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    items, length = json.loads(out)
    return [tuple(i) for i in items], length


def run_lua(case):
    lua = shutil.which("luajit") or shutil.which("lua5.1") or shutil.which("lua")
    if not lua:
        return None
    out = subprocess.run([lua, str(ROOT / "probe/lua/run_case.lua")], input=case["text"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    items, length = [], None
    for line in out.splitlines():
        parts = line.split("\t")
        if parts[0] == "length":
            length = int(parts[1])
        else:
            items.append((int(parts[0]), int(parts[1]), parts[2]))
    return items, length


def main():
    failures = 0
    for port, fn in (("python", run_py), ("javascript", run_js), ("lua", run_lua)):
        first = fn(CASES[0])
        if first is None:
            print(f"SKIP {port}: runtime not found")
            continue
        bad = 0
        for case in CASES:
            items, length = fn(case)
            if items != want(case) or length != len(case["text"]):
                bad += 1
                print(f"FAIL {port} [{case['name']}]: got {items} len={length}, want {want(case)} len={len(case['text'])}")
        print(f"{'PASS' if not bad else 'FAIL'} {port}: {len(CASES) - bad}/{len(CASES)} cases")
        failures += bad
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
