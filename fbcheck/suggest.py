"""Writing help: topic detection, hashtags (1-5), hooks, caption drafts. Authored templates, no network."""
from __future__ import annotations
import json, re
from pathlib import Path
from .textnorm import normalize, has_arabic
from .model import RED

_D = Path(__file__).parent / "data"
def _j(n): return json.loads((_D / n).read_text(encoding="utf-8"))
TOPICS = _j("topics.json")["topics"]
HOOKS = _j("hooks.json")
CAPS = _j("caption_patterns.json")

MAX_TAGS, MIN_TAGS = 5, 1


def detect_topics(text: str, top=3):
    norm = normalize(text)
    scores = []
    for k, v in TOPICS.items():
        s = 0
        for kw in v["keywords_ar"] + v["keywords_en"]:
            if normalize(kw) in norm:
                s += 1
        if s:
            scores.append((k, s))
    return sorted(scores, key=lambda x: -x[1])[:top]


def _clean_tag(t):
    t = t.strip()
    if not t.startswith("#"):
        t = "#" + t
    return re.sub(r"\s+", "_", t)


def suggest_hashtags(text="", main=None, total=4, lang=None):
    """Main/signature hashtag first, then topic-matched tags. Always between MIN_TAGS and MAX_TAGS."""
    total = max(MIN_TAGS, min(MAX_TAGS, total))
    lang = lang or ("ar" if has_arabic(text) else "en")
    out = []
    if main:
        out.append(_clean_tag(main))
    for topic, _s in detect_topics(text):
        pool = TOPICS[topic]["hashtags_" + lang] + TOPICS[topic]["hashtags_" + ("en" if lang == "ar" else "ar")][:1]
        for t in pool:
            if t not in out and len(out) < total:
                out.append(t)
    if len(out) < min(2, total):
        for t in (["#مصر", "#ترند"] if lang == "ar" else ["#egypt", "#trending"]):
            if t not in out and len(out) < 2:
                out.append(t)
    return out[:total]


def suggest_hooks(text="", n=5):
    lang_x = text.strip()[:40] or "الموضوع"
    topics = detect_topics(text)
    pool = []
    for t, _ in topics[:1]:
        pool += TOPICS[t]["hooks"]
    for h in HOOKS["generic"]:
        pool.append({"ar": h["ar"].replace("{x}", lang_x), "en": h["en"].replace("{x}", lang_x)})
    return pool[:n]


def first_seconds(n=4):
    return HOOKS["first_seconds_video"][:n]


def suggest_captions(idea, placement="reel", main=None, n=3, lang=None):
    from .checks_text import policy_text_checks
    lang = lang or ("ar" if has_arabic(idea) else "en")
    hooks = suggest_hooks(idea, 6)
    qs = CAPS["questions"]
    tags = " ".join(suggest_hashtags(idea, main, 3, lang))
    out = []
    for i, pat in enumerate(CAPS["patterns"]):
        if len(out) >= n:
            break
        h = hooks[i % len(hooks)][lang]
        txt = pat[lang].format(hook=h, idea=idea.strip(), question=qs[i % len(qs)][lang], tags=tags)
        if any(f.level == RED for f in policy_text_checks(txt)):
            continue
        out.append({"pattern": pat["name_" + lang], "text": txt, "chars": len(txt)})
    return out


def length_guide(placement="reel"):
    return CAPS["length_guide"][placement]


def all_suggestions(text="", main=None, placement="reel"):
    lang = "ar" if has_arabic(text) or not text else "en"
    return {
        "topics": [t for t, _ in detect_topics(text)],
        "hashtags": suggest_hashtags(text, main, 4, lang),
        "hooks": suggest_hooks(text, 4),
        "first_seconds": first_seconds(3) if placement != "feed" else [],
        "caption_length": length_guide(placement),
    }


def kb_stats():
    pack = _j("policy_pack_2026-11-27.json")["policies"]
    lex = _j("lexicon.json")
    lex_terms = sum(len(v.get(l, [])) for v in lex.values() for l in ("ar", "en"))
    from collections import Counter
    cov = Counter(p.get("coverage") for p in pack.values())
    return {
        "policy_pages": len(pack), "coverage": dict(cov),
        "lexicon_groups": len(lex), "lexicon_terms": lex_terms,
        "topics": len(TOPICS), "topic_keywords": sum(len(v["keywords_ar"]) + len(v["keywords_en"]) for v in TOPICS.values()),
        "hashtags": sum(len(v["hashtags_ar"]) + len(v["hashtags_en"]) for v in TOPICS.values()),
        "hook_templates": len(HOOKS["generic"]) + len(HOOKS["first_seconds_video"]) + sum(len(v["hooks"]) for v in TOPICS.values()),
        "caption_patterns": len(CAPS["patterns"]), "best_practices": len(_j("best_practices.json")["entries"]),
    }
