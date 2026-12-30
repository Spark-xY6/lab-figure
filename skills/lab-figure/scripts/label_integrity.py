"""核对作者清单与已关闭的 SVG。只证明结构，编辑器须独立验收。"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

SVG = "{http://www.w3.org/2000/svg}"
FACES = {"regular": "ArialMT", "bold": "Arial-BoldMT",
         "italic": "Arial-ItalicMT", "bold_italic": "Arial-BoldItalicMT"}
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
INHERITED = {"font-family", "font-style", "font-weight", "font-size", "text-anchor"}
FORCE = {"textlength", "lengthadjust", "letter-spacing", "word-spacing",
         "rotate", "dx", "dy", "writing-mode", "unicode-bidi", "font",
         "alignment-baseline", "dominant-baseline", "direction", "kerning"}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique_pairs(pairs):
    result = {}
    for key, val in pairs:
        require(key not in result, f"Duplicate inventory key: {key!r}")
        result[key] = val
    return result


def manifest(data):
    require(isinstance(data, dict) and set(data) <= {"labels", "binding"}
            and isinstance(data.get("labels"), list) and data["labels"],
            "Expected nonempty producer inventory with labels[]")
    require(data.get("binding", "order") in ("order", "id"), "Unknown SVG binding")
    seen = set()
    expected = []
    for i, item in enumerate(data["labels"], 1):
        require(isinstance(item, dict) and set(item) == {"id", "runs"},
                f"Label {i}: require id and runs")
        name, parts = item["id"], item["runs"]
        require(isinstance(name, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.:-]*", name)
                and name not in seen, f"Bad or duplicate label id at index {i}: {name!r}")
        seen.add(name)
        require(isinstance(parts, list) and parts, f"{name}: empty label")
        runs = []
        for r in parts:
            require(isinstance(r, dict) and set(r) <= {"text", "face", "script"},
                    f"{name}: unexpected run fields")
            s, face, role = r.get("text"), r.get("face", "regular"), r.get("script", "base")
            require(isinstance(s, str) and s and all(c.isprintable() or c == "\u00a0" for c in s)
                    and isinstance(face, str) and face in FACES and role in ("base", "sub", "super"),
                    f"{name}: invalid text, face or script")
            require(not runs or runs[-1][1:] != (face, role),
                    f"{name}: coalesce adjacent same-style runs before rendering")
            runs.append((s, face, role))
        require(any(s.strip() and role == "base" for s, _, role in runs),
                f"{name}: missing nonempty baseline")
        expected.append((name, runs))
    return expected


def attrs(node):
    out = {k.lower(): v.strip() for k, v in node.attrib.items() if k != "style"}
    for bit in node.get("style", "").split(";"):
        if bit.strip():
            k, sep, v = bit.partition(":")
            require(sep and v.strip(), "Unsupported inline style")
            out[k.strip().lower()] = v.strip()
    return out


def scalar(value, label):
    require(re.fullmatch(NUMBER + r"(?:px)?", value) is not None,
            f"{label}: use one finite SVG user-unit or px value, got {value!r}")
    n = float(value.removesuffix("px"))
    require(math.isfinite(n), f"{label}: nonfinite value")
    return n


def font_face(p, name):
    require(p.get("font-family", "").split(",")[0].strip(" '\"") == "Arial",
            f"{name}: require explicit or inherited Arial")
    weight, style = p.get("font-weight", "normal"), p.get("font-style", "normal")
    require(weight in ("normal", "400", "bold", "700") and style in ("normal", "italic"),
            f"{name}: unsupported weight or style")
    return ("regular", "bold", "italic", "bold_italic")[
        int(weight in ("bold", "700")) + 2 * int(style == "italic")]


def inspect_label(node, p, name):
    require(not (FORCE & p.keys()) and "baseline-shift" not in p,
            f"{name}: forced spacing, positioning or whole-label shift")
    for k in ("x", "y"):
        if k in p:
            scalar(p[k], name)
    anchor = p.get("text-anchor", "start")
    require(anchor in ("start", "middle", "end"), f"{name}: unsupported anchor")
    runs = []

    def add(s, props, shift):
        if not s:
            return
        if "font-size" in props:
            require(scalar(props["font-size"], name) > 0, f"{name}: font size must be positive")
        role = "sub" if shift < 0 else "super" if shift > 0 else "base"
        face = font_face(props, name)
        require(not runs or (runs[-1]["face"], runs[-1]["script"]) != (face, role),
                f"{name}: redundant split within one continuous style")
        runs.append(dict(text=s, face=face, script=role, size=props.get("font-size"), shift=shift))

    add(node.text, p, 0)
    for c in node:
        require(c.tag == SVG + "tspan" and not len(c) and c.text,
                f"{name}: only nonempty direct style spans supported")
        a = attrs(c)
        require(set(a) <= (INHERITED - {"text-anchor"}) | {"id", "baseline-shift"},
                f"{name}: positioned, transformed or unsupported tspan: {sorted(a)}")
        shift = scalar(a.get("baseline-shift", "0"), name)
        add(c.text, {**p, **a}, shift)
        add(c.tail, p, 0)
    return dict(id=name, anchor=anchor, parent_size=p.get("font-size"),
                text="".join(r["text"] for r in runs), runs=runs)


def scan(root, data):
    expected = manifest(data)
    require(root.tag == SVG + "svg", "Expected SVG namespace and root")
    found, ids = [], set()
    graphic_ids = {n.get("id") for n in root.iter() if n.get("id") and
                   n.tag in {SVG+k for k in ("path", "circle", "rect", "polygon", "ellipse",
                                              "line", "polyline")} and not len(n)}
    for n in root.iter():
        if n.get("id") is not None:
            require(n.get("id") not in ids, f"Duplicate SVG id: {n.get('id')}")
            ids.add(n.get("id"))
        if n.tag == SVG + "style":
            css = "".join(n.itertext())
            require(not re.search(r"(?:^|[;{])\s*(?:font(?:-[\w-]+)?|(?:word|letter)-spacing|"
                                  r"baseline-shift|(?:d?[xy])|rotate|text-anchor|display|visibility)"
                                  r"\s*:|@import", css, re.I), "Resolve stylesheet text styles inline")
        if n.tag == SVG+"use":
            ref = n.get("href", n.get("{http://www.w3.org/1999/xlink}href", ""))
            require(ref.startswith("#") and ref[1:] in graphic_ids, "Unsupported or text-bearing use")
        require(n.tag not in {SVG+k for k in ("textPath", "tref", "foreignObject", "script")},
                "Expand text references or unsupported elements at the producer")
    def visit(n, inherited, blocked):
        if n.tag not in {SVG+k for k in ("svg", "g", "a", "switch", "text", "defs",
                                         "mask", "symbol", "clipPath", "pattern", "marker")}:
            require(not any(t.tag == SVG+"text" for t in n.iter()), "Unsupported text ancestor")
            return
        a = attrs(n)
        bad = (blocked or n.tag not in {SVG+"svg", SVG+"g", SVG+"text"} or
               a.get("display") == "none" or a.get("visibility") in ("collapse", "hidden")
               or any(
                   re.fullmatch(r"0+(?:\.0*)?%?", a.get(k, "")) for k in ("opacity", "fill-opacity"))
               or bool(FORCE & a.keys()))
        p = {**inherited, **a}
        if n.tag == SVG+"text":
            require(not bad and p.get("fill") != "none",
                    f"Hidden, referenced or positioned text at #{len(found)+1}")
            found.append((n, p))
        else:
            for c in n:
                visit(c, {k: v for k, v in p.items() if k in INHERITED or k == "fill"}, bad)
    visit(root, {}, False)
    require(len(found) == len(expected),
            f"Expected {len(expected)} whole labels, found {len(found)} SVG text objects")
    if data.get("binding") == "id":
        names = {name: runs for name, runs in expected}
        require({n.get("id") for n, _ in found} == set(names), "SVG id set differs from inventory")
        expected = [(n.get("id"), names[n.get("id")]) for n, _ in found]
    records = []
    for (n, p), (name, want) in zip(found, expected):
        rec = inspect_label(n, p, name)
        actual = [(r["text"], r["face"], r["script"]) for r in rec["runs"]]
        require(actual == want, f"{name}: SVG runs {actual!r} differ from producer {want!r}")
        records.append(rec)
    return records


def sha(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 256), b""):
        h.update(chunk)
    return h.hexdigest()


def check(svg: Path, labels: Path):
    require(labels.is_file(), f"Missing {labels}: supply --labels from producer, never infer from SVG")
    payload = labels.read_bytes()
    data = json.loads(payload.decode("utf-8-sig"), object_pairs_hook=unique_pairs)
    with svg.open("rb") as stream:
        digest = sha(stream)
        stream.seek(0)
        root = ET.parse(stream).getroot()
        stream.seek(0)
        require(sha(stream) == digest, "SVG changed during audit")
    records = scan(root, data)
    report = dict(svg_sha256=digest, inventory_sha256=hashlib.sha256(payload).hexdigest(),
                  label_count=len(records), runs=sum(len(r["runs"]) for r in records),
                  script_runs=sum(t["script"] != "base" for r in records for t in r["runs"]),
                  svg_label_structure="PASS", illustrator_frames="UNVERIFIED",
                  binding=data.get("binding", "order"))
    return report, records, root


def main():
    parser = argparse.ArgumentParser(description="Check complete producer labels in a closed SVG")
    parser.add_argument("--svg", type=Path, required=True)
    parser.add_argument("--labels", type=Path)
    args = parser.parse_args()
    report, _, _ = check(args.svg, args.labels or args.svg.with_suffix(".labels.json"))
    print(json.dumps(report, ensure_ascii=True))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ET.ParseError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)
