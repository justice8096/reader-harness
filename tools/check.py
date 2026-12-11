#!/usr/bin/env python3
"""Check one reader's result.json against fixtures/expected.json, then
compare its screenshots with the saved baselines.

Usage:
  check.py --reader foliate --out out/foliate [--update-baselines] [--no-shots]

Every reader writes the same result.json shape:
  { "reader": ..., "units": { "<unit>": { "applied": [{"kind","text"}], "errors": [...] } },
    "errors": [...] }
Exit code 0 only when every expected unit is present, the drawn texts
match the expected list in order, and no errors were recorded.
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import imgdiff  # noqa: E402


def check_result(reader, out):
    exp_path = Path(os.environ.get("RH_EXPECTED", ROOT / "fixtures" / "expected.json"))
    expected = json.loads(exp_path.read_text(encoding="utf-8"))
    path = Path(out) / "result.json"
    if not path.exists():
        return [f"{reader}: no result.json in {out}"]
    result = json.loads(path.read_text(encoding="utf-8"))
    problems = [f"{reader}: {e}" for e in result.get("errors", [])]
    units = dict(result.get("units", {}))
    # readers that only know chapter titles (KOReader, Calibre TOC) key units by title
    for unit_id, spec in expected["units"].items():
        if unit_id not in units and spec["title"] in units:
            units[unit_id] = units.pop(spec["title"])
    only = result.get("units_checked")  # a reader may declare a subset (for example one page)
    for unit, spec in expected["units"].items():
        want = spec["numbers"]
        if only is not None and unit not in only:
            continue
        rec = units.get(unit)
        if rec is None:
            problems.append(f"{reader}: unit {unit} missing (have {sorted(units)})")
            continue
        problems += [f"{reader}/{unit}: {e}" for e in rec.get("errors", [])]
        got = [a["text"] for a in rec.get("applied", [])]
        if got != want:
            problems.append(f"{reader}/{unit}: drawn {got}, expected {want}")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reader", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--update-baselines", action="store_true")
    ap.add_argument("--no-shots", action="store_true")
    ap.add_argument("--tolerance", type=float, default=0.005,
                    help="largest fraction of pixels allowed to differ (default 0.005, which is 5 in 1,000)")
    a = ap.parse_args()

    problems = check_result(a.reader, a.out)
    if not a.no_shots:
        for shot in sorted(Path(a.out).glob("*.png")):
            if shot.name.endswith(".diff.png"):
                continue
            base = ROOT / "baselines" / a.reader / shot.name
            msg = imgdiff.compare(shot, base, a.tolerance, update=a.update_baselines)
            print(f"{a.reader}: screenshot {shot.name}: {msg['status']} {msg.get('detail', '')}".rstrip())
            if msg["status"] == "FAIL":
                problems.append(f"{a.reader}: screenshot {shot.name} {msg['detail']}")

    for p in problems:
        print("FAIL", p)
    print(f"{'PASS' if not problems else 'FAIL'} {a.reader}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
