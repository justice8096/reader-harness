"""reader-harness probe plugin for calibre.

calibre's E-book viewer has no plugin hook for drawing on pages, so this
adapter works on the book file: it runs probe-numbers on every spine
document and writes an annotated copy where each match is wrapped in
<span class="rh-number"> with a small stylesheet. Open the copy in the
viewer to see the result.

Command line (used by the harness):
  calibre-debug -r "Reader harness probe" -- IN.epub OUT.epub RESULT.json
"""
from calibre.customize import FileTypePlugin


class ReaderHarnessProbe(FileTypePlugin):
    name = "Reader harness probe"
    description = "Test adapter for reader-harness: marks numbers in an annotated copy of an EPUB."
    supported_platforms = ["windows", "osx", "linux"]
    author = "Justice E. Chase"
    version = (0, 1, 0)
    minimum_calibre_version = (7, 0, 0)
    file_types = {"epub"}
    # Never runs on import or conversion; only from the command line.
    on_import = False
    on_postimport = False
    on_preprocess = False
    on_postprocess = False

    def run(self, path_to_ebook):
        return path_to_ebook

    def cli_main(self, args):
        from calibre_plugins.reader_harness_probe.transform import main
        # calibre passes its own argv first; the last three are ours
        return main(list(args)[-3:])
