"""Annotate an EPUB with a reader-harness tool, using calibre's container API.

The tool is chosen with RH_TOOL (default number-readback) and found through
tools/tools.json. When an item has a read-back label it is shown as ruby
text above the number, and the label and grouped digits go in its tooltip.

The tool sees each spine document's body text in document order (element
text and tails, skipping script and style). Each item is wrapped in a span
when it lies inside one text run; items that cross element boundaries are
reported as errors instead of being split.
"""
import json
import os
import sys

RH_ROOT = os.environ.get("RH_ROOT", "/rh")
TOOL_ID = os.environ.get("RH_TOOL", "number-readback")


def load_tool(tool_id):
    import importlib
    with open(os.path.join(RH_ROOT, "tools", "tools.json"), encoding="utf-8") as f:
        spec = json.load(f)["tools"][tool_id]
    sys.path.insert(0, os.path.join(RH_ROOT, spec["py"][0]))
    return importlib.import_module(spec["py"][1])

XHTML = "http://www.w3.org/1999/xhtml"
SKIP = {"script", "style", "noscript", "template"}
CSS_NAME = "rh-probe.css"
CSS = """.rh-number, .rh-code { background-color: #ffe08a; color: #000; text-decoration: underline; }
/* read-back words above each number: large enough to read, in a plain sans-serif */
ruby.rh-readback rt { font-family: Verdana, Arial, sans-serif; font-size: 0.85em; color: #1f4f45; letter-spacing: 0.02em; }
/* keep the highlight the width of the digits, centred under the words */
ruby.rh-readback { ruby-align: center; margin: 0 0.2em; }
ruby.rh-readback > span { display: inline-block; line-height: 1.3; padding: 0 0.1em; }
/* room for the words above, so lines do not crowd each other */
p:has(ruby.rh-readback), li:has(ruby.rh-readback) { line-height: 2.6; }
"""
SUGGESTION_PREFIX = "In groups: "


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


def wrap(run, rel_start, rel_end, cls, label=None, suggestion=None):
    """Wrap characters [rel_start, rel_end) of one text run in a span; with a
    label, put the span in <ruby> with the label as <rt> above it."""
    from lxml import etree
    el, attr, _ = run
    s = getattr(el, attr)
    before, mid, after = s[:rel_start], s[rel_start:rel_end], s[rel_end:]
    span = etree.Element("{%s}span" % XHTML)
    span.set("class", cls)
    span.text = mid
    outer = span
    if label:
        title = label + ("\n" + SUGGESTION_PREFIX + suggestion if suggestion else "")
        span.set("title", title)
        outer = etree.Element("{%s}ruby" % XHTML)
        outer.set("class", "rh-readback")
        outer.append(span)
        rt = etree.SubElement(outer, "{%s}rt" % XHTML)
        rt.text = label
    outer.tail = after
    if attr == "text":
        el.text = before
        el.insert(0, outer)
    else:
        el.tail = before
        parent = el.getparent()
        parent.insert(parent.index(el) + 1, outer)
    return span


XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def doc_lang(root, fallback):
    """The document's own language (html lang or xml:lang), else the book's."""
    return root.get("lang") or root.get(XML_LANG) or fallback or "en"


def book_lang(container):
    """dc:language from the OPF, or None."""
    langs = container.opf_xpath("//dc:language")
    return langs[0].text.strip() if langs and langs[0].text else None


def annotate_doc(root, unit_id, tool, lang="en"):
    body = root.find(".//{%s}body" % XHTML)
    runs, text = text_runs(body)
    result = tool.annotate(text, unit_id, lang)
    record = {"unit": unit_id, "lang": result.get("lang", lang), "length": result["unit"]["length"], "tool": result["tool"],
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
        wrap(owner, item["start"] - owner[2], item["end"] - owner[2], "rh-" + item["kind"],
             item.get("label"), item.get("suggestion"))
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
        applied = []
        for sp in spans:
            shown = {"kind": sp.get("class")[3:], "text": sp.text or ""}
            parent = sp.getparent()
            if parent is not None and parent.tag.endswith("ruby"):
                rt = [c for c in parent if str(c.tag).endswith("rt")]
                shown["label"] = rt[0].text if rt else None
                title = sp.get("title") or ""
                if SUGGESTION_PREFIX in title:
                    shown["suggestion"] = title.split(SUGGESTION_PREFIX, 1)[1]
            applied.append(shown)
        records[unit_id]["applied"] = applied


def main(args):
    if len(args) < 3:
        print("usage: IN.epub OUT.epub RESULT.json")
        return 2
    src, dst, result_path = args[:3]
    from calibre.ebooks.oeb.polish.container import get_container
    out = {"reader": "calibre", "tool": TOOL_ID, "units": {}, "errors": [], "done": False}
    try:
        tool = load_tool(TOOL_ID)
        c = get_container(src, tweak_mode=True)
        c.add_file(CSS_NAME, CSS.encode("utf-8"), media_type="text/css")
        fallback = book_lang(c)
        for name, linear in c.spine_names:
            if "nav" in os.path.basename(name).lower():
                continue
            unit_id = os.path.splitext(os.path.basename(name))[0]
            root = c.parsed(name)
            out["units"][unit_id] = annotate_doc(root, unit_id, tool, doc_lang(root, fallback))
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
