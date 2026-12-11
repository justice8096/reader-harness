---
name: number-readback
description: Read back every number in a text, in words, so a person can check it. Use when someone asks to check, read back, verify or spell out numbers, codes, times or dates in a text or file.
---

# Number read-back

Use the script; do not convert numbers to words yourself. The script follows fixed rules and never drops a digit.

1. Put the text in a file, or use the file the person named.
2. Run, from the reader-harness repo folder:

   ```
   python3 samples/python/readback.py PATH_TO_FILE
   ```

   If the text is short, you can pipe it in:

   ```
   echo "TEXT" | python3 samples/python/readback.py
   ```

3. Show the output as it is. Each line is: the number as written, then its read-back, then the digits in groups of three for long numbers.

Do not round, reformat or explain the numbers unless the person asks.
