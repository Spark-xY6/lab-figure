"""独立标签清单，含合法短标签与错误拆分的回归检查。"""
import unittest
import xml.etree.ElementTree as ET
import label_integrity as guard

A = '<text id="axis" x="20" y="32">log<tspan font-size="8.5" baseline-shift="-2px">10</tspan>(value)</text>'
B = '<text id="power">m<tspan font-size="8.5" baseline-shift="4">6</tspan>A</text>'
C = '<text id="p"><tspan font-style="italic">P</tspan> = 0.023</text>'
DATA = {"binding": "id", "labels": [
    {"id": "axis", "runs": [{"text": "log"}, {"text": "10", "script": "sub"}, {"text": "(value)"}]},
    {"id": "power", "runs": [{"text": "m"}, {"text": "6", "script": "super"}, {"text": "A"}]},
    {"id": "p", "runs": [{"text": "P", "face": "italic"}, {"text": " = 0.023"}]}]}


def check(body, data=DATA):
    return guard.scan(ET.fromstring('<svg xmlns="http://www.w3.org/2000/svg">'
                                    '<g font-family="Arial" font-size="12">' + body + '</g></svg>'), data)


class LabelTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual([r["text"] for r in check(C + A + B)], ["P = 0.023", "log10(value)", "m6A"])

    def test_independent_singles_and_repeats(self):
        labels = [{"id": "x" + str(i), "runs": [{"text": v}]} for i, v in enumerate("aXX10*")]
        self.assertEqual(len(check("".join(f"<text>{s}</text>" for s in "aXX10*"), {"labels": labels})), 6)

    def test_splits(self):
        for body in ("".join(f"<text>{c}</text>" for c in "Other"),
                     "<text>"+"".join(f"<tspan>{c}</tspan>" for c in "Other")+"</text>",
                     '<text x="1 2 3 4 5">Other</text>', '<text rotate="0,0,0,0,0">Other</text>',
                     '<text style="letter-spacing:0">Other</text>', '<text textLength="1">Other</text>',
                     '<text visibility="hidden">Other</text>', '<text>Othe</text>', '<path d="M0 0"/>'):
            with self.subTest(body=body), self.assertRaises(ValueError):
                check(body, {"labels": [{"id": "one", "runs": [{"text": "Other"}]}]})

    def test_script_and_style(self):
        for body in (A.replace("-2px", "0"), A.replace("-2px", "2"), A.replace('x="20"', 'x="20,30"'),
                     A.replace('8.5', '0'), A.replace('8.5', '-3'),
                     A.replace("10", '1</tspan><tspan baseline-shift="-2px">0'),
                     A.replace("<tspan ", '<tspan x="20" '), A.replace("log", "lo</text><text>g"),
                     A.replace("10", "1"), A.replace('id="axis"', 'id="p"')):
            with self.subTest(body=body), self.assertRaises(ValueError):
                check(body + B + C)
        for bad in (C.replace('font-style="italic"', ''), C.replace(" = ", "= ")):
            with self.assertRaises(ValueError):
                check(A + B + bad)

    def test_bad_inventory(self):
        for data in ({"labels": []}, {"labels": DATA["labels"] * 2},
                     {"labels": [{"id": "x", "runs": [{"text": "A"}, {"text": "B"}]}]}):
            with self.assertRaises(ValueError):
                check(A+B+C, data)


if __name__ == "__main__":
    unittest.main()
