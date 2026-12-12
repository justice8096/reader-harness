#!/usr/bin/env python3
"""Build the sample books used by every reader harness.

Writes, under fixtures/dist/, for each book in BOOKS:
  <name>.epub               EPUB 3
  <name>/                   the same EPUB unzipped (for Thorium Web)
  <name>/manifest.json      Readium Web Publication Manifest
  <name>/positions.json     Readium position list (the navigator needs one)
and also:
  sample.pdf                the English book as a PDF, one page per chapter

Each book declares its language in the package metadata and on every page,
so readers can pass it to tools. The text is chosen so every tool has a
known answer, listed in fixtures/expected/<tool>/<book>.json.

Standard library only. Output is byte-for-byte reproducible.
"""
import json
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
MODIFIED = "2026-12-11T00:00:00Z"
ZIP_TIME = (2026, 12, 11, 0, 0, 0)
NNBSP = " "

BOOKS = {
    "sample": {
        "lang": "en", "title": "Reader Harness Sample",
        "id": "urn:uuid:5b0c7f0e-3d1a-4e3c-9a55-2f6a3a1d0001",
        "chapters": [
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
        ],
    },
    "sample-fr": {
        "lang": "fr", "title": "Exemple du banc d’essai",
        "id": "urn:uuid:5b0c7f0e-3d1a-4e3c-9a55-2f6a3a1d0002",
        "chapters": [
            ("ch1.xhtml", "Les nombres sur la page", [
                "Le train part à 7h45 du quai 12.",
                "Votre code est 4 096 et le café ouvre à 9h.",
                "Pi vaut environ 3,14, pas 22/7.",
            ]),
            ("ch2.xhtml", "Codes et comptes", [
                "Code de la porte : 0451.",
                "Environ 250000 personnes sont venues le 12/11/2026.",
                f"La ville compte 1{NNBSP}000{NNBSP}000 d’habitants et 80 maisons.",
                "Version 1.2.3, ouvert à 7:05, salle 9hab.",
            ]),
        ],
    },
    "sample-es": {
        "lang": "es", "title": "Ejemplo del banco de pruebas",
        "id": "urn:uuid:5b0c7f0e-3d1a-4e3c-9a55-2f6a3a1d0003",
        "chapters": [
            ("ch1.xhtml", "Los números en la página", [
                "El tren sale a las 7:45 del andén 12.",
                "Su código es 4,096 y el café abre a las 9:00.",
                "Pi es casi 3.14, no 22/7.",
            ]),
            ("ch2.xhtml", "Códigos y cuentas", [
                "Código de la puerta: 0451.",
                "Unas 250000 personas vinieron el 12/11/2026.",
                "Hay 21000 casas y 1,000,000 de árboles.",
                "Versión 1.2.3, abre a la 1:05.",
            ]),
        ],
    },
}

CSS = """body { font-family: serif; font-size: 1.2em; line-height: 1.5; margin: 1em; }
h1 { font-size: 1.4em; }
"""

# ---------------------------------------------------------------- EPUB


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def chapter_xhtml(title, paras, lang):
    body = "\n".join(f"    <p>{esc(p)}</p>" for p in paras)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}">
  <head>
    <meta charset="utf-8"/>
    <title>{esc(title)}</title>
    <link rel="stylesheet" type="text/css" href="style.css"/>
  </head>
  <body>
    <h1>{esc(title)}</h1>
{body}
  </body>
