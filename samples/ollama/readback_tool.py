#!/usr/bin/env python3
"""Give a local Ollama model the number-readback tool.

The model gets a question and a text. It can call number_readback to get
exact read-backs, then answers using them. The tool does the number work.

A model can still add its own wording around the numbers. So after the
model's answer, the script prints the tool's own read-backs. Check numbers
against those lines, not against the model's sentences.

  python3 samples/ollama/readback_tool.py
  OLLAMA_MODEL=qwen3.5:4b python3 samples/ollama/readback_tool.py "Read back the code in: Door code 0451."

Settings (environment): OLLAMA_HOST (default http://127.0.0.1:11434),
OLLAMA_MODEL (default gemma4:e4b). Standard library only.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "leaves" / "number-readback" / "py"))
import number_readback  # noqa: E402

HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not HOST.startswith("http"):
    HOST = "http://" + HOST
MODEL = os.environ.get("OLLAMA_MODEL", "gemma4:e4b")

TOOLS = [{
    "type": "function",
    "function": {
        "name": "number_readback",
        "description": "Read back every number in a text: each number in words, "
                       "and long numbers also in groups of three digits. Use it for any question about numbers in a text.",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "The text that contains the numbers."},
                "lang": {"type": "string", "enum": ["en", "fr", "es", "es-ES"],
                         "description": "Language of the text: en, fr, es (Panama style) or es-ES. Default en."},
            },
            "required": ["text"],
        },
    },
}]


def number_readback_tool(text, lang="en"):
    items = number_readback.annotate(text, "unit", lang or "en")["items"]
    return [{k: it[k] for k in ("text", "label", "suggestion") if k in it} for it in items]


def chat(messages):
    body = json.dumps({"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False,
                       "options": {"temperature": 0, "num_ctx": 8192}}).encode()
    req = urllib.request.Request(f"{HOST}/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["message"]


def main():
    question = sys.argv[1] if len(sys.argv) > 1 else (
        "Read back every number in this text so I can check it: "
        "Door code 0451. About 250000 people came at 7:45 on 12/11/2026.")
    messages = [
        {"role": "system", "content": "You help people check numbers. Always use the number_readback tool "
                                      "and repeat its read-backs exactly. Do not work numbers out yourself."},
        {"role": "user", "content": question},
    ]
    called = False
    exact = []
    for _ in range(4):
        msg = chat(messages)
        messages.append(msg)
        calls = msg.get("tool_calls") or []
        if not calls:
            print(msg.get("content", "").strip())
            break
        for call in calls:
            fn = call["function"]
            args = fn.get("arguments") or {}
            if isinstance(args, str):
                args = json.loads(args)
            result = number_readback_tool(args.get("text", ""), args.get("lang", "en")) if fn["name"] == "number_readback" else {"error": "unknown tool"}
            called = True
            if isinstance(result, list):
                exact.extend(result)
            print(f"[tool] number_readback found {len(result)} numbers", file=sys.stderr)
            messages.append({"role": "tool", "tool_name": fn["name"], "content": json.dumps(result)})
    if not called:
        print("[note] the model answered without calling the tool", file=sys.stderr)
        sys.exit(3)
    print("\nExact read-backs from the tool:")
    for it in exact:
        line = f"  {it['text']}  ->  {it['label']}"
        if it.get("suggestion"):
            line += f"   (in groups: {it['suggestion']})"
        print(line)


if __name__ == "__main__":
    main()
