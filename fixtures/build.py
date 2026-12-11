#!/usr/bin/env python3
"""Build the sample books used by every reader harness.

Writes, under fixtures/dist/:
  sample.epub          EPUB 3, two chapters
  sample/              the same EPUB unzipped (for Thorium Web)
  sample/manifest.json Readium Web Publication Manifest for Thorium Web
  sample/positions.json Readium position list (the navigator needs one)

The chapter text is chosen so the probe tool (mark numbers) has a known
answer, listed in fixtures/expected/<tool>.json. Change them together.
Standard library only.
"""
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
EXPLODED = DIST / "sample"

TITLE = "Reader Harness Sample"
BOOK_ID = "urn:uuid:5b0c7f0e-3d1a-4e3c-9a55-2f6a3a1d0001"
MODIFIED = "2026-12-11T00:00:00Z"

CHAPTERS = [
    ("ch1.xhtml", "Numbers on the Page", [
        "The train leaves at 7:45 from platform 12.",
        "Your code is 4,096 and the café opens at 9.",
        "A naïve count gives 3.14, not 22/7.",
    ]),
    ("ch2.xhtml", "Second Chapter", [
        "Page 2 lists 1,000,000 items.",
        "Nothing else here.",
    ]),
    ("ch3.xhtml", "Codes and Counts", [
        "Door code 0451.",
        "About 250000 people came on 12/11/2026.",
        "Install version 1.2.3 now.",
        "Open 9:00 to 7:05.",
    ]),
]

CSS = """body { font-family: serif; font-size: 1.2em; line-height: 1.5; margin: 1em; }
h1 { font-size: 1.4em; }
"""


def chapter_xhtml(title, paras):
    body = "\n".join(f"    <p>{p}</p>" for p in paras)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
  <head>
    <meta charset="utf-8"/>
    <title>{title}</title>
    <link rel="stylesheet" type="text/css" href="style.css"/>
  </head>
  <body>
    <h1>{title}</h1>
{body}
  </body>
</html>
"""


def nav_xhtml():
    items = "\n".join(
        f'        <li><a href="{href}">{title}</a></li>' for href, title, _ in CHAPTERS
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
  <head><meta charset="utf-8"/><title>Contents</title></head>
  <body>
    <nav epub:type="toc" id="toc">
      <ol>
{items}
      </ol>
    </nav>
  </body>
</html>
"""


def opf():
    manifest = ['    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '    <item id="css" href="style.css" media-type="text/css"/>']
    spine = []
    for i, (href, _, _) in enumerate(CHAPTERS, 1):
        manifest.append(f'    <item id="c{i}" href="{href}" media-type="application/xhtml+xml"/>')
        spine.append(f'    <itemref idref="c{i}"/>')
    return f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
    <dc:title>{TITLE}</dc:title>
    <dc:language>en</dc:language>
    <dc:creator>reader-harness</dc:creator>
    <meta property="dcterms:modified">{MODIFIED}</meta>
  </metadata>
  <manifest>
{chr(10).join(manifest)}
  </manifest>
  <spine>
{chr(10).join(spine)}
  </spine>
</package>
"""


CONTAINER = """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""


def rwpm():
    """Readium Web Publication Manifest pointing at the unzipped EPUB."""
    return {
        "@context": "https://readium.org/webpub-manifest/context.jsonld",
        "metadata": {
            "@type": "http://schema.org/Book",
            "conformsTo": "https://readium.org/webpub-manifest/profiles/epub",
            "identifier": BOOK_ID,
            "title": TITLE,
            "language": "en",
            "modified": MODIFIED,
            "readingProgression": "ltr",
        },
        "links": [
            {"rel": "self", "href": "manifest.json", "type": "application/webpub+json"},
            # Readium navigators need a position list; one position per chapter is enough here
            {"href": "positions.json", "type": "application/vnd.readium.position-list+json"},
        ],
        "readingOrder": [
            {"href": f"OEBPS/{href}", "type": "application/xhtml+xml", "title": title}
            for href, title, _ in CHAPTERS
        ],
        "resources": [
            {"href": "OEBPS/style.css", "type": "text/css"},
            {"href": "OEBPS/nav.xhtml", "type": "application/xhtml+xml"},
        ],
        "toc": [{"href": f"OEBPS/{href}", "title": title} for href, title, _ in CHAPTERS],
    }


def positions():
    n = len(CHAPTERS)
    return {
        "total": n,
        "positions": [
            {
                "href": f"OEBPS/{href}",
                "type": "application/xhtml+xml",
                "title": title,
                "locations": {"progression": 0, "position": i + 1, "totalProgression": i / n},
            }
            for i, (href, title, _) in enumerate(CHAPTERS)
        ],
    }


def files():
    out = {
        "META-INF/container.xml": CONTAINER,
        "OEBPS/content.opf": opf(),
        "OEBPS/nav.xhtml": nav_xhtml(),
        "OEBPS/style.css": CSS,
    }
    for href, title, paras in CHAPTERS:
        out[f"OEBPS/{href}"] = chapter_xhtml(title, paras)
    return out


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    EXPLODED.mkdir(parents=True)
    content = files()
    epub = DIST / "sample.epub"
    with zipfile.ZipFile(epub, "w") as z:
        # mimetype first and uncompressed, as the EPUB spec requires
        info = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 11, 0, 0, 0))
        z.writestr(info, "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name in sorted(content):
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 11, 0, 0, 0))
            z.writestr(info, content[name], compress_type=zipfile.ZIP_DEFLATED)
    (EXPLODED / "mimetype").write_text("application/epub+zip", encoding="utf-8")
    for name, text in content.items():
        p = EXPLODED / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    (EXPLODED / "manifest.json").write_text(json.dumps(rwpm(), indent=2), encoding="utf-8")
    (EXPLODED / "positions.json").write_text(json.dumps(positions(), indent=2), encoding="utf-8")
    print(f"wrote {epub} and {EXPLODED}")


if __name__ == "__main__":
    main()
