"""Text checks: caption/script/transcript. All heuristic word and pattern rules."""
from __future__ import annotations
import json, re
from pathlib import Path
from .model import Finding, GREEN, YELLOW, RED
from .textnorm import normalize, contains_term, has_arabic

_LEX = json.loads((Path(__file__).parent / "data" / "lexicon.json").read_text(encoding="utf-8"))


def _hits(norm, group):
    out = []
    for lang in ("ar", "en"):
        for term in _LEX[group].get(lang, []):
            if contains_term(norm, term):
                out.append(term)
    return out


def _luhn(num: str) -> bool:
    d = [int(c) for c in num][::-1]
    s = sum(d[0::2]) + sum(sum(divmod(x * 2, 10)) for x in d[1::2])
    return s % 10 == 0


def policy_text_checks(text: str, where: str = "caption"):
    """Community-Standards-style checks on a piece of text."""
    out = []
    norm = normalize(text)

    def add(**kw):
        out.append(Finding(where=where, **kw))

    h = _hits(norm, "slur_red")
    if h:
        add(id="hate.slur", level=RED, category="policy", policy="hate",
            title_ar="كلمة مسيئة لفئة أو جماعة", title_en="Possible slur",
            detail_ar="لقينا كلمة ممكن تتصنف خطاب كراهية.", detail_en="A term that may count as hateful conduct.",
            fix_ar="شيل الكلمة أو اعد الصياغة من غير استهداف فئة.", fix_en="Remove it or rephrase without targeting a group.",
            evidence=", ".join(h))
    h = _hits(norm, "violence_red")
    if h:
        add(id="violence.threat", level=RED, category="policy", policy="violence",
            title_ar="تهديد أو تحريض على العنف", title_en="Possible threat or incitement",
            detail_ar="العبارة دي ممكن تتفهم تهديد حتى لو كانت هزار.", detail_en="This phrase can read as a threat, even as a joke.",
            fix_ar="لو هزار، وضّح ده بشكل واضح أو غيّر الصياغة.", fix_en="If it is a joke, make that unmistakable or rephrase.",
            evidence=", ".join(h))
    h = _hits(norm, "sexual_red")
    if h:
        add(id="nudity.sexual_term", level=RED, category="policy", policy="nudity",
            title_ar="ألفاظ جنسية صريحة", title_en="Explicit sexual terms",
            detail_ar="ممكن يتقيّد أو يتشال.", detail_en="May be restricted or removed.",
            fix_ar="استبدلها بصياغة غير صريحة.", fix_en="Use non-explicit wording.", evidence=", ".join(h))
    h = _hits(norm, "profanity_red")
    if h:
        add(id="bullying.profanity", level=RED, category="policy", policy="bullying",
            title_ar="شتائم صريحة", title_en="Strong profanity",
            detail_ar="الشتيمة الصريحة بتقلل الوصول وممكن تخلي الفيديو يتشال، خصوصا لو موجهة لشخص.",
            detail_en="Strong profanity can reduce reach and get content removed, especially aimed at a person.",
            fix_ar="استبدلها بتعبير كوميدي من غير شتيمة.", fix_en="Replace it with a clean comedic line.",
            evidence=", ".join(h))
    h = _hits(norm, "insult_yellow")
    if h:
        add(id="bullying.insult", level=YELLOW, category="policy", policy="bullying",
            title_ar="إهانة محتملة", title_en="Possible insult",
            detail_ar="لو الكلمة موجهة لشخص حقيقي ممكن تتحسب تنمر. لو لشخصية خيالية، غالبا مفيش مشكلة.",
            detail_en="If aimed at a real person it may count as bullying. For a fictional character it is usually fine.",
            fix_ar="اتأكد إنها على شخصية خيالية أو خفّف اللفظ.", fix_en="Make sure it targets a fictional character, or soften it.",
            evidence=", ".join(h))
    h = _hits(norm, "engagement_bait")
    if h:
        add(id="spam.engagement_bait", level=YELLOW, category="policy", policy="engagement_bait",
            title_ar="طلب تفاعل مباشر (Engagement bait)", title_en="Engagement bait",
            detail_ar="فيسبوك بيقلل توزيع المنشورات اللي بتطلب لايك/شير/كومنت بشكل مباشر علشان تزود التفاعل.",
            detail_en="Facebook lowers distribution of posts that ask for likes, shares or comments to boost engagement.",
            fix_ar="اسأل سؤال حقيقي يخلي الناس تتفاعل بطبيعتها بدل ما تطلب منهم.",
            fix_en="Ask a real question that invites natural replies instead of demanding a reaction.",
            evidence=", ".join(h))
    h = _hits(norm, "scam_phrases") + _hits(norm, "money_claims")
    if h:
        add(id="fraud.claims", level=YELLOW, category="policy", policy="fraud",
            title_ar="وعود ربح أو جوايز ممكن تتفهم نصب", title_en="Money or prize claims that look like a scam",
            detail_ar="وعود الربح المضمون والجوايز من غير شروط من أكتر اللي بيتعمله مراجعة.",
            detail_en="Guaranteed-profit and no-strings prize claims are heavily reviewed.",
            fix_ar="شيل الضمان والأرقام الكبيرة، واذكر الشروط والمصدر.", fix_en="Remove guarantees and big numbers; state terms and source.",
            evidence=", ".join(h))
    h = _hits(norm, "health_claims")
    if h:
        add(id="misinfo.health", level=YELLOW, category="policy", policy="misinfo",
            title_ar="ادعاء صحي قاطع", title_en="Absolute health claim",
            detail_ar="الادعاءات الصحية القاطعة أو نصايح ترك الدوا ممكن تتصنف معلومات مضللة ضارة.",
            detail_en="Absolute health claims or advice to stop medication can count as harmful misinformation.",
            fix_ar="اكتب إنه رأي أو تجربة شخصية، واذكر مصدر طبي.", fix_en="Frame it as opinion or personal experience and cite a medical source.",
            evidence=", ".join(h))

    # PII
    t = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    digits_runs = re.findall(r"(?<!\d)\d{13,19}(?!\d)", t.replace(" ", "").replace("-", ""))
    for run in digits_runs:
        if len(run) == 14 and run[0] in "23":
            add(id="privacy.national_id", level=RED, category="policy", policy="privacy",
                title_ar="شكله رقم قومي مصري", title_en="Looks like an Egyptian national ID",
                detail_ar="نشر رقم قومي بيعرّض صاحبه لخطر.", detail_en="Publishing a national ID endangers its owner.",
                fix_ar="امسح الرقم.", fix_en="Remove the number.", evidence=run[:4] + "…")
        elif 13 <= len(run) <= 19 and _luhn(run):
            add(id="privacy.card", level=RED, category="policy", policy="privacy",
                title_ar="شكله رقم بطاقة بنكية", title_en="Looks like a payment card number",
                detail_ar="مينفعش ينشر.", detail_en="Must not be published.",
                fix_ar="امسح الرقم.", fix_en="Remove the number.", evidence=run[:4] + "…")
    phones = re.findall(r"(?<!\d)(?:\+?20|0)?1[0125]\d{8}(?!\d)", t.replace(" ", "").replace("-", ""))
    if phones:
        add(id="privacy.phone", level=YELLOW, category="policy", policy="privacy",
            title_ar="رقم موبايل ظاهر", title_en="Phone number present",
            detail_ar="لو الرقم بتاعك للشغل تمام. لو رقم شخص تاني فده انتهاك خصوصية.",
            detail_en="Fine if it is your business number. A third party's number is a privacy violation.",
            fix_ar="اتأكد إن الرقم بتاعك ومسموح تنشره.", fix_en="Confirm it is yours to share.",
            evidence=phones[0][:5] + "…")
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text):
        add(id="privacy.email", level=YELLOW, category="policy", policy="privacy",
            title_ar="إيميل ظاهر", title_en="Email address present",
            detail_ar="اتأكد إنه إيميل شغلك.", detail_en="Make sure it is a business address.",
            fix_ar="امسحه لو مش بتاعك.", fix_en="Remove it if it is not yours.")
    return out


