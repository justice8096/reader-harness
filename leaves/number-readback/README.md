# number-readback

A small reading-support tool. For every number on a page it gives a **read-back**. That is the number in words, so you can check it against what you see. Long numbers with no separators also get the same digits in groups of three.

| On the page | Read-back | In groups |
|---|---|---|
| 7:45 | seven forty-five | |
| 4,096 | four thousand ninety-six | |
| 3.14 | three point one four | |
| 250000 | two hundred fifty thousand | 250 000 |
| 0451 | zero four five one | |
| 12/11/2026 | twelve slash eleven slash two thousand twenty-six | |

It does not need a language model or a network connection. It runs inside the reader.

## The rules

The tool reads what is written. It does not guess what a number means.

1. A time like `7:45` reads as "seven forty-five". `9:00` reads as "nine o'clock". `7:05` reads as "seven oh five".
2. Commas that group thousands, like `4,096`, read as one number.
3. A single point, like `3.14`, reads as "three point one four". Digits after the point are read one at a time.
4. A number that starts with zero, like `0451`, is treated as a code and read digit by digit.
5. Anything else is read part by part, naming each mark: "slash", "dot", "colon", "comma". So a date stays a date and a version number stays a version number.
6. A part that starts with zero is read digit by digit, so a zero is never dropped. `01:10` reads as "zero one colon ten".
7. Five or more digits with no separators also get a grouped form, like `250 000`. Codes are grouped from the left, like `001 234 5`.

## French and Spanish

The tool reads English, French and Spanish. Each reader passes the book's own language. Outside a reader you pass it yourself.

Every row shows the same quantity, one thousand two hundred thirty-four and a half, written the way that language writes it.

| Language tag | Decimal mark | Thousands mark | Written | Read-back |
|---|---|---|---|---|
| `en` (default) | point | comma | 1,234.5 | one thousand two hundred thirty-four point five |
| `fr` | comma | space | 1 234,5 | mille-deux-cent-trente-quatre virgule cinq |
| `es`, `es-PA`, `es-MX`, `es-419` | point (Panama style) | comma | 1,234.5 | mil doscientos treinta y cuatro punto cinco |
| `es-ES` | comma | point or space | 1.234,5 | mil doscientos treinta y cuatro coma cinco |

French number words from 60 to 99 are built from other numbers (70 is "soixante-dix", sixty-ten). The read-back always keeps the digits on screen beside the words, so `4 096` stays visible next to "quatre-mille-quatre-vingt-seize".

French times are written `7h45` and read "sept heures quarante-cinq". French uses the 1990 spelling, with hyphens between every part: "vingt-et-un", "deux-mille-vingt-six".

Spanish shortens "uno" before "mil" and "millón": "veintiún mil", "un millón".

Any other language tag uses English.

## The same tool in three programming languages

| Language | File | Used by |
|---|---|---|
| Python | `py/number_readback.py` | calibre, scripts, Ollama sample |
| JavaScript | `js/number-readback.mjs` | foliate-js, Thorium Web, n8n |
| Lua | `lua/number_readback.lua` | KOReader |

All three give the same result for every case in `cases.json`. They are checked three ways:

- `cases.json`: hand-checked examples, including every edge case found so far.
- `tests/roundtrip.py`: turns each read-back back into digits and checks nothing was lost, for 20,000 random numbers.
- `tests/differential.py`: runs 3,000 random numbers per text language (English, French, Spanish, Spanish for Spain) through all three versions and checks that they agree.
- `tests/speed.py`: gives each version hard pages of about 40,000 characters, full of numbers and separators. It fails if any page takes over 1 second.
- `tests/oracle.py`: checks French and Spanish whole numbers against the num2words library, 46,402 numbers. It needs `pip install num2words`.

Run them from the repo folder:

```
python3 tools/conformance.py number-readback
python3 leaves/number-readback/tests/roundtrip.py
python3 leaves/number-readback/tests/differential.py
python3 leaves/number-readback/tests/oracle.py
python3 leaves/number-readback/tests/speed.py
```

## How each reader shows it

- **foliate-js and Thorium Web**: numbers are highlighted. Tap or click one to see a card with the read-back.
- **KOReader**: numbers are highlighted. Tap one to see the read-back in a note.
- **calibre**: the read-back is shown in small text above each number.

PDF files work in foliate-js and KOReader, when the PDF has a text layer.

## Using it outside a reader

See `samples/` in the repo folder for Python, n8n, Ollama and Codex.

## Limits

- English, French and Spanish only.
- Negative signs, currency symbols and percent signs are left out of the read-back. The number itself is still read.
- Numbers longer than 15 digits are read digit by digit.
