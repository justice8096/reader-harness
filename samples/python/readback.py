#!/usr/bin/env python3
"""Print a read-back for every number in a text.

  python3 samples/python/readback.py notes.txt
  echo "Code 0451, call at 7:45" | python3 samples/python/readback.py

Standard library only.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "leaves" / "number-readback" / "py"))
import number_readback  # noqa: E402


def main():
    text = Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv) > 1 else sys.stdin.read()
    items = number_readback.annotate(text)["items"]
    if not items:
        print("No numbers found.")
    for it in items:
        line = f"{it['text']}  ->  {it['label']}"
        if it.get("suggestion"):
            line += f"   (in groups: {it['suggestion']})"
        print(line)


if __name__ == "__main__":
    main()
