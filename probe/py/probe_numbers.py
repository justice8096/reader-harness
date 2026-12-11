"""probe-numbers: mark every number in a text unit.

The reference Kind 1 tool used to prove each reader harness. It has no
model and no network access. Offsets are Unicode code points, which is
what Python str indexing already gives.
"""
import re

TOOL = {"id": "probe-numbers", "version": "0.1.0"}
PATTERN = re.compile(r"[0-9]+(?:[.,:][0-9]+)*")


def annotate(text, unit_id="unit", lang="en"):  # lang: accepted, the probe is language-blind
    items = [
        {"start": m.start(), "end": m.end(), "kind": "number", "text": m.group(0)}
        for m in PATTERN.finditer(text)
    ]
    return {"schema": "rh-annotation/1", "tool": dict(TOOL),
            "unit": {"id": unit_id, "length": len(text)}, "items": items}


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(annotate(sys.stdin.read()), ensure_ascii=False))
