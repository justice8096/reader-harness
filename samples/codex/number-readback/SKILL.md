---
name: number-readback
description: Read back every number in a text, in words, so a person can check it. Use when someone asks to check, read back, verify or spell out numbers, codes, times or dates in a text or file. Handles English, French and Spanish.
---

# Number read-back

Use the script; do not convert numbers to words yourself. The script follows fixed rules and never drops a digit.

1. Put the text in a file, or use the file the person named. HTML and XHTML files are fine: the script reads only the visible text.
2. Run, from the reader-harness repo folder:

   ```
   python3 samples/python/readback.py PATH_TO_FILE
   ```

   On Windows the command is `python` instead of `python3`.

   For French or Spanish text, add `--lang fr`, `--lang es` (Panama style: 3.14 and 1,000) or `--lang es-ES` (3,14 and 1.000). An HTML file's own language is used when `--lang` is not given.

   If the text is short, you can pipe it in:

   ```
   echo "TEXT" | python3 samples/python/readback.py
   ```

3. Show the output as it is. Each line is: the number as written, then its read-back, then the digits in groups of three for long numbers.

Do not round, reformat or explain the numbers unless the person asks.
