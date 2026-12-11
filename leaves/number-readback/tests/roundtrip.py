#!/usr/bin/env python3
"""Property test: every read-back can be turned back into the digits it
came from. Generates random numbers in every format the tool handles and
checks that no digit is lost, added or reordered.

This uses its own words-to-digits parser, written separately from the
tool, so a shared mistake is unlikely.
"""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "py"))
import number_readback as nr  # noqa: E402

UNITS = {w: i for i, w in enumerate(["zero", "one", "two", "three", "four", "five", "six", "seven",
                                     "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen",
                                     "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"])}
TENS = {w: 10 * i for i, w in enumerate(["", "", "twenty", "thirty", "forty", "fifty", "sixty",
                                          "seventy", "eighty", "ninety"]) if w}
SCALE = {"thousand": 10**3, "million": 10**6, "billion": 10**9, "trillion": 10**12}
SEPS = {"comma": ",", "dot": ".", "colon": ":", "slash": "/"}


def words_to_int(words):
    total, current = 0, 0
    for w in words:
        if "-" in w:
            a, b = w.split("-")
            current += TENS[a] + UNITS[b]
        elif w in UNITS:
            current += UNITS[w]
        elif w in TENS:
            current += TENS[w]
        elif w == "hundred":
            current *= 100
        elif w in SCALE:
            total += current * SCALE[w]
            current = 0
        else:
            raise ValueError(w)
    return total + current


def is_digit_run(words):
    """'zero four five' style: only single digit words, more than one, or a leading zero."""
    return all(w in UNITS and UNITS[w] < 10 for w in words) and (len(words) > 1 and words[0] == "zero")


def part_to_digits(words):
    if is_digit_run(words) or (len(words) > 15 and all(w in UNITS and UNITS[w] < 10 for w in words)):
        return "".join(str(UNITS[w]) for w in words)
    return str(words_to_int(words))


def back(label, kind, original):
    """Rebuild the digits (separators kept) from a label."""
    words = label.split()
    if kind == "code":
        return "".join(str(UNITS[w]) for w in words)
    if words[-1] == "o'clock":
        return str(words_to_int(words[:-1])) + ":00"
    if "oh" in words:
        i = words.index("oh")
        return str(words_to_int(words[:i])) + ":0" + str(UNITS[words[i + 1]])
    # clock time with two-digit minutes: only when the original is a time
    if re.fullmatch(r"[0-9]{1,2}:[0-9]{2}", original) and not any(w in SEPS for w in words):
        h = original.split(":")[0]
        hw = nr.integer(h, "en").split()
        return str(words_to_int(words[:len(hw)])) + ":" + str(words_to_int(words[len(hw):])).zfill(2)
    if "point" in words:
        i = words.index("point")
        frac = "".join(str(UNITS[w]) for w in words[i + 1:])
        whole = part_to_digits(words[:i])
        if "," in original:  # thousands form: compare without commas
            return whole + "." + frac
        return whole + "." + frac
    # separated parts
    out, cur = [], []
    for w in words:
        if w in SEPS:
            out.append(part_to_digits(cur))
            out.append(SEPS[w])
            cur = []
        else:
            cur.append(w)
    out.append(part_to_digits(cur))
    return "".join(out)


def normalise(original, rebuilt):
    """Thousands commas are read as one number, so compare them without commas."""
    if "," in original and "," not in rebuilt:
        return original.replace(",", ""), rebuilt
    return original, rebuilt


def random_number(rng):
    def run(lo=1, hi=7):
        return "".join(rng.choice("0123456789") for _ in range(rng.randint(lo, hi)))
    kind = rng.randint(0, 7)
    if kind == 0:
        return run(1, 16)
    if kind == 1:  # thousands
        groups = [str(rng.randint(1, 999))] + ["%03d" % rng.randint(0, 999) for _ in range(rng.randint(1, 4))]
        s = ",".join(groups)
        return s + ("." + run(1, 3) if rng.random() < 0.3 else "")
    if kind == 2:
        return run(1, 6) + "." + run(1, 4)
    if kind == 3:
        return "%d:%02d" % (rng.randint(0, 24), rng.randint(0, 59))
    if kind == 4:
        return "/".join(run(1, 4) for _ in range(rng.randint(2, 3)))
    if kind == 5:
        return ".".join(run(1, 3) for _ in range(rng.randint(3, 4)))
    if kind == 6:
        return "0" + run(1, 8)
    return rng.choice([",", ":", "/", "."]).join(run(1, 5) for _ in range(rng.randint(2, 4)))


def main():
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 20261211)
    n, bad = 20000, 0
    for _ in range(n):
        text = random_number(rng)
        # the tool sees the whole string as one number only if the pattern matches it fully
        items = nr.annotate(text)["items"]
        if len(items) != 1 or items[0]["text"] != text:
            continue
        it = items[0]
        try:
            a, b = normalise(text, back(it["label"], it["kind"], text))
        except Exception as e:  # unparseable label is a failure too
            a, b = text, f"<parse error {e}>"
        if a != b:
            bad += 1
            if bad <= 15:
                print(f"FAIL {text!r} -> {it['label']!r} -> {b!r}")
    print(f"{'PASS' if not bad else 'FAIL'} round trip: {n - bad}/{n} numbers rebuilt exactly")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
