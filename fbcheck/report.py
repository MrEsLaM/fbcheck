from __future__ import annotations
import html, shutil, subprocess, tempfile
from pathlib import Path
from .model import Report, RED, YELLOW, GREEN, load_pack

LABEL = {
    "ar": {RED: "خطر", YELLOW: "انتبه", GREEN: "سليم"},
    "en": {RED: "Risk", YELLOW: "Caution", GREEN: "OK"},
}
OVERALL = {
    "ar": {RED: "مش جاهز للنشر: في مخاطر عالية", YELLOW: "تقريبا جاهز: في ملاحظات تتعدّل", GREEN: "جاهز للنشر من ناحية الفحوصات دي"},
    "en": {RED: "Not ready: high-risk items found", YELLOW: "Almost ready: fix the notes", GREEN: "Ready as far as these checks go"},
}
COLOR = {RED: "#e5484d", YELLOW: "#f5a623", GREEN: "#30a46c"}
CAT = {"policy": ("سياسات فيسبوك", "Facebook policies"), "originality": ("الأصالة", "Originality"),
       "ai_label": ("الذكاء الاصطناعي", "AI label"), "best_practice": ("أفضل الممارسات", "Best practices"),
       "quality": ("الجودة الفنية", "Technical quality")}


def _t(f, field, lang):
    return getattr(f, f"{field}_{lang}")


def to_text(rep: Report, lang="en") -> str:
    pack = load_pack()
    lines = [f"[{rep.level.upper()}] {OVERALL[lang][rep.level]}",
             "  " + "  ".join(f"{LABEL[lang][l]}: {n}" for l, n in rep.counts().items())]
    for f in sorted(rep.items, key=lambda f: {RED: 0, YELLOW: 1, GREEN: 2}[f.level]):
        mark = {RED: "RED   ", YELLOW: "YELLOW", GREEN: "GREEN "}[f.level]
        lines.append(f"{mark} {_t(f,'title',lang)}" + (f"  ({f.where})" if f.where else ""))
        if f.level != GREEN:
            if _t(f, "detail", lang):
                lines.append(f"       {_t(f,'detail',lang)}")
            if _t(f, "fix", lang):
                lines.append(f"       -> {_t(f,'fix',lang)}")
            lines.append(f"       {pack['policies'][f.policy]['source_url']}")
    for n in (rep.notes_ar if lang == "ar" else rep.notes_en):
        lines.append("* " + n)
    return "\n".join(lines)