</html>
"""


def nav_xhtml(book):
    items = "\n".join(f'        <li><a href="{href}">{esc(title)}</a></li>' for href, title, _ in book["chapters"])
    lang = book["lang"]
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}">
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


def opf(book):
    manifest = ['    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
                '    <item id="css" href="style.css" media-type="text/css"/>']
    spine = []
    for i, (href, _, _) in enumerate(book["chapters"], 1):
        manifest.append(f'    <item id="c{i}" href="{href}" media-type="application/xhtml+xml"/>')
        spine.append(f'    <itemref idref="c{i}"/>')
    return f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{book['lang']}">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{book['id']}</dc:identifier>
    <dc:title>{esc(book['title'])}</dc:title>
    <dc:language>{book['lang']}</dc:language>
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


def rwpm(book):
    """Readium Web Publication Manifest pointing at the unzipped EPUB."""
    return {
        "@context": "https://readium.org/webpub-manifest/context.jsonld",
        "metadata": {
            "@type": "http://schema.org/Book",
            "conformsTo": "https://readium.org/webpub-manifest/profiles/epub",
            "identifier": book["id"], "title": book["title"], "language": book["lang"],
            "modified": MODIFIED, "readingProgression": "ltr",
        },
        "links": [
            {"rel": "self", "href": "manifest.json", "type": "application/webpub+json"},
            # Readium navigators need a position list; one position per chapter is enough here
            {"href": "positions.json", "type": "application/vnd.readium.position-list+json"},
        ],
        "readingOrder": [{"href": f"OEBPS/{h}", "type": "application/xhtml+xml", "title": t} for h, t, _ in book["chapters"]],
        "resources": [{"href": "OEBPS/style.css", "type": "text/css"},
                      {"href": "OEBPS/nav.xhtml", "type": "application/xhtml+xml"}],
        "toc": [{"href": f"OEBPS/{h}", "title": t} for h, t, _ in book["chapters"]],
    }


def positions(book):
    n = len(book["chapters"])
    return {"total": n, "positions": [
        {"href": f"OEBPS/{h}", "type": "application/xhtml+xml", "title": t,
         "locations": {"progression": 0, "position": i + 1, "totalProgression": i / n}}
        for i, (h, t, _) in enumerate(book["chapters"])]}


def epub_files(book):
    out = {"META-INF/container.xml": CONTAINER, "OEBPS/content.opf": opf(book),
           "OEBPS/nav.xhtml": nav_xhtml(book), "OEBPS/style.css": CSS}
    for href, title, paras in book["chapters"]:
        out[f"OEBPS/{href}"] = chapter_xhtml(title, paras, book["lang"])
    return out


def write_epub(name, book):
    content = epub_files(book)
    with zipfile.ZipFile(DIST / f"{name}.epub", "w") as z:
        # mimetype first and uncompressed, as the EPUB spec requires
        z.writestr(zipfile.ZipInfo("mimetype", date_time=ZIP_TIME), "application/epub+zip",
                   compress_type=zipfile.ZIP_STORED)
        for fname in sorted(content):
            z.writestr(zipfile.ZipInfo(fname, date_time=ZIP_TIME), content[fname],
                       compress_type=zipfile.ZIP_DEFLATED)
    exploded = DIST / name
    exploded.mkdir()
    (exploded / "mimetype").write_text("application/epub+zip", encoding="utf-8")
    for fname, text in content.items():
        p = exploded / fname
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    (exploded / "manifest.json").write_text(json.dumps(rwpm(book), indent=2, ensure_ascii=False), encoding="utf-8")
    (exploded / "positions.json").write_text(json.dumps(positions(book), indent=2, ensure_ascii=False), encoding="utf-8")

# ---------------------------------------------------------------- PDF


def pdf_text(s):
    """A PDF string literal in WinAnsi encoding (covers é and ï)."""
    b = s.encode("cp1252")
    return "(" + "".join(chr(c) if 32 <= c < 127 and chr(c) not in "()\\" else f"\\{c:03o}" for c in b) + ")"


def write_pdf(path, book):
    """A small, tagged-free PDF: one US Letter page per chapter, Helvetica,
    WinAnsi text, no dates or random ids, so the bytes never change."""
    objects = []

    def add(body):
        objects.append(body)
        return len(objects)

    font = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    bold = add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    pages_id = len(objects) + 1 + 2 * len(book["chapters"])  # placeholder index, fixed below
    page_ids = []
    for _, title, paras in book["chapters"]:
        lines = [f"BT /F2 20 Tf 72 700 Td {pdf_text(title)} Tj ET"]
        y = 660
        for p in paras:
            lines.append(f"BT /F1 14 Tf 72 {y} Td {pdf_text(p)} Tj ET")
            y -= 28
        stream = "\n".join(lines)
        content = add(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
        page_ids.append(add(f"<< /Type /Page /Parent PAGES 0 R /MediaBox [0 0 612 792] "
                            f"/Resources << /Font << /F1 {font} 0 R /F2 {bold} 0 R >> >> /Contents {content} 0 R >>"))
    kids = " ".join(f"{p} 0 R" for p in page_ids)
    pages_id = add(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>")
    objects = [o.replace("PAGES", str(pages_id)) for o in objects]
    info = add(f"<< /Title {pdf_text(book['title'])} /Producer (reader-harness fixtures/build.py) >>")
    catalog = add(f"<< /Type /Catalog /Pages {pages_id} 0 R /Lang ({book['lang']}) >>")
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root {catalog} 0 R /Info {info} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(bytes(out))


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    for name, book in BOOKS.items():
        write_epub(name, book)
    write_pdf(DIST / "sample.pdf", BOOKS["sample"])
    print("wrote " + ", ".join(f"{n}.epub" for n in BOOKS) + ", sample.pdf in " + str(DIST))


if __name__ == "__main__":
    main()
