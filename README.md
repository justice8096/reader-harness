# reader-harness

A test bench for small reading-support tools. It runs the same tool inside four open-source readers and checks that each one shows the same result.

The readers:

- **foliate-js** (the engine behind Foliate and several other readers)
- **Thorium Web** (the Readium web reader)
- **KOReader** (e-ink readers and Android)
- **calibre** (desktop library and E-book viewer)

Each reader gets three things:

- an automated test that runs without a screen
- a screenshot check against a saved picture
- a dev mode you can watch and use in a browser

## How it fits together

A tool reads the text of one chapter or page. It returns a list of marks (the code calls them annotations). Each mark says where it starts, where it ends, and what kind it is.

The format is in `contract/annotation.schema.json`. Positions count Unicode characters, so accented letters and other non-English text land in the right place.

A tool never edits the book. Each reader has a small adapter that draws the marks in that reader's own way:

| Reader | Adapter | How marks are shown |
|---|---|---|
| foliate-js | `web/adapter/dom-adapter.mjs` | Browser highlight API; the page itself is not changed |
| Thorium Web | the same adapter, attached to each page frame | Same as foliate-js |
| KOReader | `harness/koreader/rhprobe.koplugin` | Real KOReader highlights |
| calibre | `harness/calibre/plugin` | An annotated copy of the book, opened in the E-book viewer |

calibre's viewer has no plugin hook for drawing on pages. That is why its adapter writes a marked-up copy of the book.

This is number-readback in KOReader. Each number is highlighted. Tapping 7:45 opened a note that says "seven forty-five":

![KOReader showing the sample chapter with each number highlighted in yellow, and a note window reading seven forty-five](docs/koreader-readback.png)

## Tools

Tools are listed in `tools/tools.json`. Each one is written three times, so every reader can run it without a server:

- JavaScript, for the web readers and n8n
- Lua, for KOReader
- Python, for calibre, scripts and Ollama

| Tool | Folder | What it does |
|---|---|---|
| number-readback | `leaves/number-readback/` | Shows every number in words, so you can check it. Long numbers also get their digits in groups of three. See its README. |
| probe-numbers | `probe/` | Marks every number and nothing else. It is the simplest possible tool, kept to test the harness itself. |

Each tool has a case file that all three versions must agree on.

## Sample books

`fixtures/build.py` builds four sample books. Their text is chosen so the right answers are known.

| Book id | File | Language | Opened in |
|---|---|---|---|
| `sample` | `sample.epub`, 3 chapters | English | all four readers |
| `sample-fr` | `sample-fr.epub`, 2 chapters | French | all four readers |
| `sample-es` | `sample-es.epub`, 2 chapters | Spanish | all four readers |
| `sample-pdf` | `sample.pdf`, 3 pages, the English text | English | foliate-js and KOReader |

Each book declares its language, and every reader passes that language to the tool.

`fixtures/expected/<tool>/<book>.json` lists what each chapter or page should show. If you change the text, run `python3 fixtures/build.py`, then `python3 tools/make-expected.py`, and read the new answer keys before you commit them. CI checks that the keys match the tool.

## Running it

You need Docker with the compose plugin, on Linux. All commands run from the repo folder.

1. Build the images once:

   ```
   ./rh build
   ```

2. Run every test:

   ```
   ./rh test
   ```

   This runs every tool on each of its books in every reader that can open the book. To narrow it down:

   ```
   ./rh test koreader --tool number-readback --book sample-fr
   ```

3. Watch a reader in dev mode:

   ```
   ./rh dev koreader
   ```

   It prints the full address to open, so there is nothing to type. You can click it or copy it.

   Dev mode listens only on this machine. To watch from another computer on your Tailscale network, start it like this:

   ```
   RH_BIND=tailscale ./rh dev koreader
   ```

   The printed address then uses this machine's Tailscale address. The dev views have no password, so only do this on a trusted network.

   The web readers reload by themselves when you save a file. For KOReader and calibre, close the reader window. It restarts with your changes.

Results go to `out/<reader>/<tool>/<book>/`: `result.json`, `page.png`, a log file, and for read-back tools `card.png`.

