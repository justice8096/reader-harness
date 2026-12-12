#!/usr/bin/env python3
"""Build samples that must carry a copy of a tool's code.

n8n Code nodes cannot import local files, so the n8n sample workflow holds
the JavaScript port inline. This script writes that copy. Run it after
changing leaves/number-readback/js/number-readback.mjs.

  python3 tools/build-samples.py          write the samples
  python3 tools/build-samples.py --check  fail if a sample is out of date
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "leaves" / "number-readback" / "js" / "number-readback.mjs"
N8N = ROOT / "samples" / "n8n" / "number-readback.workflow.json"


def code_node_js():
    src = JS.read_text(encoding="utf-8")
    src = re.sub(r"^export ", "", src, flags=re.M)
    return (
        "// number-readback, copied from leaves/number-readback/js/number-readback.mjs\n"
        "// by tools/build-samples.py. Edit the original, then rebuild.\n"
        + src
        + "\n// n8n: read the 'text' field (and optional 'lang': en, fr, es, es-ES)\n"
        "// of each item, return its read-backs\n"
        "return $input.all().map(item => {\n"
        "  const text = String(item.json.text ?? '')\n"
        "  const lang = String(item.json.lang ?? 'en')\n"
        "  const readback = annotate(text, 'unit', lang).items.map(({ _u16, ...rest }) => rest)\n"
        "  return { json: { text, lang, readback } }\n"
        "})\n"
    )


def workflow():
    return {
        "id": "rhNumReadback001",
        "name": "Number read-back (reader-harness sample)",
        "nodes": [
            {"parameters": {}, "id": "6f1e2a10-0000-4000-8000-000000000001", "name": "Start",
             "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [0, 0]},
            {"parameters": {"assignments": {"assignments": [
                {"id": "6f1e2a10-0000-4000-8000-0000000000a1", "name": "text", "type": "string",
                 "value": "Door code 0451. About 250000 people came at 7:45 on 12/11/2026."}]}, "options": {}},
             "id": "6f1e2a10-0000-4000-8000-000000000002", "name": "Sample text",
             "type": "n8n-nodes-base.set", "typeVersion": 3.4, "position": [220, 0]},
            {"parameters": {"jsCode": code_node_js()},
             "id": "6f1e2a10-0000-4000-8000-000000000003", "name": "Number read-back",
             "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [440, 0]},
        ],
        "connections": {
            "Start": {"main": [[{"node": "Sample text", "type": "main", "index": 0}]]},
            "Sample text": {"main": [[{"node": "Number read-back", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
        "active": False,
    }


def main():
    text = json.dumps(workflow(), indent=2, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        ok = N8N.exists() and N8N.read_text(encoding="utf-8") == text
        print("PASS samples are current" if ok else "FAIL samples/n8n is out of date; run python3 tools/build-samples.py")
        sys.exit(0 if ok else 1)
    N8N.parent.mkdir(parents=True, exist_ok=True)
    N8N.write_text(text, encoding="utf-8")
    print(f"wrote {N8N.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
