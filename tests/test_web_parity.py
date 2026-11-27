"""The web page engine (docs/fbcheck.js) must give the same finding ids as the Python engine."""
import json, shutil, subprocess, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbcheck import check

CASES = [
    {"caption": "شير علشان تكسب ربح مضمون!!!! رقمي 01012345678", "ai": False, "sig": None},
    {"caption": (ROOT / "examples/samples/risky_caption.txt").read_text(encoding="utf-8"), "ai": True, "sig": None},
    {"caption": (ROOT / "examples/samples/good_caption.txt").read_text(encoding="utf-8"), "ai": False, "sig": "#يوميات_زوج_مفروس"},
    {"caption": "", "ai": False, "sig": None},
    {"caption": "Like and share if you agree!!! Guaranteed profit, you have won a free iPhone. Email me a@b.com", "ai": False, "sig": "#MyPage"},
    {"caption": "رقمي القومي 29001011234567 وكارتي 4111 1111 1111 1111 #a #b #c #d #e #f", "ai": True, "sig": None},
    {"caption": "هقتلك يا غبي لو ما بطلت 😂😂😂😂😂😂😂😂😂", "ai": False, "sig": None},
    {"caption": "ليه الراجل بيقول «حاضر» وهو مش قصده؟ اكتب رأيك #كوميديا", "ai": False, "sig": None},
    {"caption": "THIS IS AMAZING NEWS FOR EVERYONE WHO WATCHES " + "ا" * 30, "ai": False, "sig": None},
]


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Parity(unittest.TestCase):
    def test_same_finding_ids(self):
        js = ROOT / "tests" / "_parity.js"
        out = subprocess.run(["node", str(js)], input=json.dumps(CASES), capture_output=True, text=True, check=True).stdout
        web = json.loads(out)
        for case, got in zip(CASES, web):
            py = check(caption=case["caption"], ai=case["ai"], require_hashtags=[case["sig"]] if case["sig"] else [])
            want = sorted({f.id for f in py.items if not f.id.startswith("orig.") and f.id != "ai.none"})
            self.assertEqual(sorted(set(got)), want, case["caption"][:40])

    def test_data_js_is_current(self):
        before = (ROOT / "docs" / "data.js").read_text(encoding="utf-8")
        subprocess.run([sys.executable, str(ROOT / "tools" / "build_web.py")], check=True, capture_output=True)
        self.assertEqual(before, (ROOT / "docs" / "data.js").read_text(encoding="utf-8"), "run python tools/build_web.py and commit docs/data.js")


if __name__ == "__main__":
    unittest.main()