For tools that give a read-back, each test also checks that you can see it. In the web readers and KOReader, the test taps the first number like a person would. Then it checks the card or note that opens.

## Screenshots

The first run saves each screenshot under `baselines/<reader>/<tool>/<book>/`. Later runs compare against it. A run fails when more than 5 in every 1,000 pixels change. On the sample page that is roughly a few words changing color.

When a screenshot fails, the changed pixels are shown in pink in `out/<reader>/<tool>/<book>/page.diff.png`.

After an intended visual change, save new pictures:

```
./rh test koreader --update-baselines
```

Then look at the new pictures before you commit them.

## Moving to a new KOReader or calibre release

Each download is checked against a pinned SHA-256 hash. You never copy a hash by hand. Run:

```
./rh pin koreader v2026.08.0
```

It downloads the release, works out the hash, and writes both into the Dockerfile. Then rebuild and refresh the screenshots, as the command tells you.

## Checking that the three versions of each tool agree

```
./rh conformance
```

This runs each tool's case file through its Python, JavaScript and Lua versions.

## Checking the checker

```
./rh selftest
```

Run this after `./rh test`. It gives the checker wrong answer keys on purpose. Each key has one mistake: a wrong number, a missing number, a wrong read-back, or a missing grouped form. Every reader must fail every one. This proves a pass means something.

## Samples outside a reader

`samples/` shows number-readback running from other places:

| Folder | Runs it from | Tested how |
|---|---|---|
| `samples/python` | the command line | run directly |
| `samples/n8n` | an n8n workflow (Code node) | imported and run with the n8n command line |
| `samples/ollama` | a local model that calls it as a tool | run against Ollama with gemma4:e4b and lfm3 |
| `samples/codex` | a Codex skill | run with Codex CLI 0.177.1 on Windows on 11 December 2026: it found the skill, ran the script on the French sample chapter and passed all 6 read-backs through unchanged |

All four take a language: `--lang` for the Python script and the Codex skill, a `lang` field in each n8n item, and a `lang` tool argument for Ollama. The default is English.

The n8n workflow carries its own copy of the JavaScript code. After changing the tool, run `python3 tools/build-samples.py`. CI fails if you forget.

## Adding a new tool

1. Make a folder under `leaves/` with the Python, JavaScript and Lua versions. Each takes text and returns the format in `contract/annotation.schema.json`.
2. Add a case file in the same shape as `leaves/number-readback/cases.json`.
3. Add the tool to `tools/tools.json` and `web/tools.mjs`.
4. Add the tool's books in `tools/tools.json`, then run `python3 tools/make-expected.py` and read each answer key it writes in `fixtures/expected/<tool>/`.
5. Run `./rh test --tool <name> --update-baselines`, look at every new picture, then commit.

Tools that need a language model should call a local server, such as Ollama. They should switch themselves off when no server answers, so the tools that need no model keep working.

## Reference: dev ports

You do not need these, because `./rh dev` prints the address. They are here for firewall rules.

- foliate-js: 8701
- Thorium Web: 8702
- KOReader: 8703
- calibre: 8704

## Using the KOReader plugin on a real e-reader

Copy `harness/koreader/rhprobe.koplugin` to the KOReader `plugins` folder on the device. Copy `leaves/number-readback/lua/number_readback.lua` into that same plugin folder. The menu item is under Tools: "Read back numbers". Tap a highlighted number to see its read-back.

## Known limits in this version

- KOReader PDF: KOReader highlights whole words on a PDF page, so "12." is shaded with its full stop. The read-back itself is only the number.
- foliate-js PDF: foliate-js comes from a pinned git commit, because the npm release does not include PDF.js. The PDF has a text layer; scanned PDFs need OCR first.
- calibre and Thorium Web: EPUB only. A mark that crosses an element boundary (for example a number split by bold text) is reported, not drawn. Long read-backs above a short number spread that line out.
- Thorium Web: the adapter finds pages by watching for page frames. That relies on Thorium's current page layout, not on a published plugin API.

## How this was built

Justice E. Chase directed the design. The code, tests and audit reports were written with Claude (Anthropic). Each commit names its co-author. Audit reports are in `audits/`.

## License

MIT. See `LICENSE`.
