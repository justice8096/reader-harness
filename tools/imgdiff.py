"""Small screenshot comparison with Pillow.

A pixel counts as different when any channel differs by more than
CHANNEL_DELTA. The shot fails when the fraction of different pixels is
above the tolerance. A diff image is written next to the shot on failure.
"""
import shutil
from pathlib import Path

from PIL import Image, ImageChops

CHANNEL_DELTA = 24


def compare(shot, baseline, tolerance, update=False):
    shot, baseline = Path(shot), Path(baseline)
    if update or not baseline.exists():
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
