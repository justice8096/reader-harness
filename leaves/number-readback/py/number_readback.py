"""number-readback: give every number on a page a read-back form.

For each number the tool returns:
  label       the number in English words, as it is written
  suggestion  the digits in groups of three, only for long ungrouped numbers
  kind        "number", or "code" for digit strings with a leading zero

It reads what is written and does not interpret it: 22/7 is
"twenty-two slash seven", 1.2.3 is "one dot two dot three".
No model and no network access. Offsets are Unicode code points.
"""
import re

TOOL = {"id": "number-readback", "version": "0.1.0"}
PATTERN = re.compile(r"[0-9]+(?:[.,:/][0-9]+)*")

ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
        "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
        "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
SCALES = ["", "thousand", "million", "billion", "trillion"]
SEP_WORDS = {",": "comma", ".": "dot", ":": "colon", "/": "slash"}


def below_thousand(n):
    words = []
    if n >= 100:
        words += [ONES[n // 100], "hundred"]
        n %= 100
    if n >= 20:
        words.append(TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else ""))
    elif n > 0:
        words.append(ONES[n])
    return words


def digits(s):
    return " ".join(ONES[int(c)] for c in s)


def integer(s):
    """Words for a run of digits. Very long runs fall back to digit by digit."""
    if len(s) > 15:
        return digits(s)
    n = int(s)
    if n == 0:
        return "zero"
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    words = []
    for i in range(len(groups) - 1, -1, -1):
        if groups[i]:
            words += below_thousand(groups[i])
            if SCALES[i]:
                words.append(SCALES[i])
    return " ".join(words)


def group3(s, from_left=False):
    """Digits in groups of three: '250000' -> '250 000'.
    Quantities are grouped from the right, codes from the left ('00123' -> '001 23')."""
    if from_left:
        return " ".join(s[i:i + 3] for i in range(0, len(s), 3))
    head = len(s) % 3 or 3
    return " ".join([s[:head]] + [s[i:i + 3] for i in range(head, len(s), 3)])


def part(s):
    """One digit run inside a longer number. A leading zero is read digit by
    digit so no digit is lost ('05' is 'zero five', not 'five')."""
    return digits(s) if len(s) > 1 and s[0] == "0" else integer(s)


def read(text):
    """Return (kind, label, suggestion or None) for one matched number."""
    parts = re.split(r"([.,:/])", text)
    nums, seps = parts[0::2], parts[1::2]

    if not seps:
        if len(text) > 1 and text[0] == "0":
            return "code", digits(text), group3(text, from_left=True) if len(text) >= 5 else None
        return "number", integer(text), group3(text) if len(text) >= 5 else None

    # thousands with commas, optional decimal part: 1,000,000 or 4,096.5
    comma_end = len(seps)
    if seps[-1] == "." and len(seps) >= 2:
        comma_end = len(seps) - 1
    if (all(s == "," for s in seps[:comma_end]) and comma_end > 0
            and 1 <= len(nums[0]) <= 3 and nums[0][0] != "0"
            and all(len(g) == 3 for g in nums[1:comma_end + 1])):
        label = integer("".join(nums[:comma_end + 1]))
        if comma_end < len(seps):
            label += " point " + digits(nums[-1])
        return "number", label, None

    # one decimal point: 3.14
    if seps == ["."]:
        return "number", part(nums[0]) + " point " + digits(nums[1]), None

    # clock time: 7:45, 9:00, 7:05
    # (an hour with a leading zero, like 01:10, is read part by part so the zero is kept)
    if (seps == [":"] and (len(nums[0]) == 1 or nums[0][0] != "0") and int(nums[0]) <= 24
            and len(nums[1]) == 2 and int(nums[1]) < 60):
        h, m = integer(nums[0]), int(nums[1])
        if m == 0:
            return "number", h + " o'clock", None
        if m < 10:
            return "number", h + " oh " + ONES[m], None
        return "number", h + " " + integer(nums[1]), None

    # anything else: read each part and name each separator
    words = [part(nums[0])]
    for sep, num in zip(seps, nums[1:]):
        words += [SEP_WORDS[sep], part(num)]
    return "number", " ".join(words), None


def annotate(text, unit_id="unit"):
    items = []
    for m in PATTERN.finditer(text):
        kind, label, suggestion = read(m.group(0))
        item = {"start": m.start(), "end": m.end(), "kind": kind, "text": m.group(0), "label": label}
        if suggestion:
            item["suggestion"] = suggestion
        items.append(item)
    return {"schema": "rh-annotation/1", "tool": dict(TOOL),
            "unit": {"id": unit_id, "length": len(text)}, "items": items}


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(annotate(sys.stdin.read()), ensure_ascii=False, indent=2))
