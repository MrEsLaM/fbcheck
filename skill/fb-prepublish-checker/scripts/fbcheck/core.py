from __future__ import annotations
import re
from pathlib import Path
from .model import Report, Finding, GREEN, YELLOW, RED
from . import checks_text as T, checks_media as M, originality as O

_TS = r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})"


def parse_srt(text: str):
    cues = []
    for block in re.split(r"\n\s*\n", text.strip().replace("\r", "")):
        lines = [l for l in block.split("\n") if l.strip()]
        m = None
        for i, l in enumerate(lines):
            m = re.match(_TS + r"\s*-->\s*" + _TS, l.strip())
            if m:
                body = " ".join(lines[i + 1:])
                s = m.group(1) + ":" + m.group(2) + ":" + m.group(3)
                e = m.group(5) + ":" + m.group(6) + ":" + m.group(7)
                cues.append((s, e, body))
                break
    return cues


def _dedupe(items):
    seen, out = set(), []
    for f in items:
        k = (f.id, f.where, f.evidence)
        if k in seen:
            continue
        seen.add(k)
        out.append(f)
    return out


def check(media=None, caption="", transcript=None, placement=None, ai=False, history=None,
          require_hashtags=(), llm=None, record=False, name=None) -> Report:
    """Run all checks. media: path to image/video or None. transcript: path/str (.srt or plain)."""
    rep = Report()
    items = []
    kind = M.media_kind(media) if media else None
    if placement is None:
        placement = "reel" if kind == "video" else "feed"
    rep.inputs = {"media": str(media) if media else None, "media_kind": kind, "placement": placement,
                  "caption_chars": len(caption), "transcript": bool(transcript), "declared_ai": bool(ai)}

    items += T.policy_text_checks(caption, "caption") if caption else []
    items += T.best_practice_text_checks(caption, placement, require_hashtags)

    if transcript:
        tp = Path(str(transcript)) if len(str(transcript)) < 400 and Path(str(transcript)).exists() else None
        ttext = tp.read_text(encoding="utf-8") if tp else str(transcript)
        cues = parse_srt(ttext) if "-->" in ttext else []
        if cues:
            for s, e, body in cues:
                items += T.policy_text_checks(body, f"{s}-{e}")
        else:
            items += T.policy_text_checks(ttext, "transcript")

    hashes, frames = [], []
    if media:
        p = Path(media)
        if not p.exists():
            raise FileNotFoundError(media)
        from PIL import Image
        if kind == "image":
            f, meta = M.image_findings(p, placement)
            items += f
            rep.inputs["media_meta"] = meta
            with Image.open(p) as im:
                hashes.append(O.dhash(im))
        elif kind == "video":
            if not M.have_ffmpeg():
                rep.notes_en.append("ffmpeg/ffprobe not found: video checks skipped.")
                rep.notes_ar.append("ffmpeg مش متنصّب: فحوصات الفيديو اتخطّت.")
            else:
                f, meta, frames = M.video_findings(p, placement)
                items += f
                rep.inputs["media_meta"] = meta
                for _t, fp in frames:
                    with Image.open(fp) as im:
                        hashes.append(O.dhash(im))
        else:
            rep.notes_en.append(f"Unknown media type: {p.suffix}")
            rep.notes_ar.append(f"نوع ملف غير معروف: {p.suffix}")
        items += M.ai_label_findings(str(p), ai, caption)
    else:
        items += M.ai_label_findings(None, ai, caption) if ai else []

    hist = O.load_history(history) if history else {"items": []}
    if media or caption:
        items += O.compare(hashes, caption, hist)
    if history and record:
        hist["items"].append({"name": name or (Path(media).name if media else "post"), "hashes": hashes, "caption": caption})
        O.save_history(history, hist)

    if llm:
        try:
            from . import llm as L
            items += L.review(caption, transcript, [fp for _, fp in frames] or ([Path(media)] if kind == "image" else []), llm)
        except Exception as e:  # never fail the whole report
            rep.notes_en.append(f"LLM review failed: {e}")
            rep.notes_ar.append("مراجعة Claude فشلت، التقرير ده من الفحوصات المحلية بس.")

    rep.items = _dedupe(items)
    from . import suggest as S
    if any(f.id in ("bp.hook_weak", "bp.hashtags_none", "bp.no_caption", "bp.hook_long") for f in rep.items) or not caption:
        rep.suggestions = S.all_suggestions(caption, (list(require_hashtags) or [None])[0], placement)
    rep.notes_en.append("Advisory estimate based on published policy text and heuristics. Facebook's real decision uses systems and account history we cannot see.")
    rep.notes_ar.append("تقدير مبدئي مبني على السياسات المنشورة وقواعد تقريبية. قرار فيسبوك الفعلي بيعتمد على أنظمة وتاريخ حسابك ومنقدرش نشوفهم.")
    return rep
