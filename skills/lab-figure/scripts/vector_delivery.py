"""Audit final PDF artwork pages or match trusted native receipts without starting Illustrator."""
import argparse
import hashlib
import json
from pathlib import Path
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as data:
        return hashlib.file_digest(data, "sha256").hexdigest()


def scan_pdf(path, pages=None, editable=False):
    import fitz
    before=digest(path)
    result=[]
    with fitz.open(path, filetype="pdf") as pdf:
        require(not pdf.needs_pass and len(pdf)>0,"Empty or locked PDF")
        selected=list(range(1,len(pdf)+1)) if pages is None else pages
        require(selected and len(set(selected))==len(selected) and
                all(1<=n<=len(pdf) for n in selected),"Invalid page selection")
        for n in selected:
            page=pdf[n-1]
            paints=[x[0] for x in page.get_bboxlog()]
            images=max(paints.count("fill-image"),len(page.get_image_info()))
            paths=sum(x in ("fill-path","stroke-path","fill-shade") for x in paints)
            text=sum(x in ("fill-text","stroke-text") for x in paints)
            fonts=page.get_fonts()
            missing=sorted({f[3] for f in fonts if not f[0] or not pdf.extract_font(f[0])[3]})
            require(images==0,f"Page {n}: {images} image paints; inspect the actual export")
            require(paths or (editable and text),f"Page {n}: no vector graphic paints")
            if editable:
                require(text and fonts and not missing,f"Page {n}: missing visible live type or embedded font {missing}")
            result.append(dict(page=n,image_paints=images,geometry_paints=paths,text_paints=text,
                               fonts=len(fonts),unembedded=missing))
    require(before==digest(path),"PDF changed during inspection")
    return result


def match(receipt, file, version):
    # 只比较可信旧记录；调用方仍须核实原清单、版本、实际使用位置与目标。
    from illustrator_labels import SCHEMA, HERE
    ext=file.suffix.lower()[1:]
    require(ext in ("ai","pdf","svg"),"Expected an AI, PDF or SVG master")
    entry=receipt["native_reopen"]["master."+ext]
    require(receipt["schema"]==SCHEMA and receipt["illustrator_version"]==version==receipt["editor"]["version"]
            and receipt["svg_label_structure"]=="PASS","Wrong receipt version")
    require(receipt["helpers"]=={f:digest(HERE/f) for f in ("illustrator_labels.py","illustrator_native.jsx",
                                                            "label_integrity.py","vector_delivery.py")},
            "Helper changed; revalidate")
    require(entry["sha256"]==digest(file) and entry["edits_persisted"]==entry["whole_frame_edits"]
            ==receipt["label_count"]>0 and entry["script_runs_checked"]==receipt["script_runs"]
            and entry["raster"]==entry["placed"]==entry["non_native"]==0
            and entry["grouped_panels_checked"]==receipt["panel_count"] and len(entry["proof_sha256"])==64,
            f"Stale or incomplete receipt: {file}")
    return dict(file=str(file),native_evidence="MATCHED_PRIOR_ONLY",sha256=entry["sha256"])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    action=ap.add_mutually_exclusive_group(required=True)
    action.add_argument("--pdf",type=Path)
    action.add_argument("--receipt",type=Path)
    ap.add_argument("--pages",type=int,nargs="+")
    ap.add_argument("--editable-pdf",action="store_true")
    ap.add_argument("--files",type=Path,nargs="+")
    ap.add_argument("--editor-version")
    args=ap.parse_args()
    report=dict(visual_review="UNVERIFIED",new_illustrator_test=False)
    if args.pdf:
        require(not args.files and not args.editor_version,"Unexpected receipt options")
        report["sha256"]=digest(args.pdf)
        report["pdf_structure"]=scan_pdf(args.pdf,args.pages,args.editable_pdf)
        require(report["sha256"]==digest(args.pdf),"PDF changed")
    else:
        require(args.files and args.editor_version and not args.pages and not args.editable_pdf,
                "Supply --files and --editor-version with --receipt")
        receipt=json.loads(args.receipt.read_bytes())
        report["matches"]=[match(receipt,f,args.editor_version) for f in args.files]
    print(json.dumps(report,ensure_ascii=True))


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print("[STOP]",exc,file=sys.stderr)
        sys.exit(1)
