"""number-readback: give every number on a page a read-back form.

For each number the tool returns:
  label       the number in words, as it is written
  suggestion  the digits in groups of three, only for long ungrouped numbers
  kind        "number", or "code" for digit strings with a leading zero

It reads what is written and does not interpret it: 22/7 is
"twenty-two slash seven", 1.2.3 is "one dot two dot three".

Languages (chosen from the document's language tag):
  en             English. Decimal point, comma thousands.
  fr             French, 1990 reform spelling (vingt-et-un, deux-cent-un).
                 Decimal comma, space thousands, times like 7h45.
  es             Spanish, written as in Panama, Mexico and the US:
                 decimal point, comma thousands. Also es-PA, es-MX, es-419.
  es-ES          Spanish as in Spain: decimal comma, point or space thousands.

No model and no network access. Offsets are Unicode code points.
"""
import re

TOOL = {"id": "number-readback", "version": "0.2.0"}

NBSP, NNBSP = " ", " "

# ---------------------------------------------------------------- English

EN_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
           "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
           "seventeen", "eighteen", "nineteen"]
EN_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
EN_SCALES = ["", "thousand", "million", "billion", "trillion"]


def en_below_thousand(n):
    words = []
    if n >= 100:
        words += [EN_ONES[n // 100], "hundred"]
        n %= 100
    if n >= 20:
        words.append(EN_TENS[n // 10] + ("-" + EN_ONES[n % 10] if n % 10 else ""))
    elif n > 0:
        words.append(EN_ONES[n])
    return words


def en_integer(n):
    if n == 0:
        return "zero"
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    words = []
    for i in range(len(groups) - 1, -1, -1):
        if groups[i]:
            words += en_below_thousand(groups[i])
            if EN_SCALES[i]:
                words.append(EN_SCALES[i])
    return " ".join(words)


def en_time(h, m):
    hw = en_integer(h)
    if m == 0:
        return hw + " o'clock"
    if m < 10:
        return hw + " oh " + EN_ONES[m]
    return hw + " " + en_integer(m)

# ---------------------------------------------------------------- French (1990 reform)

FR_ONES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf",
           "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize"]
FR_TENS = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def fr_below_hundred(n, final=True):
    if n <= 16:
        return FR_ONES[n]
    if n < 20:
        return "dix-" + FR_ONES[n - 10]
    if n < 70:
        t, u = divmod(n, 10)
        if u == 0:
            return FR_TENS[t]
        return FR_TENS[t] + ("-et-un" if u == 1 else "-" + FR_ONES[u])
    if n < 80:
        rest = n - 60
        return "soixante-" + ("et-onze" if rest == 11 else fr_below_hundred(rest))
    if n == 80:
        return "quatre-vingts" if final else "quatre-vingt"
    return "quatre-vingt-" + fr_below_hundred(n - 80)


def fr_below_thousand(n, final=True):
    """final: nothing but a noun (million, milliard) follows, so vingt and
    cent keep their plural s (quatre-vingts, deux-cents)."""
    h, r = divmod(n, 100)
    parts = []
    if h == 1:
        parts.append("cent")
    elif h > 1:
        parts.append(FR_ONES[h] + "-cent" + ("s" if r == 0 and final else ""))
    if r or not parts:
        parts.append(fr_below_hundred(r, final))
    return "-".join(parts)


def fr_integer(n):
    if n == 0:
        return "zéro"
    trillions, rest = divmod(n, 10**12)
    billions, rest = divmod(rest, 10**9)
    millions, rest = divmod(rest, 10**6)
    thousands, units = divmod(rest, 1000)
    words = []
    if trillions:
        words.append(f"{fr_below_thousand(trillions)} billion{'s' if trillions > 1 else ''}")
    if billions:
        words.append(f"{fr_below_thousand(billions)} milliard{'s' if billions > 1 else ''}")
    if millions:
        words.append(f"{fr_below_thousand(millions)} million{'s' if millions > 1 else ''}")
    tail = []
    if thousands == 1:
        tail.append("mille")
    elif thousands:
        tail.append(fr_below_thousand(thousands, final=False) + "-mille")
    if units:
        tail.append(fr_below_thousand(units))
    if tail:
        words.append("-".join(tail))
    return " ".join(words)


def fr_hours(h):
    if h == 1:
        return "une heure"
    w = fr_integer(h)
    if w.endswith("-et-un"):
        w = w[:-2] + "une"  # vingt-et-une heures
    return w + " heures"


def fr_time(h, m):
    if m == 0:
        return fr_hours(h)
    return fr_hours(h) + " " + fr_integer(m)

# ---------------------------------------------------------------- Spanish

ES_ONES = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve",
           "diez", "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete",
           "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés",
           "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"]
ES_TENS = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta",
           8: "ochenta", 9: "noventa"}
ES_HUNDREDS = {1: "ciento", 2: "doscientos", 3: "trescientos", 4: "cuatrocientos", 5: "quinientos",
               6: "seiscientos", 7: "setecientos", 8: "ochocientos", 9: "novecientos"}


def es_below_hundred(n):
    if n < 30:
        return ES_ONES[n]
    t, u = divmod(n, 10)
    return ES_TENS[t] + (" y " + ES_ONES[u] if u else "")


def es_below_thousand(n):
    h, r = divmod(n, 100)
    if h == 1 and r == 0:
        return "cien"
    parts = []
    if h:
        parts.append(ES_HUNDREDS[h])
    if r or not parts:
        parts.append(es_below_hundred(r))
    return " ".join(parts)


def es_apocope(words):
    """'uno' becomes 'un' before mil, millón, billón: veintiún mil, un millón."""
    if words.endswith("veintiuno"):
        return words[:-len("veintiuno")] + "veintiún"
    if words == "uno" or words.endswith(" uno"):
        return words[:-3] + "un"
    return words


def es_below_million(n):
    thousands, units = divmod(n, 1000)
    parts = []
    if thousands == 1:
        parts.append("mil")
    elif thousands:
        parts.append(es_apocope(es_below_thousand(thousands)) + " mil")
    if units or not parts:
        parts.append(es_below_thousand(units))
    return " ".join(parts)


def es_integer(n):
    if n == 0:
        return "cero"
    trillions, rest = divmod(n, 10**12)   # billón = 10^12
    millions, units = divmod(rest, 10**6)  # up to 999 999 millones (mil millones = 10^9)
    words = []
    if trillions:
        words.append("un billón" if trillions == 1 else es_apocope(es_below_million(trillions)) + " billones")
    if millions:
        words.append("un millón" if millions == 1 else es_apocope(es_below_million(millions)) + " millones")
    if units:
        words.append(es_below_million(units))
    return " ".join(words)


def es_time(h, m):
    hw = "una" if h == 1 else ("veintiuna" if h == 21 else es_integer(h))
    if m == 0:
        return hw + " en punto"
    if m < 10:
        return hw + " cero " + ES_ONES[m]
    return hw + " " + es_integer(m)

# ---------------------------------------------------------------- languages

SPACES = (" ", NBSP, NNBSP)

LANGS = {
    "en": {"ones": EN_ONES, "integer": en_integer, "time": en_time, "decimal": ".", "groups": (",",),
           "point": "point", "seps": {",": "comma", ".": "dot", ":": "colon", "/": "slash"}, "h_times": False},
    "fr": {"ones": FR_ONES, "integer": fr_integer, "time": fr_time, "decimal": ",", "groups": SPACES,
           "point": "virgule", "seps": {",": "virgule", ".": "point", ":": "deux-points", "/": "barre oblique",
                                        " ": "espace", NBSP: "espace", NNBSP: "espace"}, "h_times": True},
    "es": {"ones": ES_ONES, "integer": es_integer, "time": es_time, "decimal": ".", "groups": (",",),
           "point": "punto", "seps": {",": "coma", ".": "punto", ":": "dos puntos", "/": "barra"}, "h_times": False},
    "es-ES": {"ones": ES_ONES, "integer": es_integer, "time": es_time, "decimal": ",", "groups": (".",) + SPACES,
              "point": "coma", "seps": {",": "coma", ".": "punto", ":": "dos puntos", "/": "barra",
                                        " ": "espacio", NBSP: "espacio", NNBSP: "espacio"}, "h_times": False},
}


def resolve_lang(tag):
    """Map a document language tag to one of LANGS. Unknown tags use English."""
    t = (tag or "en").strip().replace("_", "-").lower()
    if t.startswith("fr"):
        return "fr"
    if t == "es-es":
        return "es-ES"
    if t.startswith("es"):
        return "es"
    return "en"


def pattern_for(lang):
    """Digits joined by separators. A space joins groups only before exactly
    three digits (so '2 000' is one number but '2 1000' is two)."""
    cfg = LANGS[lang]
    seps = "[.,:/]"
    extra = ""
    if any(g in SPACES for g in cfg["groups"]):
        extra = f"|[{NBSP}{NNBSP}](?=[0-9])| (?=[0-9]{{3}}(?![0-9]))"
    general = rf"[0-9]+(?:(?:{seps}{extra})[0-9]+)*"
    if cfg["h_times"]:
        # 7h45, 9h: matched before the general form
        return re.compile(rf"[0-9]{{1,2}}h[0-9]{{2}}(?![0-9])|[0-9]{{1,2}}h(?![0-9A-Za-zÀ-ÿ])|{general}")
    return re.compile(general)


PATTERNS = {lang: pattern_for(lang) for lang in LANGS}

# ---------------------------------------------------------------- shared rules


def digits(s, lang):
    ones = LANGS[lang]["ones"]
    return " ".join(ones[int(c)] for c in s)


def integer(s, lang):
    """Words for a run of digits. Very long runs fall back to digit by digit."""
    if len(s) > 15:
        return digits(s, lang)
    return LANGS[lang]["integer"](int(s))


def group3(s, from_left=False):
    """Digits in groups of three: '250000' -> '250 000'.
    Quantities are grouped from the right, codes from the left ('00123' -> '001 23')."""
    if from_left:
        return " ".join(s[i:i + 3] for i in range(0, len(s), 3))
    head = len(s) % 3 or 3
    return " ".join([s[:head]] + [s[i:i + 3] for i in range(head, len(s), 3)])


def part(s, lang):
    """One digit run inside a longer number. A leading zero is read digit by
    digit so no digit is lost ('05' is 'zero five', not 'five')."""
    return digits(s, lang) if len(s) > 1 and s[0] == "0" else integer(s, lang)


def is_clock(h, m):
    return (len(h) == 1 or h[0] != "0") and int(h) <= 24 and len(m) == 2 and int(m) < 60


def read(text, lang="en"):
    """Return (kind, label, suggestion or None) for one matched number."""
    cfg = LANGS[lang]

    if cfg["h_times"] and "h" in text:
        h, _, m = text.partition("h")
        if not m:
            if len(h) == 1 or h[0] != "0":
                return "number", fr_hours(int(h)), None
            return "number", digits(h, lang) + " h", None
        if is_clock(h, m):
            return "number", cfg["time"](int(h), int(m)), None
        return "number", part(h, lang) + " h " + part(m, lang), None

    split = "([.,:/" + NBSP + NNBSP + " ])"
    parts = re.split(split, text)
    nums, seps = parts[0::2], parts[1::2]

    if not seps:
        if len(text) > 1 and text[0] == "0":
            return "code", digits(text, lang), group3(text, from_left=True) if len(text) >= 5 else None
        return "number", integer(text, lang), group3(text) if len(text) >= 5 else None

    # grouped thousands, optional decimal part: 1,000,000 / 1 000 000,5 / 1.000.000,5
    group_end = len(seps)
    if seps[-1] == cfg["decimal"] and len(seps) >= 2:
        group_end = len(seps) - 1
    group_seps = seps[:group_end]
    if (group_end > 0 and all(s in cfg["groups"] for s in group_seps) and len(set(group_seps)) == 1
            and 1 <= len(nums[0]) <= 3 and nums[0][0] != "0"
            and all(len(g) == 3 for g in nums[1:group_end + 1])):
        label = integer("".join(nums[:group_end + 1]), lang)
        if group_end < len(seps):
            label += " " + cfg["point"] + " " + digits(nums[-1], lang)
        return "number", label, None

    # one decimal mark: 3.14 or 3,14
    if seps == [cfg["decimal"]]:
        return "number", part(nums[0], lang) + " " + cfg["point"] + " " + digits(nums[1], lang), None

    # clock time with a colon: 7:45, 9:00, 7:05
    if seps == [":"] and is_clock(nums[0], nums[1]):
        return "number", cfg["time"](int(nums[0]), int(nums[1])), None

    # anything else: read each part and name each separator
    words = [part(nums[0], lang)]
    for sep, num in zip(seps, nums[1:]):
        words += [cfg["seps"][sep], part(num, lang)]
    return "number", " ".join(words), None


def annotate(text, unit_id="unit", lang="en"):
    lang = resolve_lang(lang)
    items = []
    for m in PATTERNS[lang].finditer(text):
        kind, label, suggestion = read(m.group(0), lang)
        item = {"start": m.start(), "end": m.end(), "kind": kind, "text": m.group(0), "label": label}
        if suggestion:
            item["suggestion"] = suggestion
        items.append(item)
    return {"schema": "rh-annotation/1", "tool": dict(TOOL), "lang": lang,
            "unit": {"id": unit_id, "length": len(text)}, "items": items}


if __name__ == "__main__":
    import json
    import sys
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    print(json.dumps(annotate(sys.stdin.read(), lang=lang), ensure_ascii=False, indent=2))
