#!/usr/bin/env python3
"""Write the answer key for every tool and sample book.

  python3 tools/make-expected.py          write fixtures/expected/<tool>/<book>.json
  python3 tools/make-expected.py --check  fail if a key is out of date

Keys come from each tool's Python reference, which is itself checked by
its case file and tests. Review a changed key before committing it: the
key is what every reader must show.
EPUB books have one unit per chapter (ch1, ch2...). The PDF book has one
unit per page (p1, p2...), each with the text of the matching chapter.
"""
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fixtures"))
import build  # noqa: E402

REGISTRY = json.loads((ROOT / "tools" / "tools.json").read_text(encoding="utf-8"))
FIELDS = ["text", "kind", "label", "suggestion"]


def key_for(tool_id, spec, book_id):
    book = REGISTRY["books"][book_id]
    source = build.BOOKS[book.get("source", book_id)]
    sys.path.insert(0, str(ROOT / spec["py"][0]))
    mod = importlib.import_module(spec["py"][1])
    units = {}
    for i, (href, title, paras) in enumerate(source["chapters"], 1):
        unit = f"p{i}" if book.get("units") == "pages" else href.split(".")[0]
        items = []
        for t in [title] + paras:
            res = mod.annotate(t, "unit", book["lang"]) if tool_id != "probe-numbers" else mod.annotate(t)
            items += [{f: it[f] for f in FIELDS if f in it} for it in res["items"]]
        units[unit] = {"title": title, "items": items}
    return {"tool": tool_id, "book": book_id, "lang": book["lang"],
            "note": "What each reader must show, in order. Written by tools/make-expected.py.", "units": units}


def main():
    check = "--check" in sys.argv
    stale = []
    for tool_id, spec in REGISTRY["tools"].items():
        for book_id in spec["books"]:
            path = ROOT / spec["expected"] / f"{book_id}.json"
            text = json.dumps(key_for(tool_id, spec, book_id), ensure_ascii=False, indent=1) + "\n"
            if check:
                if not path.exists() or path.read_text(encoding="utf-8") != text:
                    stale.append(str(path.relative_to(ROOT)))
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
                print("wrote", path.relative_to(ROOT))
    if check:
        for s in stale:
            print("FAIL out of date:", s)
        print("PASS answer keys are current" if not stale else "Run python3 tools/make-expected.py, review, commit")
        sys.exit(1 if stale else 0)


if __name__ == "__main__":
    main()
