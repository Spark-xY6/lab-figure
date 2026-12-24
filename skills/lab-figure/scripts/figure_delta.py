"""Read-only, one-pair comparison of trusted SVGs or same-renderer 8-bit PNGs.

Exit 0: requested field changes only, or no changed pixels outside the boxes.
Exit 1: inspect differences or missing edits. Exit 2: invalid/unsupported input.
Neither mode verifies appearance, meaning, provenance or native editability.
"""
import argparse
import hashlib
import io
import json
import re
import sys
import xml.etree.ElementTree as ET
from functools import reduce
from pathlib import Path


def snapshot(path, max_bytes):
    if not path.is_file():
        raise ValueError(f"Not a regular input file: {path.name}")
    with path.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if not data or len(data) > max_bytes:
        raise ValueError("Empty input or over --max-mib. Use a smaller proof.")
    return data


def svg(raw):
    text = raw.decode("utf-8-sig")
    if "\x00" in text or "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise ValueError("Use a UTF-8 SVG without DTDs or entities.")
    declaration = re.match(r"<\?xml\s+.*?\?>", text, re.DOTALL)
    if declaration:
        enc = re.search(r'encoding\s*=\s*["\x27]([^"\x27]+)', declaration[0])
        if enc and enc[1].lower() != "utf-8":
            raise ValueError("Expected UTF-8 declaration.")
        text = text[declaration.end():]
    if "<?" in text:
        raise ValueError("Processing instructions are unsupported.")
    root = ET.fromstring(text)
    if root.tag not in {"svg", "{http://www.w3.org/2000/svg}svg"}:
        raise ValueError("Expected an SVG root.")
    ids = {}
    for node in root.iter():
        if "id" in node.attrib:
            key = node.get("id")
            if not key.strip() or key in ids:
                raise ValueError("Empty or duplicate SVG ID.")
            ids[key] = node
    return root, ids


def compare_svg(old, new, requests):
    left, before = svg(old)
    right, after = svg(new)
    seen = set()
    for key, field, previous, wanted in requests:
        if (key, field) in seen or previous == wanted:
            raise ValueError("Each requested field must change exactly once.")
        seen.add((key, field))
        if key not in before or key not in after:
            return 1, {"status": "missing_target", "id": key}
        node = before[key]
        if field == "#text":
            if len(node) or node.tag.split("}")[-1] not in {"text", "tspan", "title", "desc"}:
                raise ValueError("Use #text only on a single text leaf with an ID.")
            if node.text != previous:
                raise ValueError(f"Baseline text differs for ID {key}.")
            node.text = wanted
        else:
            if field == "id" or not field or field not in node.attrib:
                raise ValueError("Only existing non-ID attributes can be specified.")
            if node.get(field) != previous:
                raise ValueError(f"Baseline attribute differs for ID {key}.")
            node.set(field, wanted)
    # Simulate the complete approved patch in memory, then compare the whole tree.
    # No subtree is excluded, including children of an approved target.
    pending = [(left, right, "root")]
    first = []
    differences = 0
    while pending:
        a, b, path = pending.pop()
        fields = [f for f in ("tag", "text", "tail") if getattr(a, f) != getattr(b, f)]
        if len(a) != len(b):
            fields.append("child_count")
        fields.extend(k for k in sorted(set(a.attrib) | set(b.attrib))
                      if a.get(k) != b.get(k))
        if fields:
            differences += 1
            if len(first) < 6:
                first.append({"path": path, "id": a.get("id"), "fields": fields[:8]})
        if len(path) > 1024:
            raise ValueError("SVG nesting too deep.")
        for index in range(min(len(a), len(b)) - 1, -1, -1):
            pending.append((a[index], b[index], f"{path}/{index}"))
    return int(bool(differences)), {
        "status": "review_tree" if differences else "specified_fields_only",
        "requested_fields": len(seen), "mismatched_nodes": differences, "first": first,
    }


def compare_png(old, new, boxes, limit):
    try:
        from PIL import Image, ImageChops
    except ImportError as exc:
        raise ValueError("PNG mode requires an existing Pillow installation.") from exc

    def decode(data):
        if data[24:25] != b"\x08":
            raise ValueError("Expected an 8-bit PNG.")
        with Image.open(io.BytesIO(data), formats=["PNG"]) as proof:
            if proof.width * proof.height > limit or proof.mode not in {"RGB", "RGBA"}:
                raise ValueError("Use RGB or RGBA within --max-pixels.")
            proof.verify()
        with Image.open(io.BytesIO(data), formats=["PNG"]) as proof:
            if getattr(proof, "is_animated", False):
                raise ValueError("Use a single static frame.")
            proof.load()
            metadata = [proof.mode] + [proof.info.get(k) for k in (
                "dpi", "gamma", "srgb", "icc_profile", "chromaticity", "transparency", "exif")]
            return proof.convert("RGBA"), metadata

    a, meta_a = decode(old)
    b, meta_b = decode(new)
    if a.size != b.size or meta_a != meta_b:
        raise ValueError("Canvas or render metadata differ. Render both proofs identically.")
    width, height = a.size
    mask = Image.new("L", a.size, 0)
    for x0, y0, x1, y1 in boxes:
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise ValueError("Out-of-bounds or empty box.")
        mask.paste(255, (x0, y0, x1, y1))
    protected = mask.histogram()[0]
    if not protected:
        raise ValueError("Boxes cover the entire canvas.")
    delta = reduce(ImageChops.lighter, ImageChops.difference(a, b).split())
    total = width * height - delta.histogram()[0]
    delta.paste(0, (0, 0, width, height), mask)
    outside = width * height - delta.histogram()[0]
    status = "review_outside" if outside else ("outside_identical" if total else "no_visible_edit")
    return int(bool(outside) or not total), {
        "status": status, "size": a.size, "protected_pixels": protected,
        "changed_inside": total - outside, "changed_outside": outside,
        "outside_bbox": delta.getbbox(), "boxes": boxes, "inside_verified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--change", action="append", nargs=4, metavar=("ID", "FIELD", "OLD", "NEW"))
    group.add_argument("--box", action="append", nargs=4, type=int, metavar=("X0", "Y0", "X1", "Y1"))
    parser.add_argument("--max-mib", default=16, type=int, help="per input, default 16")
    parser.add_argument("--max-pixels", default=16000000, type=int, help="per PNG, default 16000000")
    args = parser.parse_args()
    if args.max_mib <= 0 or args.max_pixels <= 0:
        parser.error("Resource limits must be positive.")
    old, new = (snapshot(p, args.max_mib * 1048576) for p in (args.before, args.after))
    if args.change:
        code, result = compare_svg(old, new, args.change)
    else:
        code, result = compare_png(old, new, args.box, args.max_pixels)
    result.update(before_sha256=hashlib.sha256(old).hexdigest(),
                  after_sha256=hashlib.sha256(new).hexdigest())
    print(json.dumps(result, sort_keys=True))
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"UNVERIFIED: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(2)
