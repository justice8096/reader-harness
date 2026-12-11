#!/usr/bin/env python3
"""Differential test: the JavaScript and Lua ports must give exactly the
same items as the Python reference for thousands of random numbers.

All numbers go into one text (with accented words between them, to
exercise code point offsets), and each port annotates it once.
"""
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools"))
from roundtrip import random_number  # noqa: E402
import conformance  # noqa: E402

SPEC = conformance.REGISTRY["number-readback"]


def main():
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1211)
    words = ["café", "naïve", "été", "item", "and", "über"]
    text = " ".join(f"{rng.choice(words)} {random_number(rng)}" for _ in range(5000))
    ref, ref_len = conformance.run_py(SPEC, text)
    ok = True
    for port, fn in (("javascript", conformance.run_js), ("lua", conformance.run_lua)):
        res = fn(SPEC, text)
        if res is None:
            print(f"SKIP {port}: runtime not found")
            continue
        items, length = res
        diffs = [(a, b) for a, b in zip(ref, items) if a != b]
        if len(items) != len(ref) or diffs or length != ref_len:
            ok = False
            print(f"FAIL {port}: {len(items)} items vs {len(ref)}; {len(diffs)} differ")
            for a, b in diffs[:5]:
                print(f"  python {a}\n  {port:6} {b}")
        else:
            print(f"PASS {port}: all {len(ref)} items match the Python reference")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
