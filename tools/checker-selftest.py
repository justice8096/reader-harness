#!/usr/bin/env python3
"""Prove the checker catches wrong results.

Feeds every reader's latest out/<reader>/<tool>/result.json to check.py
with deliberately wrong answer keys: a number changed, a number missing,
and (for tools that give read-backs) a label changed and a grouped form
added. Every reader must FAIL every time. Run after ./rh test.
Exit code 1 if any wrong key is wrongly accepted.
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("RH_OUT_ROOT", ROOT / "out"))
READERS = ["foliate", "thorium", "koreader", "calibre"]
REGISTRY = json.loads((ROOT / "tools" / "tools.json").read_text(encoding="utf-8"))["tools"]


def wrong_keys(good):
    keys = {}
    k = copy.deepcopy(good)
    k["units"]["ch1"]["items"][1]["text"] = "13"
    keys["a number changed"] = k
    k = copy.deepcopy(good)
    k["units"]["ch2"]["items"].pop()
    keys["a number missing"] = k
    if any("label" in i for i in good["units"]["ch1"]["items"]):
        k = copy.deepcopy(good)
        k["units"]["ch1"]["items"][2]["label"] = "four thousand nine hundred six"
        keys["a read-back label changed"] = k
        k = copy.deepcopy(good)
        k["units"]["ch1"]["items"][0]["suggestion"] = "7 45"
        keys["a grouped form that should be there is missing"] = k
    return keys


def main():
    bad = checked = 0
    for tool, spec in REGISTRY.items():
        good = json.loads((ROOT / spec["expected"]).read_text(encoding="utf-8"))
        for label, key in wrong_keys(good).items():
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
                json.dump(key, f)
            for reader in READERS:
                out = OUT / reader / tool
                if not (out / "result.json").exists():
                    print(f"SKIP {reader}/{tool}: no result.json (run ./rh test first)")
                    continue
                r = subprocess.run([sys.executable, str(ROOT / "tools" / "check.py"), "--reader", reader,
                                    "--tool", tool, "--out", str(out), "--no-shots"],
                                   env={**os.environ, "RH_EXPECTED": f.name}, capture_output=True, text=True)
                checked += 1
                caught = r.returncode != 0
                print(f"{'OK  ' if caught else 'MISS'} {reader}/{tool}: {label} -> {'FAIL as it should' if caught else 'wrongly PASSED'}")
                bad += 0 if caught else 1
            os.unlink(f.name)
    print(f"{checked - bad} of {checked} wrong answer keys rejected")
    sys.exit(1 if bad or not checked else 0)


if __name__ == "__main__":
    main()
