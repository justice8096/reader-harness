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

## The same tool in three languages

| Language | File | Used by |
|---|---|---|
| Python | `py/number_readback.py` | calibre, scripts, Ollama sample |
| JavaScript | `js/number-readback.mjs` | foliate-js, Thorium Web, n8n |
| Lua | `lua/number_readback.lua` | KOReader |

All three give the same result for every case in `cases.json`. They are checked three ways:

- `cases.json`: hand-checked examples, including every edge case found so far.
- `tests/roundtrip.py`: turns each read-back back into digits and checks nothing was lost, for 20,000 random numbers.
- `tests/differential.py`: runs 5,000 random numbers through all three languages and checks that they agree.

Run them from the repo folder:

```
python3 tools/conformance.py number-readback
python3 leaves/number-readback/tests/roundtrip.py
python3 leaves/number-readback/tests/differential.py
```

## How each reader shows it

- **foliate-js and Thorium Web**: numbers are highlighted. Tap or click one to see a card with the read-back.
- **KOReader**: numbers are highlighted. Tap one to see the read-back in a note.
- **calibre**: the read-back is shown in small text above each number.

## Using it outside a reader

See `samples/` in the repo folder for Python, n8n, Ollama and Codex.

## Limits

- English only for now. French needs its own rules, because numbers from 60 to 99 are said in an unusual way (soixante-dix, quatre-vingts). That makes a read-back even more useful there.
- Negative signs, currency symbols and percent signs are left out of the read-back. The number itself is still read.
- Numbers longer than 15 digits are read digit by digit.
