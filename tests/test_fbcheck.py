import io, json, os, re, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw, ImageFilter
from fbcheck import check, GREEN, YELLOW, RED
from fbcheck import checks_text as T, checks_media as M, originality as O, suggest as S, llm as L
from fbcheck.model import load_pack
from fbcheck.core import parse_srt
from fbcheck.report import to_html, to_text
from fbcheck.textnorm import normalize
from fbcheck.cli import main as cli_main

SAMPLES = Path(__file__).resolve().parents[1] / "examples" / "samples"
HAVE_FF = M.have_ffmpeg()


def ids(findings):
    return {f.id for f in findings}


class TextRules(unittest.TestCase):
    def test_normalize_variants(self):
        self.assertEqual(normalize("إِنْتَ"), normalize("انت"))
        self.assertEqual(normalize("شييييير"), "شيير")

    def test_profanity_red_arabic_with_diacritics_and_stretch(self):
        f = T.policy_text_checks("يا ابن الكلـــب")
        self.assertIn("bullying.profanity", ids(f))
        self.assertTrue(any(x.level == RED for x in f))

    def test_word_boundary_no_false_positive(self):
        self.assertEqual(ids(T.policy_text_checks("الكلبة الصغيرة جميلة")) & {"bullying.profanity"}, set())
        self.assertNotIn("bullying.profanity", ids(T.policy_text_checks("Scunthorpe classic assignment")))

    def test_engagement_bait_ar_en(self):
        self.assertIn("spam.engagement_bait", ids(T.policy_text_checks("شير علشان يوصل")))
        self.assertIn("spam.engagement_bait", ids(T.policy_text_checks("Like and share if you agree")))

    def test_threat_is_red(self):
        f = T.policy_text_checks("هقتلك لو رجعت")
        self.assertTrue(any(x.id == "violence.threat" and x.level == RED for x in f))

    def test_pii(self):
        self.assertIn("privacy.national_id", ids(T.policy_text_checks("الرقم القومي 29001011234567")))
        self.assertIn("privacy.card", ids(T.policy_text_checks("card 4111 1111 1111 1111")))
        self.assertNotIn("privacy.card", ids(T.policy_text_checks("order 1234 5678 9012 3456")))
        self.assertIn("privacy.phone", ids(T.policy_text_checks("كلمني ٠١٠١٢٣٤٥٦٧٨")))
        self.assertIn("privacy.email", ids(T.policy_text_checks("a@b.com")))

    def test_money_and_health(self):
        self.assertIn("fraud.claims", ids(T.policy_text_checks("ربح مضمون 100%")))
        self.assertIn("misinfo.health", ids(T.policy_text_checks("علاج نهائي للسكر")))

    def test_clean_text_has_no_policy_findings(self):
        self.assertEqual(T.policy_text_checks("مراتي سألتني هنتغدى إيه النهاردة"), [])


class BestPractice(unittest.TestCase):
    def test_hashtag_rules(self):
        self.assertIn("bp.hashtags_none", ids(T.best_practice_text_checks("مراتي سألتني؟")))
        self.assertIn("bp.hashtags_many", ids(T.best_practice_text_checks("مراتي سألتني؟ #a #b #c #d #e #f")))
        ok = ids(T.best_practice_text_checks("مراتي سألتني؟ #a #b"))
        self.assertFalse(ok & {"bp.hashtags_none", "bp.hashtags_many"})

    def test_required_hashtag(self):
        self.assertIn("bp.hashtag_required", ids(T.best_practice_text_checks("x? #a", "reel", ["#يوميات_زوج_مفروس"])))

    def test_length(self):
        self.assertIn("bp.caption_long", ids(T.best_practice_text_checks("؟" + "ا" * 1200 + " #a")))
        self.assertIn("bp.no_caption", ids(T.best_practice_text_checks("")))

    def test_tip_wording_neutral(self):
        for f in T.best_practice_text_checks("بتعرف اى شركه من خلال خدمتها", "feed"):
            blob = f.fix_ar + f.fix_en + f.detail_ar + f.detail_en
            self.assertNotIn("مراتي", blob)
            self.assertNotIn("الفيديو", blob)

    def test_hook(self):
        self.assertIn("bp.hook_long", ids(T.best_practice_text_checks("ا" * 200 + " #a")))
        self.assertIn("bp.hook_ok", ids(T.best_practice_text_checks("مراتي سألتني سؤال غريب #a")))


