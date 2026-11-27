from __future__ import annotations
import argparse, sys
from pathlib import Path
from . import check, __version__
from .report import to_text, to_html, render_png


def _sub(argv):
    import json
    from . import suggest as S
    from .model import load_pack
    cmd = argv[0]
    if cmd == "kb":
        print(json.dumps(S.kb_stats(), ensure_ascii=False, indent=2)); return 0
    if cmd == "coverage":
        pack = load_pack()["policies"]
        for k, p in pack.items():
            print(f"{p['coverage']:<14} {p['name_en']:<58} {p['page_date']:<18} {p['source_url']}")
        return 0
    ap = argparse.ArgumentParser(prog="fbcheck suggest")
    ap.add_argument("--idea", required=True); ap.add_argument("--main-hashtag"); ap.add_argument("--placement", choices=["feed","reel","story"], default="reel")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv[1:])
    lang = "ar" if S.has_arabic(a.idea) else "en"
    res = {"topics": [t for t,_ in S.detect_topics(a.idea)], "hashtags": S.suggest_hashtags(a.idea, a.main_hashtag, 4, lang),
           "hooks": S.suggest_hooks(a.idea, 5), "first_seconds": S.first_seconds(4) if a.placement != "feed" else [],
           "captions": S.suggest_captions(a.idea, a.placement, a.main_hashtag, 3, lang), "caption_length": S.length_guide(a.placement)}
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2)); return 0
    print("topics:", ", ".join(res["topics"]) or "-"); print("hashtags (1-5):", " ".join(res["hashtags"]))
    print("\nhooks:"); [print(" -", h[lang]) for h in res["hooks"]]
    if res["first_seconds"]:
        print("\nfirst seconds:"); [print(f" - [{h['seconds']}s]", h[lang]) for h in res["first_seconds"]]
    print("\ncaption drafts:")
    for c in res["captions"]:
        print(f"--- {c['pattern']} ({c['chars']} chars)\n{c['text']}")
    g = res["caption_length"]; print(f"\nlength: ideal {g['ideal_chars'][0]}-{g['ideal_chars'][1]} chars, {g['why_'+lang]}")
    return 0


def _utf8():
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv=None):
    _utf8()
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("suggest", "kb", "coverage"):
        return _sub(argv)
    ap = argparse.ArgumentParser(prog="fbcheck", description="Pre-publish risk checker for Facebook content (advisory).")
    ap.add_argument("media", nargs="?", help="image or video file")
    ap.add_argument("--caption", "-c", default="", help="caption text, or @file.txt")
    ap.add_argument("--transcript", "-t", help="transcript: .srt or .txt file")
    ap.add_argument("--placement", choices=["feed", "reel", "story"], help="default: reel for video, feed for image")
    ap.add_argument("--ai", action="store_true", help="the content used AI generation")
    ap.add_argument("--history", help="history JSON for originality checks")
    ap.add_argument("--record", action="store_true", help="add this post to the history file")
    ap.add_argument("--require-hashtag", action="append", default=[], help="signature hashtag that must appear")
    ap.add_argument("--llm", choices=["claude"], help="optional: add a Claude review (sends text/frames to Anthropic)")
    ap.add_argument("--lang", choices=["ar", "en"], default="ar")
    ap.add_argument("--out", "-o", help="output folder for report.json/html/png")
    ap.add_argument("--png", action="store_true", help="also render report.png (needs Chrome)")
    ap.add_argument("--json", action="store_true", help="print JSON to stdout")
    ap.add_argument("--open", action="store_true", help="open the HTML report in your browser (needs --out)")
    ap.add_argument("--version", action="version", version=__version__)
    a = ap.parse_args(argv)
    if not a.media and not a.caption:
        ap.error("give a media file and/or --caption")
    cap = Path(a.caption[1:]).read_text(encoding="utf-8") if a.caption.startswith("@") else a.caption
    rep = check(a.media, cap, a.transcript, a.placement, a.ai, a.history, a.require_hashtag, a.llm, a.record)
    if a.json:
        print(rep.to_json())
    else:
        print(to_text(rep, a.lang))
    if a.out:
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        (out / "report.json").write_text(rep.to_json(), encoding="utf-8")
        (out / "report.ar.html").write_text(to_html(rep, "ar"), encoding="utf-8")
        (out / "report.en.html").write_text(to_html(rep, "en"), encoding="utf-8")
        if a.open:
            import webbrowser
            webbrowser.open((out / f"report.{a.lang}.html").resolve().as_uri())
        if a.png:
            render_png(out / f"report.{a.lang}.html", out / f"report.{a.lang}.png")
    return {"green": 0, "yellow": 1, "red": 2}[rep.level]


if __name__ == "__main__":
    sys.exit(main())
