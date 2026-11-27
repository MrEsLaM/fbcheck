"""Originality: perceptual hashes (dHash) compared against your own history file, plus caption similarity.
This finds reposts of YOUR OWN past content and near-duplicates you provide. It cannot see Meta's global index."""
from __future__ import annotations
import json, re
from pathlib import Path
from .model import Finding, GREEN, YELLOW, RED
from .textnorm import normalize


def dhash(img, size=8):
    g = img.convert("L").resize((size + 1, size))
    px = list(g.tobytes())
    bits = 0
    for r in range(size):
        for c in range(size):
            bits = (bits << 1) | (1 if px[r * (size + 1) + c] > px[r * (size + 1) + c + 1] else 0)
    return bits


def hamming(a, b):
    return bin(a ^ b).count("1")


def _tokens(s):
    return set(re.findall(r"[\w\u0600-\u06FF]+", normalize(s)))


def jaccard(a, b):
    ta, tb = _tokens(a), _tokens(b)
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def load_history(path):
    p = Path(path) if path else None
    if p and p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"items": []}


def save_history(path, hist):
    Path(path).write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")


def compare(hashes, caption, hist, name="this post"):
    """hashes: list of ints. Returns findings."""
    out = []
    best = None
    for it in hist.get("items", []):
        for h in hashes:
            for h2 in it.get("hashes", []):
                d = hamming(h, h2)
                if best is None or d < best[0]:
                    best = (d, it)
    cap_best = None
    if caption:
        for it in hist.get("items", []):
            j = jaccard(caption, it.get("caption", ""))
            if cap_best is None or j > cap_best[0]:
                cap_best = (j, it)
    flagged = False
    if best and best[0] <= 6:
        flagged = True
        out.append(Finding(id="orig.visual_dup", level=YELLOW, category="originality", policy="originality", confidence="measured",
                           title_ar="الصورة/الفيديو شبه محتوى نشرته قبل كده", title_en="Visually near-identical to something you posted before",
                           detail_ar=f"قريب جدا من '{best[1].get('name')}' (فرق {best[0]}/64). فيسبوك بيقلل الوصول والربح للمحتوى المعاد.",
                           detail_en=f"Very close to '{best[1].get('name')}' (distance {best[0]}/64). Facebook limits reach and monetization for repeated content.",
                           fix_ar="غيّر المحتوى بشكل حقيقي أو أضف زاوية جديدة بدل إعادة النشر.", fix_en="Change it meaningfully or add a new angle instead of reposting.",
                           where="media", evidence=f"hamming={best[0]}"))
    if cap_best and cap_best[0] >= 0.7:
        flagged = True
        out.append(Finding(id="orig.caption_dup", level=YELLOW, category="originality", policy="originality", confidence="measured",
                           title_ar="الكابشن شبه كابشن قديم", title_en="Caption nearly matches an older one",
                           detail_ar=f"تشابه {cap_best[0]*100:.0f}% مع '{cap_best[1].get('name')}'.", detail_en=f"{cap_best[0]*100:.0f}% overlap with '{cap_best[1].get('name')}'.",
                           fix_ar="اكتب كابشن جديد.", fix_en="Write a fresh caption.", where="caption", evidence=f"jaccard={cap_best[0]:.2f}"))
    if not flagged:
        out.append(Finding(id="orig.ok", level=GREEN, category="originality", policy="originality", confidence="measured",
                           title_ar="مفيش تطابق مع تاريخك المسجّل", title_en="No match against your recorded history",
                           detail_ar=f"قارنّا مع {len(hist.get('items', []))} عنصر. ده مش بيشوف محتوى الناس التانيين.",
                           detail_en=f"Compared with {len(hist.get('items', []))} items. It cannot see other people's content."))
    return out
