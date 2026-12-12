#!/usr/bin/env python3
"""Print a read-back for every number in a text.

  python3 samples/python/readback.py notes.txt
  python3 samples/python/readback.py --lang fr chapitre.txt
  python3 samples/python/readback.py fixtures/dist/sample-es/OEBPS/ch1.xhtml
  echo "Code 0451, call at 7:45" | python3 samples/python/readback.py

For an .html or .xhtml file only the visible text is read, and the
language comes from the file's lang attribute unless --lang is given.
Languages: en (default), fr, es (Panama style), es-ES.
Standard library only.
"""
import argparse
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "leaves" / "number-readback" / "py"))
import number_readback  # noqa: E402


class _Text(HTMLParser):
    """Collects the body text of an HTML page and its lang attribute."""

    SKIP = {"head", "script", "style", "title"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.lang, self._skip = [], None, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang") or a.get("xml:lang")
        if tag in self.SKIP:
            self._skip += 1
        elif tag in ("p", "div", "h1", "h2", "h3", "li", "br", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def load(path):
    raw = Path(path).read_text(encoding="utf-8") if path else sys.stdin.read()
    if path and Path(path).suffix.lower() in (".html", ".htm", ".xhtml"):
        p = _Text()
        p.feed(raw)
        return "".join(p.parts), p.lang
    return raw, None


def main():
    ap = argparse.ArgumentParser(description="Read back every number in a text.")
    ap.add_argument("path", nargs="?", help="text or HTML file (default: standard input)")
    ap.add_argument("--lang", help="en, fr, es or es-ES (default: the file's own, else en)")
    args = ap.parse_args()
    text, file_lang = load(args.path)
    lang = args.lang or file_lang or "en"
    items = number_readback.annotate(text, "unit", lang)["items"]
    if not items:
        print("No numbers found.")
    for it in items:
        line = f"{it['text']}  ->  {it['label']}"
        if it.get("suggestion"):
            line += f"   (in groups: {it['suggestion']})"
        print(line)


if __name__ == "__main__":
    main()
