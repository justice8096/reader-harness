#!/usr/bin/env python3
"""Prove the checker catches wrong results.

Feeds every reader's latest out/<reader>/result.json to check.py with a
deliberately wrong answer key (one number changed, one removed). Each
reader must FAIL. Run after ./rh test, so the result files exist.
Exit code 1 if any reader wrongly passes.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("RH_OUT_ROOT", ROOT / "out"))
READERS = ["foliate", "thorium", "koreader", "calibre"]


def wrong_keys():
    good = json.loads((ROOT / "fixtures" / "expected.json").read_text(encoding="utf-8"))
    changed = json.loads(json.dumps(good))
    changed["units"]["ch1"]["numbers"][1] = "13"
    dropped = json.loads(json.dumps(good))
    dropped["units"]["ch2"]["numbers"].pop()
    return {"one number changed": changed, "one number missing": dropped}


def main():
    bad = 0
    for label, key in wrong_keys().items():
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(key, f)
        for reader in READERS:
            if not (OUT / reader / "result.json").exists():
                print(f"SKIP {reader}: no result.json (run ./rh test first)")
                continue
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "check.py"), "--reader", reader,
                                "--out", str(OUT / reader), "--no-shots"],
                               env={**os.environ, "RH_EXPECTED": f.name}, capture_output=True, text=True)
            caught = r.returncode != 0
            print(f"{'OK  ' if caught else 'MISS'} {reader}: {label} -> {'FAIL as it should' if caught else 'wrongly PASSED'}")
            bad += 0 if caught else 1
        os.unlink(f.name)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