def best_practice_text_checks(caption: str, kind: str = "reel", require_hashtags=()):
    """Creator best practices. Rules of thumb, not Meta rules."""
    out = []

    def add(**kw):
        out.append(Finding(category="best_practice", policy="best_practice", where="caption", **kw))

    cap = caption.strip()
    if not cap:
        add(id="bp.no_caption", level=YELLOW, title_ar="مفيش كابشن", title_en="No caption",
            detail_ar="الكابشن بيساعد الفيسبوك يفهم المنشور ويوصله للناس المناسبة.", detail_en="A caption helps Facebook understand the post and reach the right people.",
            fix_ar="اكتب هوك في أول سطر + سطر أو اتنين.", fix_en="Write a hook in the first line plus one or two lines.")
        return out
    first = cap.splitlines()[0]
    n = len(cap)
    hashtags = re.findall(r"#[\w\u0600-\u06FF]+", cap)
    if len(first) > 125:
        add(id="bp.hook_long", level=YELLOW, title_ar="أول سطر طويل", title_en="First line is long",
            detail_ar=f"أول سطر {len(first)} حرف. الناس بتشوف أول جزء بس قبل 'شاهد المزيد'.",
            detail_en=f"The first line is {len(first)} characters. People see only the start before 'See more'.",
            fix_ar="خلي الهوك في أول 90 حرف.", fix_en="Keep the hook inside the first ~90 characters.")
    elif not _looks_like_hook(first):
        add(id="bp.hook_weak", level=YELLOW, title_ar="مفيش هوك واضح في أول سطر", title_en="No clear hook in the first line",
            detail_ar="الهوك الجيد غالبا بيبدأ بسؤال أو رقم أو موقف بيشد الانتباه. ده مجرد تلميح.",
            detail_en="A good hook often opens with a question, a number or a gripping situation. This is only a hint.",
            fix_ar="ابدأ بأول سطر يشد الانتباه: سؤال أو رقم أو لحظة محددة من موضوع المنشور.", fix_en="Open with a first line that grabs attention: a question, a number or a specific moment from your post.")
    else:
        out.append(Finding(id="bp.hook_ok", level=GREEN, category="best_practice", policy="best_practice", where="caption",
                           title_ar="الهوك موجود", title_en="Hook present"))
    if n > 1000:
        add(id="bp.caption_long", level=YELLOW, title_ar="الكابشن طويل جدا", title_en="Caption very long",
            detail_ar=f"{n} حرف.", detail_en=f"{n} characters.",
            fix_ar="اختصره لـ 100-400 حرف (قاعدة صفحتك).", fix_en="Trim to roughly 100-400 characters.")
    elif n < 20:
        add(id="bp.caption_short", level=YELLOW, title_ar="الكابشن قصير جدا", title_en="Caption very short",
            fix_ar="زوّد جملة بتوصف الفكرة.", fix_en="Add a line that describes the idea.")
    if len(hashtags) > 5:
        add(id="bp.hashtags_many", level=YELLOW, title_ar="هاشتاجات كتير", title_en="Too many hashtags",
            detail_ar=f"{len(hashtags)} هاشتاج. الكتير بيبان سبام.", detail_en=f"{len(hashtags)} hashtags can look spammy.",
            fix_ar="خلّيها من 1 لـ 5.", fix_en="Keep 1 to 5.")
    elif len(hashtags) == 0:
        add(id="bp.hashtags_none", level=YELLOW, title_ar="مفيش هاشتاجات", title_en="No hashtags",
            fix_ar="ضيف 1 لـ 5 هاشتاجات مرتبطة.", fix_en="Add 1 to 5 relevant hashtags.")
    for req in require_hashtags:
        if req not in cap:
            add(id="bp.hashtag_required", level=YELLOW, title_ar=f"ناقص الهاشتاج الثابت {req}", title_en=f"Missing signature hashtag {req}",
                fix_ar=f"ضيف {req}.", fix_en=f"Add {req}.", evidence=req)
    letters = [c for c in cap if c.isalpha() and c.isascii()]
    if len(letters) > 20 and sum(c.isupper() for c in letters) / len(letters) > 0.6:
        add(id="bp.caps", level=YELLOW, title_ar="حروف إنجليزي كلها كابيتال", title_en="Mostly ALL CAPS",
            fix_ar="استخدم كتابة عادية.", fix_en="Use normal case.")
    if re.search(r"[!！]{4,}|[?؟]{4,}", cap):
        add(id="bp.punct", level=YELLOW, title_ar="علامات تعجب/استفهام زيادة", title_en="Excess punctuation",
            fix_ar="علامة واحدة تكفي.", fix_en="One mark is enough.")
    if len(re.findall(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", cap)) > 8:
        add(id="bp.emoji", level=YELLOW, title_ar="إيموجي كتير", title_en="Many emoji",
            fix_ar="خليها أقل من 8.", fix_en="Keep it under 8.")
    if len(re.findall(r"https?://", cap)) > 1:
        add(id="bp.links", level=YELLOW, title_ar="أكتر من لينك في الكابشن", title_en="Several links in the caption",
            fix_ar="لينك واحد بس، والأفضل في أول كومنت.", fix_en="Use one link, ideally in the first comment.")
    if not re.search(r"[?؟]|ايه|إيه|رأيك|رايك|تفتكر|what|how|why|do you|would you", normalize(cap)) and \
            not re.search(r"[?؟]", cap):
        add(id="bp.no_question", level=YELLOW, title_ar="مفيش سؤال يفتح نقاش", title_en="No discussion question",
            detail_ar="سؤال حقيقي ممكن يزود الكومنتات الطبيعية (من غير طلب مباشر). اختياري.",
            detail_en="A genuine question can raise organic comments (without begging for them). Optional.",
            fix_ar="لو مناسب، ختّم بسؤال مرتبط بموضوع المنشور.", fix_en="If it fits, end with a question related to the topic of the post.")
    return out


_HOOK_WORDS = re.compile(r"^(?:\S*[?؟]|.*[?؟]$)|\d|مراتي|جوزي|لما|امبارح|اخر مرة|تخيل|هل|ليه|ازاي|اكتشفت|مش هتصدق|what|why|how|when|imagine|never|you")


def _looks_like_hook(first_line: str) -> bool:
    return bool(_HOOK_WORDS.search(normalize(first_line)))