class Suggest(unittest.TestCase):
    def test_hashtags_between_1_and_5(self):
        for text in ["", "مراتي والبيت", "recipe cooking dessert", "كورة ماتش الاهلي هدف", "xyz"]:
            for total in (1, 3, 5, 9):
                tags = S.suggest_hashtags(text, "#main", total)
                self.assertTrue(1 <= len(tags) <= 5, (text, total, tags))
                self.assertEqual(tags[0], "#main")

    def test_two_tags_when_possible(self):
        self.assertGreaterEqual(len(S.suggest_hashtags("xyz", None, 4)), 2)

    def test_topic_detection(self):
        self.assertEqual(S.detect_topics("وصفة كشري مطعم")[0][0], "food")

    def test_caption_drafts_pass_own_checker(self):
        for c in S.suggest_captions("مراتي اكتشفت الفاتورة", "reel", "#يوميات_زوج_مفروس", 3):
            r = check(caption=c["text"])
            self.assertNotEqual(r.level, RED)
            self.assertFalse([f for f in r.items if f.id == "spam.engagement_bait"])

    def test_kb_not_empty(self):
        k = S.kb_stats()
        self.assertGreaterEqual(k["policy_pages"], 28)
        self.assertGreaterEqual(k["lexicon_terms"], 100)
        self.assertGreaterEqual(k["topics"], 15)


class PolicyPack(unittest.TestCase):
    def test_pack_integrity(self):
        pack = load_pack()
        self.assertEqual(pack["pinned_on"], "2026-11-27")
        for k, p in pack["policies"].items():
            self.assertTrue(p["source_url"].startswith("https://"), k)
            self.assertIn(p["coverage"], {"rules", "llm_only", "not_checkable", "partial", "heuristic", "missing"})
            self.assertTrue(p["name_ar"] and p["name_en"] and p["page_date"])

    def test_every_finding_policy_exists(self):
        pack = load_pack()["policies"]
        src = (Path(__file__).resolve().parents[1] / "fbcheck").glob("*.py")
        for f in src:
            for m in re.finditer(r'policy="(\w+)"', f.read_text(encoding="utf-8")):
                self.assertIn(m.group(1), pack, f"{f.name}: {m.group(1)}")


