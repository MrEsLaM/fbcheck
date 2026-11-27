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


@unittest.skipUnless(shutil.which("node"), "node not installed")
class WebBehavior(unittest.TestCase):
    def _run(self, code):
        return subprocess.run(["node", "-e", "const E=require('./docs/fbcheck.js');" + code], cwd=ROOT, capture_output=True, text=True, check=True).stdout

    def test_no_generic_suggestions_for_unmatched_topic(self):
        out = self._run("const r=E.check('اشتريت من المتجر ده وفضل يتأخر ٣ اسابيع ومحدش بيرد عليا',{});console.log(JSON.stringify(r.suggestions))")
        self.assertEqual(out.strip(), "null")

    def test_topic_hashtags_only_when_matched(self):
        out = self._run("const r=E.check('وصفة كشري مطعم',{signature:'#مطبخي'});console.log(JSON.stringify(r.suggestions))")
        d = json.loads(out)
        self.assertEqual(d["topic"], "food")
        self.assertTrue(1 <= len(d["hashtags"]) <= 5 and d["hashtags"][0] == "#مطبخي")

    def test_prompt_contains_caption_and_findings_both_langs(self):
        for lang, marker in (("ar", "نتيجة فحص تلقائي"), ("en", "automatic check")):
            out = self._run(f"const c='شير علشان تكسب';const r=E.check(c,{{}});console.log(E.buildPrompt(c,{{}},r,'{lang}'))")
            self.assertIn("شير علشان تكسب", out)
            self.assertIn(marker, out)
            self.assertIn("Engagement bait" if lang == "en" else "طلب تفاعل", out)


    def test_tip_wording_is_neutral(self):
        out = self._run("const r=E.check('بتعرف اى شركه من خلال خدمتها',{placement:'feed'});console.log(JSON.stringify(r.items.filter(f=>f.category==='best_practice')))")
        tips = json.loads(out)
        text = " ".join(t["fix_ar"] + t["fix_en"] + t["detail_ar"] + t["detail_en"] for t in tips)
        self.assertNotIn("مراتي", text)
        self.assertNotIn("الفيديو", text)
        self.assertNotIn("video", text.lower())

    def test_prompt_separates_findings_from_weak_hints(self):
        for lang, f_head, h_head in (("ar", "نتيجة فحص تلقائي بسيط للسياسات", "تلميحات ضعيفة"), ("en", "automatic policy check", "Weak hints")):
            out = self._run(f"const c='شير علشان تكسب';const r=E.check(c,{{placement:'feed'}});console.log(E.buildPrompt(c,{{placement:'feed'}},r,'{lang}'))")
            i_f, i_h = out.index(f_head), out.index(h_head)
            self.assertLess(i_f, i_h)
            policy_part, hint_part = out[i_f:i_h], out[i_h:]
            self.assertIn("Engagement bait" if lang == "en" else "طلب تفاعل", policy_part)
            self.assertNotIn("[انتبه]" if lang == "ar" else "[CAUTION]", hint_part.split("المطلوب" if lang == "ar" else "What I need")[0])
            self.assertIn("هاشتاجات" if lang == "ar" else "hashtags", hint_part)
