"""Small screenshot comparison with Pillow.

A pixel counts as different when any channel differs by more than
CHANNEL_DELTA. The shot fails when the fraction of different pixels is
above the tolerance. A diff image is written next to the shot on failure.
"""
import shutil
from pathlib import Path

from PIL import Image, ImageChops

CHANNEL_DELTA = 24


BLACK_LIMIT = 0.30  # no harness page has a black background


def black_fraction(path):
    """Fraction of pixels that are pure or near black. A large value means
    a window that has not drawn yet, or an overlay over a black backdrop."""
    img = Image.open(path).convert("L")
    hist = img.histogram()
    return sum(hist[:16]) / (img.size[0] * img.size[1])


def compare(shot, baseline, tolerance, update=False):
    shot, baseline = Path(shot), Path(baseline)
    if update or not baseline.exists():
        if black_fraction(shot) > BLACK_LIMIT:
            return {"status": "FAIL", "detail": "refusing to save this as a baseline: it is mostly black, "
                                                "so the reader probably had not finished drawing"}
        baseline.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(shot, baseline)
        return {"status": "UPDATED" if update else "NEW", "detail": f"baseline saved to {baseline}"}
    a = Image.open(shot).convert("RGB")
    b = Image.open(baseline).convert("RGB")
    if a.size != b.size:
        return {"status": "FAIL", "detail": f"size {a.size} != baseline {b.size}"}
    diff = ImageChops.difference(a, b)
    # any channel over the delta marks the pixel
    bands = diff.split()
    mask = bands[0].point(lambda v: 255 if v > CHANNEL_DELTA else 0)
    for band in bands[1:]:
        mask = ImageChops.lighter(mask, band.point(lambda v: 255 if v > CHANNEL_DELTA else 0))
    changed = mask.histogram()[255]
    frac = changed / (a.size[0] * a.size[1])
    if frac > tolerance:
        out = shot.with_suffix(".diff.png")
        Image.composite(Image.new("RGB", a.size, (255, 0, 255)), a, mask).save(out)
        return {"status": "FAIL", "detail": f"{describe(frac)} changed (limit {describe(tolerance)}); changed pixels are pink in {out.name}"}
    return {"status": "PASS", "detail": "no pixels changed" if changed == 0 else f"{describe(frac)} changed"}


def describe(frac):
    """A pixel fraction in words, for example 'about 3 in 1,000 pixels'."""
    per_thousand = frac * 1000
    if per_thousand < 1:
        return "fewer than 1 in 1,000 pixels"
    return f"about {round(per_thousand):,} in 1,000 pixels"


if __name__ == "__main__":
    # imgdiff.py --mostly-black FILE: exit 0 if FILE is mostly black, else 1
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "--mostly-black":
        sys.exit(0 if black_fraction(sys.argv[2]) > BLACK_LIMIT else 1)
    print("usage: imgdiff.py --mostly-black FILE")
    sys.exit(2)
