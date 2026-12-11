"""Annotate an EPUB with a reader-harness tool, using calibre's container API.

The tool sees each spine document's body text in document order (element
text and tails, skipping script and style). Each item is wrapped in a span
when it lies inside one text run; items that cross element boundaries are
reported as errors instead of being split.
"""
import json
import os
import sys

RH_ROOT = os.environ.get("RH_ROOT", "/rh")
sys.path.insert(0, os.path.join(RH_ROOT, "probe", "py"))
import probe_numbers  # noqa: E402

XHTML = "http://www.w3.org/1999/xhtml"
SKIP = {"script", "style", "noscript", "template"}
CSS_NAME = "rh-probe.css"
CSS = ".rh-number { background-color: #ffe08a; color: #000; text-decoration: underline; }\n"


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def text_runs(body):
    """List of (element, attr, start) for every text run, plus the full text.
    attr is 'text' or 'tail'."""
    runs, parts, pos = [], [], 0

    def visit(el):
        nonlocal pos
        if local(el.tag) in SKIP:
            return
        if el.text:
            runs.append((el, "text", pos))
            parts.append(el.text)
            pos += len(el.text)
        for child in el:
            visit(child)
            if child.tail:
                runs.append((child, "tail", pos))
                parts.append(child.tail)
                pos += len(child.tail)

    visit(body)
    return runs, "".join(parts)


def wrap(run, rel_start, rel_end, cls):
    """Wrap characters [rel_start, rel_end) of one text run in a span."""
    from lxml import etree
    el, attr, _ = run
    s = getattr(el, attr)
    before, mid, after = s[:rel_start], s[rel_start:rel_end], s[rel_end:]
    span = etree.Element("{%s}span" % XHTML)
    span.set("class", cls)
    span.text = mid
    span.tail = after
    if attr == "text":
        el.text = before
        el.insert(0, span)
    else:
        el.tail = before
        parent = el.getparent()
        parent.insert(parent.index(el) + 1, span)
    return span


def annotate_doc(root, unit_id):
    body = root.find(".//{%s}body" % XHTML)
    runs, text = text_runs(body)
    result = probe_numbers.annotate(text, unit_id)
    record = {"unit": unit_id, "length": result["unit"]["length"], "tool": result["tool"],
              "items": result["items"], "applied": [], "errors": []}
    # Work from the last item back so earlier offsets stay valid.
    for item in reversed(result["items"]):
        owner = None
        for run in runs:
            el, attr, start = run
            length = len(getattr(el, attr))
            if start <= item["start"] and item["end"] <= start + length:
                owner = run
                break
        if owner is None:
            record["errors"].append("item crosses elements, not wrapped: %r" % item["text"])
            continue
        wrap(owner, item["start"] - owner[2], item["end"] - owner[2], "rh-" + item["kind"])
    return record


def link_css(root, href):
    head = root.find(".//{%s}head" % XHTML)
    from lxml import etree
    link = etree.SubElement(head, "{%s}link" % XHTML)
    link.set("rel", "stylesheet")
    link.set("type", "text/css")
    link.set("href", href)


def check_output(path, records):
    """Re-open the written book and record what was actually wrapped."""
    from calibre.ebooks.oeb.polish.container import get_container
    c = get_container(path, tweak_mode=True)
    for name, linear in c.spine_names:
        unit_id = os.path.splitext(os.path.basename(name))[0]
        if unit_id not in records:
            continue
        root = c.parsed(name)
        spans = root.xpath('//*[local-name()="span"][starts-with(@class, "rh-")]')
        records[unit_id]["applied"] = [{"kind": s.get("class")[3:], "text": s.text or ""} for s in spans]


def main(args):
    if len(args) < 3:
        print("usage: IN.epub OUT.epub RESULT.json")
        return 2
    src, dst, result_path = args[:3]
    from calibre.ebooks.oeb.polish.container import get_container
    out = {"reader": "calibre", "units": {}, "errors": [], "done": False}
    try:
        c = get_container(src, tweak_mode=True)
        c.add_file(CSS_NAME, CSS.encode("utf-8"), media_type="text/css")
        for name, linear in c.spine_names:
            if "nav" in os.path.basename(name).lower():
                continue
            unit_id = os.path.splitext(os.path.basename(name))[0]
            root = c.parsed(name)
            out["units"][unit_id] = annotate_doc(root, unit_id)
            link_css(root, c.name_to_href(CSS_NAME, name))
            c.dirty(name)
        c.commit(dst)
        check_output(dst, out["units"])
        out["done"] = True
    except Exception as e:  # report, do not crash the harness
        import traceback
        out["errors"].append("".join(traceback.format_exception_only(type(e), e)).strip())
        traceback.print_exc()
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("wrote", result_path)
    return 0
