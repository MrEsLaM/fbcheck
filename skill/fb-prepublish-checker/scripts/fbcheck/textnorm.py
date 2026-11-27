import re
_TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_AR_DIG = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize(s: str) -> str:
    """Lowercase, strip diacritics/tatweel, unify Arabic letter variants, collapse repeats."""
    s = s.translate(_AR_DIG)
    s = _TASHKEEL.sub("", s)
    s = (s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي")
           .replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي"))
    s = s.lower()
    s = re.sub(r"(.)\1{2,}", r"\1\1", s)      # sooooo -> soo
    return s


def has_arabic(s: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF]", s))


def contains_term(norm_text: str, term: str) -> bool:
    t = normalize(term)
    # word-ish boundary: not surrounded by letters/digits
    return re.search(r"(?<![\w\u0600-\u06FF])" + re.escape(t) + r"(?![\w\u0600-\u06FF])", norm_text) is not None
