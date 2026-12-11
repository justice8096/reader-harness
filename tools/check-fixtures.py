#!/usr/bin/env python3
"""Check that the committed sample book matches a fresh build.

Compares what is inside the EPUB (entry names, order and contents), not
the zip bytes, because compressed bytes differ between zlib versions.
Also checks the unzipped copy and the Readium manifest files.
"""
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "fixtures" / "dist"


def entries(path):
    with zipfile.ZipFile(path) as z:
        return [(i.filename, i.compress_type if i.filename == "mimetype" else None, z.read(i)) for i in z.infolist()]


def tree(path):
    return {p.relative_to(path).as_posix(): p.read_bytes() for p in sorted(path.rglob("*")) if p.is_file()}


def main():
    with tempfile.TemporaryDirectory() as tmp:
        saved = Path(tmp) / "dist"
        shutil.copytree(DIST, saved)
        subprocess.run([sys.executable, str(ROOT / "fixtures" / "build.py")], check=True, stdout=subprocess.DEVNULL)
        problems = []
        if entries(saved / "sample.epub") != entries(DIST / "sample.epub"):
            problems.append("sample.epub contents differ from a fresh build")
        old, new = tree(saved / "sample"), tree(DIST / "sample")
        for name in sorted(set(old) | set(new)):
            if old.get(name) != new.get(name):
                problems.append(f"sample/{name} differs from a fresh build")
        # put the committed bytes back so the working tree is unchanged
        shutil.rmtree(DIST)
        shutil.copytree(saved, DIST)
    for p in problems:
        print("FAIL", p)
    print("PASS fixtures match a fresh build" if not problems else "Run python3 fixtures/build.py and commit fixtures/dist")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
