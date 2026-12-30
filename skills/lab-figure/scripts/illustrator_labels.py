"""Portable handoff and Windows native proof for trusted single-board Arial sources."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import csv
import shutil
import uuid
import time
from contextlib import contextmanager
from label_integrity import SVG, FACES, attrs, check, require, scalar, sha

HERE = Path(__file__).resolve().parent
JSX = (HERE/"illustrator_native.jsx").read_text(encoding="utf-8")
SCHEMA = "native-v2"


def glyphs(records):
    from fontTools.ttLib import TTFont
    paths = {"regular": "arial.ttf", "italic": "ariali.ttf", "bold": "arialbd.ttf",
             "bold_italic": "arialbi.ttf"}
    needed = {}
    style_keys = {font: style for style, font in FACES.items()}
    for rec in records:
        for r in rec["runs"]:
            needed.setdefault(style_keys[r["face"]], set()).update(map(ord, r["text"]))
    fingerprints = {}
    for face, points in needed.items():
        path = Path(os.environ["WINDIR"]) / "Fonts" / paths[face]
        fingerprints[face] = digest(path)
        with TTFont(path) as ft:
            require(ft["name"].getDebugName(6) == FACES[face], f"Unexpected face: {path}")
            cmap = ft.getBestCmap()
            require(cmap and all(code <= 0xffff and code in cmap and ft.getGlyphID(cmap[code]) > 0
                                 for code in points), f"Unsupported or missing glyph in {face}")
    return fingerprints


def stage(root, records):
    # 标记只用于将已验清单映射到 Illustrator 导入的原锚点，不靠空间距离猜测。
    for n in root.iter():
        require(n.tag.startswith(SVG) and n.tag[len(SVG):] in {
            "svg", "g", "text", "tspan", "title", "desc", "defs", "style", "path", "line",
            "polyline", "polygon", "circle", "ellipse", "rect", "linearGradient",
            "radialGradient", "stop"}, f"Unsupported native import element: {n.tag}")
        for k, v in n.attrib.items():
            name = k.split("}")[-1].lower()
            require(not name.startswith("on") and name != "base", "Active or indirect content")
            if name in {"href", "src"}:
                raise ValueError("External or embedded asset")
            if name in {"style", "fill", "stroke", "filter", "mask", "clip-path"}:
                require(not re.search(r"url\s*\(\s*[^#]", v, re.I), "External URL")
        if n.tag == SVG+"style":
            require(not re.search(r"@|url\s*\(|\\", n.text or "", re.I), "Unsupported CSS reference")
    nodes = list(root.iter(SVG+"text"))
    require(len(nodes) == len(records), "Ambiguous source")
    for i, (n, rec) in enumerate(zip(nodes, records)):
        size = scalar(rec.pop("parent_size") or "", rec["id"])
        require(size > 0, "Missing usable parent font size")
        for r in rec["runs"]:
            r["ratio"] = scalar(r.pop("size") or "", rec["id"]) / size
            r["shift"] /= size
            require(r["ratio"] > 0 and math.isfinite(r["ratio"]) and math.isfinite(r["shift"]),
                    "Bad style metrics")
            r["face"] = FACES[r["face"]]
        require("transform" not in attrs(n) or "transform:" not in n.get("style", ""),
                "Use a transform attribute, not CSS positioning")
        del n[:]
        rec["marker"] = n.text = f"NFq{i:06d}"
        n.set("text-anchor", "start")
        n.set("style", n.get("style", "").rstrip(";") + ";text-anchor:start")
    ET.register_namespace("", SVG[1:-1])
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def digest(path):
    with path.open("rb") as stream:
        return sha(stream)


def pack(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


def key(obj):
    return hashlib.sha256(pack(obj).encode()).hexdigest()


def put(path, obj):
    data = pack(obj).encode()
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def load(path):
    require(path.is_file() and not path.is_symlink() and path.resolve() == path.absolute(), "Indirect receipt")
    return json.loads(path.read_bytes())


def bind_panels(root, records, required):
    # 单图不推断分组。多图必须提供可由图源直接验证的面板及用途组。
    groups, paths = {}, {}
    labels = dict(zip(root.iter(SVG+"text"), records))
    panels = [n for n in root if n.tag == SVG+"g" and n.get("id", "").startswith("Panel_")]
    if not panels:
        require(not required and not any(n.get("id", "").startswith("Panel_") for n in root.iter()),
                "Expected top-level Panel_* groups")
        return groups, paths
    require(all(n in panels or n.tag in {SVG+x for x in ("defs","title","desc","style")} for n in root),
            "Unassigned elements outside panels")
    for group in panels:
        panel = group.get("id")
        require(re.fullmatch(r"Panel_[A-Za-z0-9]+", panel) and len(group), "Invalid panel")
        groups["$"+panel] = ""
        for sub in group:
            name = sub.get("id", "")
            require(sub.tag == SVG+"g" and len(sub) and re.fullmatch(
                r"(?:Axes|Data|Stats|Labels|Artwork)_"+panel[6:]+r"(?:_[A-Za-z0-9]+)?", name),
                "Name each panel role, e.g. Data_A")
            groups["$"+name] = panel
            paths["$"+name] = sum(n.tag[len(SVG):] in {
                "path","circle","ellipse","rect","line","polyline","polygon"} for n in sub.iter())
            for n in sub.iter(SVG+"text"):
                labels[n]["role"] = name
    require(all("role" in r for r in records), "Unassigned text")
    return groups, paths


def read_source(svg, labels, required):
    audit, records, root = check(svg, labels)
    groups, paths = bind_panels(root, records, required)
    slots = stage(root, records)
    return audit, records, slots, groups, paths


def prepare(args):
    require((args.base_ai is None) == (args.base_svg is None) == (args.base_labels is None),
            "Supply all three base files together")
    audit, rows, slots, groups, paths = read_source(args.svg, args.labels, args.require_panels)
    base, changes = [], []
    inputs = {args.svg:audit["svg_sha256"], args.labels:audit["inventory_sha256"]}
    if args.base_ai:
        before, base, oldslots, oldgroups, _ = read_source(args.base_svg, args.base_labels, args.require_panels)
        # 占位符把锚点统一为起点。局部改字前还要按原始记录检查对齐，避免标签整体平移。
        require(before["binding"] == audit["binding"] == "id",
                "Use stable label IDs in both inventories when patching an AI master")
        require([(x["id"], x["anchor"]) for x in base] == [(x["id"], x["anchor"]) for x in rows],
                "Label identity, order or alignment changed in a text-only patch")
        require(args.base_ai.suffix.lower()==".ai" and oldslots==slots and oldgroups==groups,
                "For AI patching only label content and its spans may change")
        inputs.update({args.base_ai:digest(args.base_ai),args.base_svg:before["svg_sha256"],
                       args.base_labels:before["inventory_sha256"]})
        audit["base"] = dict(ai=inputs[args.base_ai], svg=before["svg_sha256"], labels=before["inventory_sha256"])
    for idx, rec in enumerate(rows):
        if base:
            rec["changed"] = rec != base[idx]
            if rec["changed"]:
                changes.append(rec["id"])
        start = 0
        first = None
        digits = []
        for run in rec["runs"]:
            if run["shift"]:
                digits.append(start)
            elif first is None and run["text"].strip():
                first = start + len(run["text"]) - len(run["text"].lstrip())
            start += len(run["text"])
        value = list(rec["text"])
        value[first] = "E" if value[first]!="E" else "R"
        rec["test"] = "".join(value)
        for i in digits:
            value[i] = "7" if value[i]!="7" else "8"
        rec.update(finalText="".join(value), digits=digits)
    audit.update(changed_ids=changes, panel_count=sum(not x for x in groups.values()),
                 schema=SCHEMA, slot_sha256=hashlib.sha256(slots).hexdigest(),
                 helpers={f:digest(HERE/f) for f in ("illustrator_labels.py","illustrator_native.jsx",
                                                      "label_integrity.py","vector_delivery.py")})
    require(not base or changes, "No label change, retain the approved AI")
    return audit, inputs, slots, dict(records=rows, base=base, groups=groups, paths=paths,
                                      panels=audit["panel_count"])


def editor():
    import winreg
    import win32api
    def reg(k):
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, k) as h:
            return winreg.QueryValueEx(h, None)[0]
    server = reg("CLSID\\" + reg(r"Illustrator.Application\CLSID") + r"\LocalServer32")
    path = Path(re.match(r'^"?(.+?Illustrator\.exe)"?(?:\s|$)', server, re.I)[1])
    ver = win32api.GetFileVersionInfo(str(path), "\\")
    a, b = ver["FileVersionMS"], ver["FileVersionLS"]
    return dict(version=f"{a>>16}.{a&65535}.{b>>16}", build=b&65535, exe_sha256=digest(path))


@contextmanager
def exclusive():
    # 锁归实际调用 COM 的子进程持有，跨任务和桌面会话生效。
    import win32event
    import win32api
    lock = win32event.CreateMutex(None, False, r"Global\NatureFigure_Illustrator_Automation")
    code = win32event.WaitForSingleObject(lock, 0)
    try:
        require(code in (0,128), "Illustrator automation busy; leave the other task alone")
        yield
    finally:
        if code in (0,128):
            win32event.ReleaseMutex(lock)
        win32api.CloseHandle(lock)


def snapshot():
    result = subprocess.run(["tasklist.exe","/fo","csv","/nh"], stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=15, check=True)
    return [(r[0],r[1]) for r in csv.reader(result.stdout.decode("mbcs","replace").splitlines())
            if len(r)>1 and r[0].lower() in {"illustrator.exe","winword.exe","powerpnt.exe","endnote.exe"}]


def private_copy(src, dst, sha256):
    require(src.is_file() and not src.is_symlink(), "Not a regular input")
    with src.open("rb") as inp, dst.open("xb") as out:
        shutil.copyfileobj(inp, out)
    require(digest(dst)==sha256, "Copy differs from source")


def vector_check(path, ext):
    if ext in ("pdf","ai"):
        from vector_delivery import scan_pdf
        meta = scan_pdf(path, None, True)
        require(len(meta)==1, "Expected a single board")
        return meta[0]
    tree = ET.parse(path)
    tags = [node.tag.split("}")[-1] for node in tree.iter()]
    # 只接受本机 Illustrator 写出的嵌入式编辑信息引用。禁止其他外部对象。
    adobe="{http://ns.adobe.com/AdobeIllustrator/10.0/}"
    link="{http://www.w3.org/1999/xlink}href"
    refs=list(tree.iter(SVG+"foreignObject"))
    data=list(tree.iter(adobe+"aipgf"))
    require("image" not in tags and "script" not in tags and "text" in tags
            and tags.count("foreignObject")==len(refs)==len(data)==1
            and len(refs[0])==1 and refs[0][0].tag==adobe+"aipgfRef" and not len(refs[0][0])
            and refs[0].get("requiredExtensions")==adobe[1:-1]
            and data[0].get("id")=="adobe_illustrator_pgf" and (data[0].text or "").strip()
            and refs[0][0].get(link)=="#adobe_illustrator_pgf",
            "SVG raster, unexpected foreign content or missing Adobe edit data")
    return {"svg_text_elements":tags.count("text"),"font_embedding":"UNVERIFIED"}


def commit(root, name, work):
    # Illustrator 导出 SVG 后仍可能持有目录句柄。只原子提交独立的小型索引文件。
    tmp=root/("commit-"+uuid.uuid4().hex+".tmp")
    put(tmp,dict(folder=work.name,receipt=digest(work/"done.json")))
    tmp.rename(root/(name+".checkpoint.json"))


def phase_dir(root, name):
    ref=load(root/(name+".checkpoint.json"))
    require(re.fullmatch("attempt-"+re.escape(name)+"-[0-9a-f]{10}",ref["folder"]),
            "Bad checkpoint directory")
    path=root/ref["folder"]
    require(path.is_dir() and path.resolve()==path.absolute() and
            digest(path/"done.json")==ref["receipt"],"Missing or changed checkpoint")
    return path


def part(root, name, binding, output):
    if not (root/(name+".checkpoint.json")).exists():
        return None
    path=phase_dir(root,name)
    meta = load(path/"done.json")
    checksum = meta.pop("checksum")
    require(key(meta)==checksum and meta["binding"]==binding and meta["phase"]==name
            and meta["status"]=="PASS", "Invalid or stale checkpoint: "+name)
    if output:
        file = path/output
        require(file.resolve()==file.absolute() and file.is_file() and digest(file)==meta["sha256"],
                "Changed phase file: "+name)
    return meta


def numbers(value, n):
    xs = list(map(float,value.split(",")))
    require(len(xs)==n and all(map(math.isfinite,xs)), "Bad native metrics")
    return xs


def assess(response, action, obj, ver):
    row = response.split("|")
    require(len(row)>=3 and row[:2]==["OK",ver], "Native check: "+response[:500])
    dims = numbers(row[2],3)
    require(dims[0]>0 and dims[1]>0 and dims[2]>=0 and dims[2].is_integer(),"Invalid board")
    report = dict(dimensions=dims)
    if action=="build":
        require(len(row)==3+len(obj["records"]), "Missing anchor metrics")
        report["metrics"] = [numbers(v,7) for v in row[3:]]
    if action in ("trial","verify"):
        require(len(row)==4, "Missing test metrics")
        report["sample"] = numbers(row[3],10)
        if action=="verify":
            require(report["sample"]==obj["sample"], "Changed proof targets")
    return report


def run_native(args, audit, inputs, slots, obj, dest):
    from win32com.client import Dispatch
    ver = editor()
    audit.update(editor=ver, fonts=glyphs(obj["records"]+(obj["base"] or [])))
    proof = key(audit)
    source = args.reuse_from.resolve(strict=True) if args.reuse_from else None
    formats = ["ai","pdf"]+(["svg"] if args.try_svg else [])
    hold = Path(os.environ["LOCALAPPDATA"])/"Temp"/"nature-figure-illustrator-hold-v2.json"
    session = None
    def unchanged():
        require(all(digest(p)==h for p,h in inputs.items()), "Input drift")
    if args.resume:
        if (dest/"native-check.json").exists():
            expected={"master."+e for e in formats}
            require(set(load(dest/"native-check.json")["native_reopen"])==expected,
                    "Use the original formats for resume or --reuse-from in a fresh directory")
        require(dest.is_dir() and load(dest/"context.json")==audit,"Wrong source, editor, fonts or helper version")
    else:
        if source:
            require(source!=dest and source not in dest.parents,"Use a separate output directory")
            require(load(source/"context.json")==audit,"Reuse context differs; generate a new candidate")
        dest.mkdir(parents=True,exist_ok=False)
        put(dest/"context.json",audit)
    def call(stage_name, job, work):
        nonlocal session
        if session is None:
            if hold.exists():
                require(args.after_manual_close and hold.is_file() and not hold.is_symlink(),
                        "Previous native interruption. Wait for manual resolution; see "+str(hold))
                print("[ACKNOWLEDGED]",load(hold),flush=True)
                put(work/"resolved-hold.json",load(hold))
                hold.unlink()
            baseline=snapshot()
            print("[PREFLIGHT]",baseline,flush=True)
            put(work/"processes.json",baseline)
        put(hold,dict(run=str(dest),phase=stage_name,worker=os.getpid(),time=time.time()))
        if session is None:
            session=Dispatch("Illustrator.Application")
        require(str(session.Version)==ver["version"],"Unexpected Illustrator version")
        response=session.DoJavaScript(JSX+"("+pack(job)+");")
        require(isinstance(response,str), "No native reply")
        # 仅正常返回时解除暂停。脚本级错误仍停止本次任务。
        if response.startswith(("OK|","CLOSED ERROR")) or "Open documents; leave user session untouched" in response:
            hold.unlink()
        try:
            return assess(response,job["action"],job,ver["version"])
        except ValueError as exc:
            raise ValueError(f"{stage_name}, {work}: {exc}") from exc

    total=3*len(formats)
    num=0
    log=[]
    def phase(action, ext, src, expect, prev, **extra):
        nonlocal num
        num+=1
        title=action+"-"+ext
        binding=key([proof,title,expect,prev])
        output="result."+ext if action!="verify" else None
        if src is not None:
            require(digest(src)==expect, "Input changed before "+title)
        current=part(dest,title,binding,output)
        if current:
            log.append("resume "+title)
            print(f"[{num}/{total}] RESUME {title}",flush=True)
            return current
        old=part(source,title,binding,output) if source else None
        work=dest/("attempt-"+title+"-"+uuid.uuid4().hex[:10])
        work.mkdir()
        if old:
            print(f"[{num}/{total}] REUSE {title}",flush=True)
            if output:
                private_copy(phase_dir(source,title)/output,work/output,old["sha256"])
            data=old
            log.append("reuse "+title)
        else:
            print(f"[{num}/{total}] TEST {title}",flush=True)
            unchanged()
            inp=work/("input"+src.suffix if src else "slots.svg")
            if src:
                private_copy(src,inp,expect)
            else:
                inp.write_bytes(slots)
            require(digest(inp)==expect, "Input hash")
            job=dict(obj, **extra, input=inp.as_posix(),action=action,format=ext,
                     output=(work/output).as_posix() if output else "")
            data=call(title,job,work)
            require(digest(inp)==expect, "Private source modified")
            if output:
                data["sha256"]=digest(work/output)
                if action in ("build","export"):
                    data["structure"]=vector_check(work/output,ext)
            data.update(phase=title,status="PASS",binding=binding)
            log.append("test "+title)
        unchanged()
        put(work/"done.json",dict(data,checksum=key(data)))
        commit(dest,title,work)
        return part(dest,title,binding,output)

    ai=phase("build","ai",args.base_ai,inputs[args.base_ai] if args.base_ai else audit["slot_sha256"],None)
    obj.update(metrics=ai["metrics"],dimensions=ai["dimensions"])
    native={}
    for ext in formats:
        info=ai if ext=="ai" else phase("export",ext,phase_dir(dest,"build-ai")/"result.ai",ai["sha256"],key(ai))
        master=phase_dir(dest,"build-ai" if ext=="ai" else "export-"+ext)/("result."+ext)
        trial=phase("trial",ext,master,info["sha256"],key(info))
        verify=phase("verify",ext,phase_dir(dest,"trial-"+ext)/("result."+ext),trial["sha256"],key(trial),
                     sample=trial["sample"])
        sample=verify["sample"]
        require(digest(master)==info["sha256"],"Master changed")
        w,h,paths=info["dimensions"]
        final=dest/("master."+ext)
        if not final.exists():
            tmp=dest/("publish-"+uuid.uuid4().hex+"."+ext)
            private_copy(master,tmp,info["sha256"])
            tmp.rename(final)
        require(final.resolve()==final.absolute() and digest(final)==info["sha256"], "Published master mismatch")
        native[final.name]=dict(sha256=info["sha256"], whole_frame_edits=audit["label_count"],
            script_runs_checked=audit["script_runs"], edits_persisted=audit["label_count"],
            paths=int(paths),raster=0,placed=0,non_native=0,width_pt=w,height_pt=h,
            stroke_anchor_sample=bool(sample[0]),fill_sample=bool(sample[4]),
            graphics="SAMPLED" if sample[0] or sample[4] else ("UNVERIFIED" if paths else "NO_PATHS"),
            grouped_panels_checked=obj["panels"],panel_move_tests=obj["panels"],proof_sha256=trial["sha256"],structure=info["structure"])
    unchanged()
    require(editor()==ver and glyphs(obj["records"]+(obj["base"] or []))==audit["fonts"],
            "Editor or font drift")
    require(all(digest(dest/f)==rec["sha256"] for f,rec in native.items()),"Final hash drift")
    result=dict(audit,illustrator_version=ver["version"],native_reopen=native,
                appearance_vs_original="UNVERIFIED",source_svg_illustrator_frames="UNVERIFIED")
    del result["illustrator_frames"]
    path=dest/"native-check.json"
    if path.exists():
        require(load(path)==result,"Conflicting final receipt; use a new directory")
    else:
        tmp=dest/("receipt-"+uuid.uuid4().hex+".json")
        put(tmp,result)
        tmp.rename(path)
    put(dest/("activity-"+uuid.uuid4().hex[:10]+".json"),log)
    print(json.dumps(result,ensure_ascii=True))


def main():
    ap=argparse.ArgumentParser(description="Audit trusted local whole-label masters with isolated trial edits")
    for field in ("svg","labels","output-dir","base-ai","base-svg","base-labels"):
        ap.add_argument("--"+field,type=Path,required=not field.startswith("base-"))
    ap.add_argument("--timeout",type=int,default=180,help="Timeout for the entire native worker")
    for opt in ("try-svg","require-panels","after-manual-close"):
        ap.add_argument("--"+opt,action="store_true")
    target=ap.add_mutually_exclusive_group(required=True)
    target.add_argument("--prepare-only",action="store_true",help="Portable handoff; never invoke Illustrator")
    target.add_argument("--native",action="store_true",help="Allow native Windows Illustrator automation on private copies")
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument("--reuse-from",type=Path,help="Trusted receipt directory with matching inputs")
    mode.add_argument("--resume",action="store_true")
    args=ap.parse_args()
    require(args.native or not (args.resume or args.reuse_from or args.after_manual_close),
            "Recovery and reuse options require --native")
    require(1<=args.timeout<=900,"Use timeout 1..900 seconds")
    dest=args.output_dir.absolute()
    require(dest==dest.resolve() and HERE.parent not in (dest,*dest.parents)
            and not any(x.lower() in {"scripts","codings","src","bin"} for x in dest.parts),
            "Use a direct output directory outside the skill and code trees")
    if args.prepare_only:
        audit,inputs,_,_=prepare(args)
        require(all(digest(p)==h for p,h in inputs.items()),"Input drift")
        dest.mkdir(parents=True,exist_ok=False)
        put(dest/"handoff.json",dict(audit,native="UNVERIFIED",try_svg=args.try_svg))
        print("[HANDOFF] Structure checked; Illustrator UNVERIFIED")
        return
    require(os.name=="nt","Native testing is Windows only; use --prepare-only on servers")
    if os.environ.get("NF_NATIVE_PARENT")!=str(os.getppid()):
        env=dict(os.environ,NF_NATIVE_PARENT=str(os.getpid()))
        code=subprocess.run([sys.executable,"-B","-X","utf8",str(Path(__file__).resolve()),*sys.argv[1:]],
                            env=env,stdin=subprocess.DEVNULL,timeout=args.timeout,check=False)
        sys.exit(code.returncode)
    with exclusive():
        audit,inputs,slots,obj=prepare(args)
        run_native(args,audit,inputs,slots,obj,dest)


if __name__=="__main__":
    try:
        main()
    except Exception as ex:
        print(f"[STOP] {type(ex).__name__}: {ex}",file=sys.stderr)
        sys.exit(1)