def to_html(rep: Report, lang="ar", title=None) -> str:
    pack = load_pack()
    rtl = lang == "ar"
    c = rep.level
    counts = rep.counts()
    def card(f):
        p = pack["policies"][f.policy]
        name = p["name_ar" if rtl else "name_en"]
        d = html.escape(_t(f, "detail", lang))
        fx = html.escape(_t(f, "fix", lang))
        meta = []
        if f.where:
            meta.append(html.escape(f.where))
        if f.evidence:
            meta.append(html.escape(f.evidence))
        meta_s = f'<div class="meta">{" · ".join(meta)}</div>' if meta else ""
        fix_s = f'<div class="fix">{"التعديل" if rtl else "Fix"}: {fx}</div>' if fx and f.level != GREEN else ""
        det_s = f'<div class="detail">{d}</div>' if d and f.level != GREEN else ""
        src = f'<a href="{html.escape(p["source_url"])}">{html.escape(name)}</a>' if f.level != GREEN else ""
        return (f'<div class="item" style="border-{"right" if rtl else "left"}:6px solid {COLOR[f.level]}">'
                f'<div class="row"><span class="pill" style="background:{COLOR[f.level]}">{LABEL[lang][f.level]}</span>'
                f'<span class="ttl">{html.escape(_t(f,"title",lang))}</span></div>{det_s}{fix_s}{meta_s}'
                f'<div class="src">{src}</div></div>')
    order = {RED: 0, YELLOW: 1, GREEN: 2}
    secs = []
    for cat, (ar, en) in CAT.items():
        fs = sorted([f for f in rep.items if f.category == cat], key=lambda f: order[f.level])
        if fs:
            secs.append(f'<h3>{ar if rtl else en}</h3>' + "".join(card(f) for f in fs))
    sg = rep.suggestions
    sug = ""
    if sg:
        L = "ar" if rtl else "en"
        hk = "".join(f"<li>{html.escape(h[L])}</li>" for h in sg.get("hooks", [])[:3])
        sug = (f'<h3>{"اقتراحات" if rtl else "Suggestions"}</h3><div class="item" style="border-{"right" if rtl else "left"}:6px solid #6366f1">'
               f'<div class="ttl">{"هاشتاجات (من 1 لـ 5)" if rtl else "Hashtags (1 to 5)"}</div><div class="detail" style="direction:ltr;unicode-bidi:plaintext">{html.escape(" ".join(sg.get("hashtags", [])))}</div>'
               f'<div class="ttl" style="margin-top:8px">{"أفكار هوك" if rtl else "Hook ideas"}</div><ul class="detail">{hk}</ul></div>')
    notes = "".join(f"<li>{html.escape(n)}</li>" for n in (rep.notes_ar if rtl else rep.notes_en))
    inp = rep.inputs
    sub = " · ".join(x for x in [Path(inp["media"]).name if inp.get("media") else "", inp.get("placement", "")] if x)
    lights = "".join(f'<span class="light" style="background:{COLOR[l]};opacity:{1 if l==c else .18}"></span>' for l in (RED, YELLOW, GREEN))
    return f"""<!doctype html><html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<title>{html.escape(title or 'fbcheck')}</title><style>
body{{margin:0;background:#f3f4f6;font-family:'Noto Sans Arabic','Noto Sans',Arial,sans-serif;color:#1f2937}}
.wrap{{max-width:860px;margin:0 auto;padding:24px}}
.hero{{background:#fff;border-radius:18px;padding:22px;display:flex;gap:20px;align-items:center;box-shadow:0 2px 10px #0001}}
.lights{{display:flex;flex-direction:column;gap:8px;background:#111827;padding:12px;border-radius:30px}}
.light{{width:34px;height:34px;border-radius:50%;display:block}}
.hero h1{{margin:0 0 6px;font-size:26px;color:{COLOR[c]}}}.hero .sub{{color:#6b7280;font-size:14px}}
.counts{{margin-top:8px;font-size:15px}}.counts b{{padding:2px 10px;border-radius:12px;color:#fff;margin-inline-end:6px}}
h3{{margin:22px 4px 8px;font-size:17px}}
.item{{background:#fff;border-radius:12px;padding:12px 14px;margin:8px 0;box-shadow:0 1px 4px #0001}}
.row{{display:flex;gap:10px;align-items:center}}.pill{{color:#fff;font-size:12px;padding:2px 10px;border-radius:10px;white-space:nowrap}}
.ttl{{font-weight:700}}.detail{{margin-top:6px;font-size:14px;color:#374151}}.fix{{margin-top:4px;font-size:14px;color:#065f46}}
.meta{{margin-top:4px;font-size:12px;color:#6b7280;direction:ltr;unicode-bidi:plaintext}}.src{{font-size:12px;margin-top:4px}}.src a{{color:#2563eb}}
.notes{{margin-top:20px;font-size:13px;color:#6b7280;background:#fff;border-radius:12px;padding:10px 24px}}
</style></head><body><div class="wrap">
<div class="hero"><div class="lights">{lights}</div><div><h1>{OVERALL[lang][c]}</h1>
<div class="sub">{html.escape(sub)} · {'سياسات مثبّتة بتاريخ' if rtl else 'policy pack pinned'} {pack['pinned_on']}</div>
<div class="counts"><b style="background:{COLOR[RED]}">{LABEL[lang][RED]} {counts[RED]}</b><b style="background:{COLOR[YELLOW]}">{LABEL[lang][YELLOW]} {counts[YELLOW]}</b><b style="background:{COLOR[GREEN]}">{LABEL[lang][GREEN]} {counts[GREEN]}</b></div></div></div>
{''.join(secs)}{sug}<ul class="notes">{notes}</ul></div></body></html>"""


def render_png(html_path, png_path, width=900):
    """Screenshot the HTML with headless Chrome/Chromium, then crop trailing blank space."""
    exe = next((shutil.which(x) for x in ("google-chrome", "chromium", "chromium-browser", "chrome") if shutil.which(x)), None)
    if not exe:
        raise RuntimeError("Chrome/Chromium not found. Open the .html file in a browser instead.")
    html_path = Path(html_path).resolve()
    subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", f"--window-size={width},4200",
                    f"--screenshot={png_path}", f"file://{html_path}"], capture_output=True, timeout=90)
    from PIL import Image, ImageChops
    im = Image.open(png_path).convert("RGB")
    bg = Image.new("RGB", im.size, (243, 244, 246))
    bbox = ImageChops.difference(im, bg).getbbox()
    if bbox:
        im = im.crop((0, 0, im.width, min(im.height, bbox[3] + 24)))
    im.save(png_path)
    return png_path
