"""Read-only structural hints for one trusted local page. No visual or editor verdict."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter


def mm(value):
    match = re.fullmatch(r"\s*([+]?(?:\d+(?:\.\d*)?|\.\d+))(mm|cm|in|pt|pc)\s*", value)
    if not match:
        return None
    scale = {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4/72, "pc": 25.4/6}
    length = float(match[1]) * scale[match[2]]
    return length if math.isfinite(length) and length > 0 else None


def svg(raw):
    text = raw.decode("utf-8-sig")
    if any(s in text for s in ("<!DOCTYPE", "<!ENTITY", "\x00")):
        raise ValueError("Use trusted UTF-8 SVG without DTDs or entities.")
    root = ET.fromstring(text)
    if root.tag not in ("svg", "{http://www.w3.org/2000/svg}svg"):
        raise ValueError("Expected an SVG document.")
    counts = Counter()
    pending = [root]
    while pending:
        node = pending.pop()
        name = node.tag.split("}")[-1]
        if name in {"defs", "clipPath", "marker", "pattern", "mask", "symbol", "metadata"}:
            counts["definition_blocks"] += 1
            continue
        if name in {"path", "circle", "ellipse", "line", "rect", "polyline", "polygon"}:
            counts["geometry"] += 1
        elif name == "text" and any(t.strip() for t in node.itertext()):
            counts["text"] += 1
        elif name in {"image", "use", "style", "script", "filter", "foreignObject"}:
            counts[name] += 1
        pending.extend(node)
    size = [mm(root.get(field, "")) for field in ("width", "height")]
    return size, counts, {"method": "svg_element_counts", "size_basis": "root_attributes_only",
                          "rendering_verified": False}


def pdf(raw, number):
    try:
        import pymupdf as engine
    except ImportError:
        try:
            import fitz as engine
        except ImportError as error:
            raise ValueError("PDF mode needs an existing PyMuPDF installation.") from error
    with engine.open(stream=raw, filetype="pdf") as doc:
        if doc.needs_pass or not 1 <= number <= doc.page_count:
            raise ValueError("Page unavailable or document locked.")
        page = doc[number-1]
        rect = page.rect
        counts = Counter()
        for kind, _ in page.get_bboxlog():
            if kind in ("fill-path", "stroke-path", "fill-shade"):
                counts["geometry"] += 1
            elif kind in ("fill-text", "stroke-text"):
                counts["text"] += 1
            elif kind == "fill-image":
                counts["image"] += 1
            elif kind == "ignore-text":
                counts["ignored_text"] += 1
        size = [rect.width*25.4/72, rect.height*25.4/72]
        info = {"method": "pdf_paint_counts", "page": number, "pages": doc.page_count,
                "rotation": page.rotation, "rendering_verified": False}
        for key, box in (("media", page.mediabox), ("crop", page.cropbox)):
            physical = (box.height, box.width) if page.rotation % 180 else (box.width, box.height)
            info[key + "_mm"] = [v*25.4/72 for v in physical]
        return size, counts, info


def probe(path, page, target):
    if not path.is_file() or path.suffix.lower() not in (".svg", ".pdf"):
        raise ValueError("Choose one local SVG or PDF file.")
    with path.open("rb") as stream:
        raw = stream.read(32*1024*1024 + 1)
    if not 0 < len(raw) <= 32*1024*1024:
        raise ValueError("Use a nonempty file up to 32 MiB.")
    if path.suffix.lower() == ".svg":
        if page != 1:
            raise ValueError("SVG has only one canvas.")
        size, counts, report = svg(raw)
    else:
        size, counts, report = pdf(raw, page)
    hints = []
    if counts["image"]:
        hints.append("locate_image_layers")
    if counts["use"] or counts["foreignObject"]:
        hints.append("inspect_unresolved_content")
    if not counts["geometry"]:
        hints.append("no_direct_geometry_detected")
    if not counts["text"]:
        hints.append("no_direct_text_detected")
    if counts["ignored_text"]:
        hints.append("ignored_text_is_not_editable_evidence")
    known = all(x is not None and math.isfinite(x) and x > 0 for x in size)
    report.update(counts=dict(counts), hints=hints, marks_editable=None, labels_editable=None,
                  page_mm=[round(x, 3) for x in size] if known else None)
    if target is not None:
        if not all(math.isfinite(x) and x > 0 for x in target):
            raise ValueError("Expected positive finite width and height in mm.")
        boxes = [size]
        if "media_mm" in report:
            boxes.extend((report["media_mm"], report["crop_mm"]))
        matches = known and all(abs(x-y) <= 0.05 for box in boxes for x, y in zip(box, target))
        report.update(expected_mm=target, size_match=matches if known else None, tolerance_mm=0.05)
        if not matches:
            return 1, report
    return 0, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--page", type=int, default=1)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--a4", action="store_true", help="Check one assembled portrait manuscript page.")
    group.add_argument("--size-mm", type=float, nargs=2, metavar=("WIDTH", "HEIGHT"))
    args = parser.parse_args()
    try:
        code, report = probe(args.file, args.page, [210, 297] if args.a4 else args.size_mm)
    except Exception as exc:
        if isinstance(exc, ValueError) and str(exc).startswith(("Use ", "Choose ", "Expected ", "Page unavailable", "PDF mode", "SVG has")):
            print(str(exc), file=sys.stderr)
        print("Unverified:", type(exc).__name__, file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
