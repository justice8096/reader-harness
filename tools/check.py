#!/usr/bin/env python3
"""Check one reader's result.json against fixtures/expected.json, then
compare its screenshots with the saved baselines.

Usage:
  check.py --reader foliate --tool number-readback --book sample-fr
           --out out/foliate/number-readback/sample-fr [--update-baselines] [--no-shots]

Every reader writes the same result.json shape:
  { "reader": ..., "tool": ..., "units": { "<unit>": { "applied": [{"kind","text","label","suggestion"}],
    "errors": [...] } }, "errors": [...] }
"applied" is what the reader actually shows, read back from the reader where
possible. Exit code 0 only when every expected unit is present, the drawn
texts match in order, every label and suggestion the answer key gives is
shown, and no errors were recorded.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import imgdiff  # noqa: E402


WEB_READERS = {"foliate", "thorium"}  # these must prove the tap-to-read-back card works


def expected_for(tool, book):
    if os.environ.get("RH_EXPECTED"):
        path = Path(os.environ["RH_EXPECTED"])
    else:
        registry = json.loads((ROOT / "tools" / "tools.json").read_text(encoding="utf-8"))["tools"]
        path = ROOT / registry[tool]["expected"] / f"{book}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def check_result(reader, tool, out, book="sample"):
    expected = expected_for(tool, book)
    path = Path(out) / "result.json"
    if not path.exists():
        return [f"{reader}: no result.json in {out}"]
    result = json.loads(path.read_text(encoding="utf-8"))
    problems = [f"{reader}: {e}" for e in result.get("errors", [])]
    if result.get("tool") and result["tool"] != tool:
        problems.append(f"{reader}: ran tool {result['tool']}, expected {tool}")
    units = dict(result.get("units", {}))
    # readers that only know chapter titles (KOReader) key units by title
    for unit_id, spec in expected["units"].items():
        if unit_id not in units and spec["title"] in units:
            units[unit_id] = units.pop(spec["title"])
    only = result.get("units_checked")  # a reader may declare a subset
    for unit, spec in expected["units"].items():
        if only is not None and unit not in only:
            continue
        rec = units.get(unit)
        if rec is None:
            problems.append(f"{reader}/{unit}: unit missing (have {sorted(units)})")
            continue
        problems += [f"{reader}/{unit}: {e}" for e in rec.get("errors", [])]
        got = rec.get("applied", [])
        want = spec["items"]
        if [g.get("text") for g in got] != [w["text"] for w in want]:
            problems.append(f"{reader}/{unit}: drawn {[g.get('text') for g in got]}, expected {[w['text'] for w in want]}")
            continue
        for g, w in zip(got, want):
            for field in ("kind", "label", "suggestion"):
                if field in w and g.get(field) != w[field]:
                    problems.append(f'{reader}/{unit}: {w["text"]} shows {field} {g.get(field)!r}, expected {w[field]!r}')
                if field == "suggestion" and field not in w and g.get(field):
                    problems.append(f'{reader}/{unit}: {w["text"]} shows a suggestion it should not have: {g[field]!r}')
    card = result.get("card")
    if card is not None:
        want = card["expected"]["label"]
        if card.get("shown") is None:
            problems.append(f"{reader}: clicking a number opened no read-back card")
        elif not card.get("visible") or card.get("background") in (None, "transparent", "rgba(0, 0, 0, 0)"):
            problems.append(f"{reader}: read-back card is not visible or has no background ({card.get('background')!r}); "
                            "the reader's stylesheet is probably overriding it")
        elif want not in card["shown"] or (card["expected"].get("suggestion") and card["expected"]["suggestion"] not in card["shown"]):
            problems.append(f"{reader}: read-back card shows {card['shown']!r}, expected it to contain {want!r}")
    elif reader in WEB_READERS and any(w.get("label") for spec in expected["units"].values() for w in spec["items"]):
        problems.append(f"{reader}: no read-back card was checked")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reader", required=True)
    ap.add_argument("--tool", default=os.environ.get("RH_TOOL", "number-readback"))
    ap.add_argument("--book", default=os.environ.get("RH_BOOK_ID", "sample"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--update-baselines", action="store_true")
    ap.add_argument("--no-shots", action="store_true")
    ap.add_argument("--tolerance", type=float, default=0.005,
                    help="largest fraction of pixels allowed to differ (default 0.005, which is 5 in 1,000)")
    a = ap.parse_args()

    problems = check_result(a.reader, a.tool, a.out, a.book)
    if not a.no_shots:
        for shot in sorted(Path(a.out).glob("*.png")):
            if shot.name.endswith(".diff.png"):
                continue
            base = ROOT / "baselines" / a.reader / a.tool / a.book / shot.name
            msg = imgdiff.compare(shot, base, a.tolerance, update=a.update_baselines)
            print(f"{a.reader}: screenshot {shot.name}: {msg['status']} {msg.get('detail', '')}".rstrip())
            if msg["status"] == "FAIL":
                problems.append(f"{a.reader}: screenshot {shot.name} {msg['detail']}")

    for p in problems:
        print("FAIL", p)
    print(f"{'PASS' if not problems else 'FAIL'} {a.reader} {a.tool} {a.book}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
