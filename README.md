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

A tool reads the text of one chapter or page. It returns a list of marks (the code calls them annotations). Each mark says where it starts, where it ends, and what kind it is. The format is in `contract/annotation.schema.json`. Positions count Unicode characters, so accented letters and other non-English text land in the right place.

A tool never edits the book. Each reader has a small adapter that draws the marks in that reader's own way:

| Reader | Adapter | How marks are shown |
|---|---|---|
| foliate-js | `web/adapter/dom-adapter.mjs` | Browser highlight API; the page itself is not changed |
| Thorium Web | the same adapter, attached to each page frame | Same as foliate-js |
| KOReader | `harness/koreader/rhprobe.koplugin` | Real KOReader highlights |
| calibre | `harness/calibre/plugin` | An annotated copy of the book, opened in the E-book viewer |

calibre's viewer has no plugin hook for drawing on pages. That is why its adapter writes a marked-up copy of the book.

This is what a passing KOReader run looks like. Every number on the page has a yellow highlight:

![KOReader showing the sample chapter with each number highlighted in yellow](baselines/koreader/page.png)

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

   It prints the full address to open, so there is nothing to type. You can click it or copy it.

   Dev mode listens only on this machine. To watch from another computer on your Tailscale network, start it like this:

   ```
   RH_BIND=tailscale ./rh dev koreader
   ```

   The printed address then uses this machine's Tailscale address. The dev views have no password, so only do this on a trusted network.

   The web readers reload by themselves when you save a file. For KOReader and calibre, close the reader window. It restarts with your changes.

Results go to `out/<reader>/`: `result.json`, `page.png` and a log file.

## Screenshots

The first run saves each screenshot under `baselines/<reader>/`. Later runs compare against it. A run fails when more than 5 in every 1,000 pixels change. On the sample page that is roughly a few words changing color.

When a screenshot fails, the changed pixels are shown in pink in `out/<reader>/page.diff.png`.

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

## Checking the probe ports

```
./rh conformance
```

This runs `probe/cases.json` through the Python, JavaScript and Lua ports.

## Checking the checker

```
./rh selftest
```

Run this after `./rh test`. It gives the checker a wrong answer key on purpose, and every reader must fail. This proves a pass means something.

## Adding a new tool

1. Write the tool so it takes text and returns the format in `contract/annotation.schema.json`.
2. Add test cases next to it, in the same shape as `probe/cases.json`.
3. Point each adapter at the new tool in place of probe-numbers.

Tools that need a language model should call a local server, such as Ollama. They should switch themselves off when no server answers, so the tools that need no model keep working.

## Reference: dev ports

You do not need these, because `./rh dev` prints the address. They are here for firewall rules.

- foliate-js: 8701
- Thorium Web: 8702
- KOReader: 8703
- calibre: 8704

## Using the KOReader plugin on a real e-reader

Copy `harness/koreader/rhprobe.koplugin` to the KOReader `plugins` folder on the device. Copy `probe/lua/probe_numbers.lua` into that same plugin folder. The menu item is under Tools.

## Known limits in this version

- KOReader: EPUB and other reflowable books only. PDF (page-image mode) is not handled yet.
- foliate-js: PDF needs PDF.js, which the npm package does not bundle. It is not wired in yet.
- calibre: EPUB only. A mark that crosses an element boundary (for example a number split by bold text) is reported, not drawn.
- Thorium Web: the adapter finds pages by watching for page frames. That relies on Thorium's current page layout, not on a published plugin API.

## How this was built

Justice E. Chase directed the design. The code, tests and audit reports were written with Claude (Anthropic). Each commit names its co-author. Audit reports are in `audits/`.

## License

MIT. See `LICENSE`.