class Media(unittest.TestCase):
    def test_aspect_and_resolution(self):
        self.assertEqual(M.aspect_check(1080, 1350, "feed").level, GREEN)
        self.assertEqual(M.aspect_check(1920, 1080, "reel").level, YELLOW)
        self.assertEqual(M.aspect_check(1080, 1920, "reel").level, GREEN)
        self.assertEqual(M.resolution_check(400, 700, "reel").level, RED)
        self.assertEqual(M.resolution_check(1080, 1920, "reel").level, GREEN)

    def test_blur_detection(self):
        im = Image.new("RGB", (800, 800), "white")
        d = ImageDraw.Draw(im)
        for i in range(0, 800, 20):
            d.line([(i, 0), (800 - i, 800)], fill="black", width=2)
        self.assertGreater(M.laplacian_var(im), 15)
        self.assertLess(M.laplacian_var(im.filter(ImageFilter.GaussianBlur(15))), 15)

    def test_image_pipeline(self):
        r = check(str(SAMPLES / "photo_blurry_wide.jpg"), "مراتي سألتني؟ #a #b")
        self.assertIn("q.blur", ids(r.items))
        self.assertIn("q.aspect", ids(r.items))

    def test_ai_marker_detected_and_declared(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.jpg"
            Image.new("RGB", (1080, 1350), "gray").save(p)
            p.write_bytes(p.read_bytes() + b"trainedAlgorithmicMedia")
            self.assertIn("ai.metadata", ids(M.ai_label_findings(str(p), False)))
            q = Path(d) / "y.jpg"
            Image.new("RGB", (1080, 1350), "gray").save(q)
            self.assertIn("ai.undisclosed", ids(M.ai_label_findings(str(q), True, "caption")))
            self.assertIn("ai.disclosed", ids(M.ai_label_findings(str(q), True, "تم إنشاؤه بالذكاء الاصطناعي")))
            self.assertIn("ai.none", ids(M.ai_label_findings(str(q), False)))

    @unittest.skipUnless(HAVE_FF, "ffmpeg missing")
    def test_good_video_is_green(self):
        r = check(str(SAMPLES / "good_reel_subs.mp4"), (SAMPLES / "good_caption.txt").read_text(encoding="utf-8"), str(SAMPLES / "good.srt"))
        self.assertEqual(r.level, GREEN, [f.id for f in r.items if f.level != GREEN])

    @unittest.skipUnless(HAVE_FF, "ffmpeg missing")
    def test_bad_video_findings(self):
        r = check(str(SAMPLES / "bad_video.mp4"), "")
        got = ids(r.items)
        self.assertTrue({"q.res", "q.aspect", "q.quiet", "q.black_start", "q.subs", "q.fps", "q.dur_90"} <= got, got)
        self.assertEqual(r.level, RED)


class Originality(unittest.TestCase):
    def test_duplicate_detection_and_record(self):
        with tempfile.TemporaryDirectory() as d:
            h = Path(d) / "h.json"
            img = Path(d) / "a.jpg"
            im = Image.new("RGB", (400, 500), "white"); ImageDraw.Draw(im).ellipse([50, 50, 300, 400], fill="red"); im.save(img)
            r1 = check(str(img), "كابشن فريد عن الشاي #a", history=str(h), record=True)
            self.assertIn("orig.ok", ids(r1.items))
            r2 = check(str(img), "كابشن فريد عن الشاي #a", history=str(h))
            self.assertTrue({"orig.visual_dup", "orig.caption_dup"} <= ids(r2.items))

    def test_hamming_zero_for_same(self):
        im = Image.new("RGB", (64, 64), "blue")
        self.assertEqual(O.hamming(O.dhash(im), O.dhash(im)), 0)


class Transcript(unittest.TestCase):
    def test_srt_timecodes(self):
        r = check(caption="", transcript=str(SAMPLES / "risky.srt"))
        wheres = {f.where for f in r.items if f.level != GREEN and f.category == "policy"}
        self.assertIn("00:00:03-00:00:08", wheres)
        self.assertIn("00:00:08-00:00:12", wheres)

    def test_parse(self):
        self.assertEqual(len(parse_srt((SAMPLES / "good.srt").read_text(encoding="utf-8"))), 3)


class Llm(unittest.TestCase):
    def test_parse_response(self):
        out = L.parse_response('text [{"policy":"hate","level":"red","title_ar":"أ","title_en":"a","where":"00:01"},{"policy":"nonsense","level":"yellow","title_ar":"ب","title_en":"b"}] tail')
        self.assertEqual([f.policy for f in out], ["hate", "best_practice"])
        self.assertEqual(out[0].confidence, "llm")

    def test_review_mocked_http(self):
        os.environ["ANTHROPIC_API_KEY"] = "test"
        body = json.dumps({"content": [{"type": "text", "text": '[{"policy":"spam","level":"yellow","title_ar":"x","title_en":"x"}]'}]}).encode()
        class R(io.BytesIO):
            def __enter__(s): return s
            def __exit__(s, *a): pass
        seen = {}
        def opener(req, timeout=0):
            seen["url"] = req.full_url; seen["key"] = req.headers.get("X-api-key")
            return R(body)
        out = L.review("c", None, [], "claude", _opener=opener)
        self.assertEqual(seen["url"], "https://api.anthropic.com/v1/messages")
        self.assertEqual(out[0].policy, "spam")

    def test_llm_failure_does_not_break_report(self):
        os.environ.pop("ANTHROPIC_API_KEY", None)
        r = check(caption="مراتي سألتني؟ #a #b", llm="claude")
        self.assertTrue(any("Claude" in n or "LLM" in n for n in r.notes_en))


class Report(unittest.TestCase):
    def test_html_arabic_rtl(self):
        r = check(caption="شير علشان تكسب #a")
        h = to_html(r, "ar")
        self.assertIn('dir="rtl"', h)
        self.assertIn("transparency.meta.com", h)
        self.assertIn("طلب تفاعل", h)

    def test_json_contract(self):
        d = json.loads(check(caption="x").to_json())
        self.assertIn(d["overall"], ("green", "yellow", "red"))
        self.assertEqual(d["policy_pack_pinned_on"], "2026-11-27")
        self.assertIn("source_url", d["findings"][0])

    def test_cli_exit_codes(self):
        buf = io.StringIO(); old = sys.stdout; sys.stdout = buf
        try:
            self.assertEqual(cli_main(["-c", "ابن الكلب"]), 2)
            self.assertEqual(cli_main(["kb"]), 0)
        finally:
            sys.stdout = old


if __name__ == "__main__":
    unittest.main()
