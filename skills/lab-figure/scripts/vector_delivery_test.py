"""Portable smoke and rejection checks. Never starts an editor."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import illustrator_labels as tool


def inputs(stem):
    root=tool.HERE.parent/"assets"
    return SimpleNamespace(svg=root/(stem+".svg"),labels=root/(stem+".labels.json"),
                           require_panels=False,base_ai=None,base_svg=None,base_labels=None)


class Checks(unittest.TestCase):
    def test_fixtures(self):
        for name,n,s,p in (("whole-label",14,8,0),("vector-panels",5,2,2)):
            a=inputs(name)
            meta,_,_,obj=tool.prepare(a)
            self.assertEqual((meta["label_count"],meta["script_runs"],meta["panel_count"]),(n,s,p))
            self.assertTrue(all(r["text"]!=r["test"] for r in obj["records"]))
            self.assertEqual(sum(len(r["digits"]) for r in obj["records"]),s)
            self.assertTrue(all(len(r["finalText"])==len(r["text"]) for r in obj["records"]))

    def test_source_reject(self):
        a=inputs("vector-panels")
        with tempfile.TemporaryDirectory() as path:
            content=a.svg.read_text(encoding="utf-8")
            a.svg=Path(path)/"bad.svg"
            for bad in (content.replace('Data_B','Data_C'),content.replace("</svg>",'<image width="2"/></svg>'),
                        content.replace("Panel_A","Other"),content.replace("0.04","0.01"),
                        content.replace("Labels_A","Labels_B")):
                a.svg.write_text(bad,encoding="utf-8")
                with self.assertRaises(ValueError):
                    tool.prepare(a)

    def test_locked_source(self):
        a=inputs("vector-panels")
        with tempfile.TemporaryDirectory() as path:
            root=Path(path)
            a.base_svg,a.base_labels,a.base_ai=a.svg,a.labels,root/"prior.ai"
            a.base_ai.write_bytes(b"fixture")
            a.svg,a.labels=root/"candidate.svg",root/"candidate.labels.json"
            for src,out in ((a.base_svg,a.svg),(a.base_labels,a.labels)):
                out.write_text(src.read_text(encoding="utf-8").replace("0.04","0.05"),encoding="utf-8")
            self.assertEqual(tool.prepare(a)[0]["changed_ids"],["test"])
            a.svg.write_text(a.svg.read_text(encoding="utf-8").replace('cx="54"','cx="53"'),encoding="utf-8")
            with self.assertRaises(ValueError):
                tool.prepare(a)

    def test_label_only_rejects_alignment_drift(self):
        a=inputs("vector-panels")
        with tempfile.TemporaryDirectory() as path:
            root=Path(path)
            a.base_ai=root/"prior.ai"
            a.base_ai.write_bytes(b"fixture")
            a.base_labels=a.labels
            a.base_svg,a.svg=root/"original.svg",root/"candidate.svg"
            source=(a.labels.parent/"vector-panels.svg").read_text(encoding="utf-8")
            for file,anchor in ((a.base_svg,"start"),(a.svg,"end")):
                file.write_text(source.replace('id="x"',f'id="x" text-anchor="{anchor}"'),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"alignment"):
                tool.prepare(a)

    def test_label_only_requires_stable_ids(self):
        a=inputs("vector-panels")
        with tempfile.TemporaryDirectory() as path:
            root=Path(path)
            a.base_svg,a.base_labels,a.base_ai=a.svg,a.labels,root/"prior.ai"
            a.base_ai.write_bytes(b"fixture")
            a.labels=root/"by-order.json"
            a.labels.write_text(a.base_labels.read_text(encoding="utf-8").replace('"binding":"id"','"binding":"order"'),
                                encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"stable label IDs"):
                tool.prepare(a)

    def test_invalidation(self):
        with tempfile.TemporaryDirectory() as path:
            root=Path(path)
            title="trial-ai"
            stage=root/"attempt-trial-ai-0123456789"
            stage.mkdir()
            copy=stage/"result.ai"
            copy.write_bytes(b"test")
            data=dict(phase=title,status="PASS",binding="id",sha256=tool.digest(copy))
            tool.put(stage/"done.json",dict(data,checksum=tool.key(data)))
            self.assertIsNone(tool.part(root,title,"id",copy.name))
            tool.commit(root,title,stage)
            self.assertEqual(tool.part(root,title,"id",copy.name),data)
            with self.assertRaises(ValueError):
                tool.part(root,title,"different",copy.name)
            copy.write_bytes(b"drift")
            with self.assertRaises(ValueError):
                tool.part(root,title,"id",copy.name)
            self.assertIsNone(tool.part(root,"verify-ai","id",None))

    def test_pgf(self):
        with tempfile.TemporaryDirectory() as path:
            f=Path(path)/"trial.svg"
            raw=('<svg xmlns="http://www.w3.org/2000/svg" xmlns:i="http://ns.adobe.com/AdobeIllustrator/10.0/" '
                 'xmlns:xlink="http://www.w3.org/1999/xlink"><foreignObject '
                 'requiredExtensions="http://ns.adobe.com/AdobeIllustrator/10.0/">'
                 '<i:aipgfRef xlink:href="#adobe_illustrator_pgf"/></foreignObject>'
                 '<text>x</text><i:aipgf id="adobe_illustrator_pgf">sample</i:aipgf></svg>')
            f.write_text(raw,encoding="utf-8")
            self.assertEqual(tool.vector_check(f,"svg")["svg_text_elements"],1)
            for bad in (raw.replace("#adobe_","#other_"),raw.replace("</svg>","<image/></svg>"),
                        raw.replace("</svg>","<foreignObject/></svg>")):
                f.write_text(bad,encoding="utf-8")
                with self.assertRaises(ValueError):
                    tool.vector_check(f,"svg")

    def test_graphics_response(self):
        sample=tool.assess("OK|30.1.0|300,105,9|1,1.5,9,5,1,3,10,71,166,0",
                           "trial",{},"30.1.0")["sample"]
        self.assertEqual((sample[0],sample[4]),(1,1))
        with self.assertRaises(ValueError):
            tool.assess("OK|30.1.0|300,105,9|1,1.5,9,5,0,3,10,71,166,0",
                        "verify",{"sample":sample},"30.1.0")

    def test_bad_editor_response(self):
        for reply in ("ERROR","OK|99.0|2,5,3","OK|30.1.0|1,2,nan","OK|30.1.0|2,5,3"):
            with self.assertRaises(ValueError):
                tool.assess(reply,"trial",{},"30.1.0")


if __name__=="__main__":
    unittest.main()
