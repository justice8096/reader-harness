#!/usr/bin/env python3
"""Differential test: the JavaScript and Lua ports must give exactly the
same items as the Python reference for thousands of random numbers, in
every language (en, fr, es, es-ES), each written the local way.

All numbers go into one text per language (with accented words between
them, to exercise code point offsets), and each port annotates it once.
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
NBSP, NNBSP = " ", " "
WORDS = ["café", "naïve", "été", "item", "and", "über", "à", "año", "hab"]


def groups(rng):
    return [str(rng.randint(1, 999))] + ["%03d" % rng.randint(0, 999) for _ in range(rng.randint(1, 3))]


def local_number(rng, lang):
    """A random number written the way the language writes numbers."""
    base = random_number(rng)
    r = rng.random()
    if lang == "fr":
        if r < 0.15:
            return f"{rng.randint(0, 25)}h{rng.randint(0, 59):02d}"
        if r < 0.22:
            return f"{rng.randint(0, 25)}h"
        if r < 0.40:
            s = rng.choice([" ", NBSP, NNBSP]).join(groups(rng))
            return s + ("," + str(rng.randint(0, 99)) if rng.random() < 0.3 else "")
        return base.replace(".", ",") if rng.random() < 0.5 else base
    if lang == "es-ES" and r < 0.3:
        s = rng.choice([".", " ", NBSP]).join(groups(rng))
        return s + ("," + str(rng.randint(0, 99)) if rng.random() < 0.3 else "")
    return base


def check(rng, lang):
    text = " ".join(f"{rng.choice(WORDS)} {local_number(rng, lang)}" for _ in range(3000))
    ref, ref_len = conformance.run_py(SPEC, text, lang)
    ok = True
    for port, fn in (("javascript", conformance.run_js), ("lua", conformance.run_lua)):
        res = fn(SPEC, text, lang)
        if res is None:
            print(f"SKIP {lang} {port}: runtime not found")
            continue
        items, length = res
        diffs = [(a, b) for a, b in zip(ref, items) if a != b]
        if len(items) != len(ref) or diffs or length != ref_len:
            ok = False
            print(f"FAIL {lang} {port}: {len(items)} items vs {len(ref)}; {len(diffs)} differ")
            for a, b in diffs[:5]:
                print(f"  python {a}\n  {port:6} {b}")
        else:
            print(f"PASS {lang} {port}: all {len(ref)} items match the Python reference")
    return ok


def main():
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1211)
    ok = True
    for lang in ("en", "fr", "es", "es-ES"):
        ok = check(rng, lang) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
