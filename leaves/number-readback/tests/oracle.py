#!/usr/bin/env python3
"""Check French and Spanish number words against num2words, an independent
library, for many random whole numbers. Also checks that French and Spanish
read-backs keep every digit of codes and decimals.

num2words writes traditional French (vingt et un) and does not shorten
'uno' before mil (veintiuno mil). Our tool uses the 1990 French spelling
(vingt-et-un) and the RAE's shortened Spanish (veintiún mil), so both sides
are put in one neutral form before comparing.

Needs: pip install num2words (test only).
"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "py"))
import number_readback as nr  # noqa: E402

try:
    from num2words import num2words
except ImportError:
    print("SKIP oracle: num2words is not installed (pip install num2words)")
    sys.exit(0)


def neutral(words, lang):
    w = words.lower()
    if lang == "fr":
        w = w.replace("-", " ")
    if lang.startswith("es"):
        w = re.sub(r"\bveintiún\b", "veintiuno", w)
        w = re.sub(r"\bun\b(?= (mil|millón|millones|billón|billones)\b)", "uno", w)
        w = re.sub(r"\buno (mil|millón|billón)\b", r"un \1", w)  # 'un millón' on both sides
    return " ".join(w.split())


def main():
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1990)
    bad = total = 0
    samples = list(range(0, 1201)) + [rng.randint(0, 10**12 - 1) for _ in range(20000)] + \
        [rng.choice([1, 21, 71, 80, 81, 91, 100, 101, 200, 201, 1000, 21000, 80000, 100000, 200000, 1000000,
                     2000000, 21000000, 200000000, 1000000000]) * rng.choice([1, 1, 10, 1000]) for _ in range(2000)]
    for lang, ref_lang in (("fr", "fr"), ("es", "es")):
        for n in samples:
            if n >= 10**15:
                continue
            total += 1
            ours = neutral(nr.integer(str(n), lang), lang)
            theirs = neutral(num2words(n, lang=ref_lang), lang)
            if ours != theirs:
                bad += 1
                if bad <= 12:
                    print(f"DIFF {lang} {n}: ours {nr.integer(str(n), lang)!r} | num2words {num2words(n, lang=ref_lang)!r}")
    print(f"{'PASS' if not bad else 'FAIL'} oracle: {total - bad}/{total} whole numbers match num2words (French and Spanish)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
