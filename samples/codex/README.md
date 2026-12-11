# Codex sample

`number-readback/SKILL.md` is a Codex skill that runs the Python read-back script.

To try it, copy the folder into your Codex skills folder and start Codex in the reader-harness repo folder:

```
cp -r samples/codex/number-readback ~/.codex/skills/
codex exec "Read back the numbers in fixtures/dist/sample/OEBPS/ch3.xhtml"
```

On Windows the skills folder is `%USERPROFILE%\.codex\skills`.

Codex then runs `samples/python/readback.py` and shows its output.
