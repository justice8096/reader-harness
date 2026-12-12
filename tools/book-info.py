#!/usr/bin/env python3
"""Print one fact about a sample book, for the run scripts.

  book-info.py BOOK file|manifest|lang|readers|units|first-title
  book-info.py --matrix [TOOL]   lines of "tool book reader" to run

'units' and 'first-title' come from the book's answer key (any tool's).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = json.loads((ROOT / "tools" / "tools.json").read_text(encoding="utf-8"))


def key(book):
    for spec in REG["tools"].values():
        if book in spec["books"]:
            return json.loads((ROOT / spec["expected"] / f"{book}.json").read_text(encoding="utf-8"))
    raise SystemExit(f"no answer key for {book}")


def main():
    if sys.argv[1] == "--matrix":
        tools = sys.argv[2:] or list(REG["tools"])
        readers = None
        if len(tools) >= 2 and tools[-1].startswith("readers="):
            readers = tools.pop()[len("readers="):].split(",")
        for t in tools:
            for b in REG["tools"][t]["books"]:
                for r in REG["books"][b]["readers"]:
                    if readers is None or r in readers:
                        print(t, b, r)
        return
    book, field = sys.argv[1], sys.argv[2]
    info = REG["books"][book]
    if field in ("file", "manifest", "lang"):
        print(info.get(field, ""))
    elif field == "readers":
        print(" ".join(info["readers"]))
    elif field == "units":
        print(",".join(key(book)["units"]))
    elif field == "first-title":
        print(next(iter(key(book)["units"].values()))["title"])
    else:
        raise SystemExit(f"unknown field {field}")


if __name__ == "__main__":
    main()
