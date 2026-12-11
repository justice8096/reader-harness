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

A tool reads the text of one chapter or page. It returns a list of marks: where each mark starts, where it ends, and what kind it is. The format is in `contract/annotation.schema.json`. Positions count Unicode characters, so accented letters and other non-English text land in the right place.

A tool never edits the book. Each reader has a small adapter that draws the marks in that reader's own way:

| Reader | Adapter | How marks are shown |
|---|---|---|
| foliate-js | `web/adapter/dom-adapter.mjs` | Browser highlight API; the page itself is not changed |
| Thorium Web | the same adapter, attached to each page frame | Same as foliate-js |
| KOReader | `harness/koreader/rhprobe.koplugin` | Real KOReader highlights |
| calibre | `harness/calibre/plugin` | An annotated copy of the book, opened in the E-book viewer |

calibre's viewer has no plugin hook for drawing on pages. That is why its adapter writes a marked-up copy of the book.

## The probe tool

`probe/` holds the reference tool, **probe-numbers**. It marks every number. It exists to prove each harness works, and it is written three times:

- JavaScript, for the web readers
- Lua, for KOReader
- Python, for calibre

`probe/cases.json` holds the test cases that all three must agree on.

## Sample book

`fixtures/build.py` builds a two-chapter EPUB. The text is chosen so the right answer is known. `fixtures/expected.json` lists the numbers each chapter should show. If you change the text, change both files.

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

   Or one reader at a time: `./rh test koreader`

3. Watch a reader in dev mode:

   ```
   ./rh dev koreader
   ```

   Then open the address it prints. Each reader has its own port:

   - foliate-js: port 8701
   - Thorium Web: port 8702
   - KOReader: port 8703, open `/vnc.html`
   - calibre: port 8704, open `/vnc.html`

   The web readers reload by themselves when you save a file. For KOReader and calibre, close the reader window. It restarts with your changes.

Results go to `out/<reader>/`: `result.json`, `page.png` and a log file.

## Screenshots

The first run saves each screenshot under `baselines/<reader>/`. Later runs compare against it. A run fails when more than half of one percent of the pixels change.

After an intended visual change, save new pictures:

```
./rh test koreader --update-baselines
```

Then look at the new pictures before you commit them.

## Checking the probe ports

```
./rh conformance
```

This runs `probe/cases.json` through the Python, JavaScript and Lua ports.

## Adding a new tool

1. Write the tool so it takes text and returns the format in `contract/annotation.schema.json`.
2. Add test cases next to it, in the same shape as `probe/cases.json`.
3. Point each adapter at the new tool in place of probe-numbers.

Tools that need a language model should call a local server, such as Ollama. They should switch themselves off when no server answers, so the tools that need no model keep working.

## Known limits in this version

- KOReader: EPUB and other reflowable books only. PDF (page-image mode) is not handled yet.
- foliate-js: PDF needs PDF.js, which the npm package does not bundle. It is not wired in yet.
- calibre: EPUB only. A mark that crosses an element boundary (for example a number split by bold text) is reported, not drawn.
- Thorium Web: the adapter finds pages by watching for page frames. That relies on Thorium's current page layout, not on a published plugin API.

## License

MIT. See `LICENSE`.
