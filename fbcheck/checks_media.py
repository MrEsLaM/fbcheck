"""Technical quality + AI-metadata checks for images and videos (Pillow + ffmpeg)."""
from __future__ import annotations
import json, re, shutil, subprocess, tempfile, os
from pathlib import Path
from .model import Finding, GREEN, YELLOW, RED

IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VID_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}

# target aspect ratios (w/h) per placement
TARGETS = {
    "feed": [("4:5", 0.8), ("1:1", 1.0), ("1.91:1", 1.91)],
    "reel": [("9:16", 9 / 16)],
    "story": [("9:16", 9 / 16)],
}


def media_kind(path):
    ext = Path(path).suffix.lower()
    return "image" if ext in IMG_EXT else "video" if ext in VID_EXT else "unknown"


def _f(**kw):
    kw.setdefault("category", "quality")
    kw.setdefault("policy", "tech_spec")
    kw.setdefault("confidence", "measured")
    return Finding(**kw)


def aspect_check(w, h, placement):
    ratio = w / h
    opts = TARGETS[placement]
    best = min(opts, key=lambda o: abs(ratio - o[1]) / o[1])
    off = abs(ratio - best[1]) / best[1]
    names = " / ".join(o[0] for o in opts)
    if off <= 0.03:
        return _f(id="q.aspect_ok", level=GREEN, title_ar=f"النسبة مناسبة ({best[0]})", title_en=f"Aspect ratio fits ({best[0]})")
    return _f(id="q.aspect", level=YELLOW,
              title_ar=f"النسبة مش مثالية لـ {placement}", title_en=f"Aspect ratio is not ideal for {placement}",
              detail_ar=f"النسبة الحالية {w}x{h} (≈{ratio:.2f}). المناسب: {names}.",
              detail_en=f"Current {w}x{h} (about {ratio:.2f}). Better: {names}.",
              fix_ar=f"اقصّ أو غيّر الأبعاد لنسبة {best[0]}.", fix_en=f"Crop or resize to {best[0]}.", evidence=f"{w}x{h}")


def resolution_check(w, h, placement):
    short = min(w, h)
    if placement in ("reel", "story"):
        ok = w >= 1080 and h >= 1920
        need = "1080x1920"
    else:
        ok = w >= 1080 or short >= 1080
        need = "1080 px wide"
    if ok:
        return _f(id="q.res_ok", level=GREEN, title_ar="الدقة كويسة", title_en="Resolution is good", evidence=f"{w}x{h}")
    lvl = RED if w < 540 else YELLOW
    return _f(id="q.res", level=lvl, title_ar="الدقة أقل من الموصى بيه", title_en="Resolution below recommended",
              detail_ar=f"{w}x{h}. الموصى بيه {need} أو أعلى.", detail_en=f"{w}x{h}. Recommended: {need} or higher.",
              fix_ar="صدّر بدقة أعلى من المصدر الأصلي.", fix_en="Export at a higher resolution from the original.", evidence=f"{w}x{h}")


def _gray_small(img, size=256):
    g = img.convert("L")
    g.thumbnail((size, size))
    return g


def laplacian_var(img):
    from PIL import ImageFilter, ImageStat
    g = _gray_small(img, 512)
    k = ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128)
    f = g.filter(k)
    f = f.crop((2, 2, f.width - 2, f.height - 2))  # filters leave border pixels untouched
    return ImageStat.Stat(f).var[0]


def brightness(img):
    from PIL import ImageStat
    return ImageStat.Stat(_gray_small(img, 128)).mean[0]


def image_quality_findings(img, label="image"):
    out = []
    v = laplacian_var(img)
    if v < 15:
        out.append(_f(id="q.blur", level=YELLOW, title_ar="الصورة باينة مهزوزة أو ضبابية", title_en="Image looks blurry",
                      detail_ar=f"مقياس الحدة {v:.1f} (أقل من 15).", detail_en=f"Sharpness score {v:.1f} (below 15).",
                      fix_ar="استخدم لقطة أوضح أو صدّر من مصدر بجودة أعلى.", fix_en="Use a sharper frame or higher-quality source.",
                      where=label, evidence=f"laplacian_var={v:.1f}"))
    else:
        out.append(_f(id="q.blur_ok", level=GREEN, title_ar="الحدة كويسة", title_en="Sharpness is fine", where=label, evidence=f"laplacian_var={v:.1f}"))
    b = brightness(img)
    if b < 40 or b > 225:
        out.append(_f(id="q.exposure", level=YELLOW, title_ar="الإضاءة غامقة أو ساطعة جدا", title_en="Very dark or very bright",
                      detail_ar=f"متوسط السطوع {b:.0f}/255.", detail_en=f"Mean brightness {b:.0f}/255.",
                      fix_ar="عدّل السطوع.", fix_en="Adjust exposure.", where=label, evidence=f"mean={b:.0f}"))
    return out


def safe_zone_finding(img, placement, label="image"):
    """Heuristic: edge energy in the zones Facebook's UI covers on vertical placements
    (top 14%, bottom 35%, sides 6%) versus the rest. Advisory only; no OCR."""
    if placement not in ("reel", "story"):
        return None
    from PIL import ImageFilter, ImageStat
    g = _gray_small(img, 360).filter(ImageFilter.FIND_EDGES)
    g = g.crop((2, 2, g.width - 2, g.height - 2))
    w, h = g.size
    def mean(box):
        return ImageStat.Stat(g.crop(box)).mean[0]
    top = mean((0, 0, w, int(h * 0.14)))
    bottom = mean((0, int(h * 0.65), w, h))
    safe = mean((int(w * 0.06), int(h * 0.14), int(w * 0.94), int(h * 0.65))) or 0.01
    worst = max(top, bottom) / safe
    if worst > 1.6:
        return _f(id="q.safe_zone", level=YELLOW, title_ar="في تفاصيل كتير عند الحواف اللي واجهة فيسبوك بتغطيها",
                  title_en="Busy detail inside the zones the Facebook UI covers",
                  detail_ar="ممكن يكون في نص أو لوجو فوق 14% أو تحت 35% من الشاشة. قدّر بالعين على المعاينة.",
                  detail_en="There may be text or logos in the top 14% or bottom 35%. Check it in the preview.",
                  fix_ar="حرّك النص للمنطقة الآمنة (بين 14% و65% من الارتفاع، وهوامش 6% جنب).",
                  fix_en="Move text into the safe area (14%-65% height, 6% side margins).",
                  where=label, evidence=f"edge ratio {worst:.2f}", confidence="heuristic")
    return _f(id="q.safe_zone_ok", level=GREEN, title_ar="مفيش تزاحم واضح عند الحواف", title_en="No obvious clutter at the edges",
              where=label, evidence=f"edge ratio {worst:.2f}", confidence="heuristic")


_AI_MARKERS = [b"trainedAlgorithmicMedia", b"compositeWithTrainedAlgorithmicMedia", b"c2pa", b"Made with AI", b"Midjourney", b"DALL-E", b"Stable Diffusion", b"Adobe Firefly", b"Google Veo"]


def ai_metadata_markers(path, chunk=1_000_000):
    """Scan the head and tail of the file for AI-provenance markers (C2PA, IPTC digital source type, generator names)."""
    size = os.path.getsize(path)
    found = set()
    with open(path, "rb") as fh:
        head = fh.read(chunk)
        tail = b""
        if size > chunk:
            fh.seek(max(size - chunk, chunk))
            tail = fh.read(chunk)
    blob = head + tail
    for m in _AI_MARKERS:
        if m in blob:
            found.add(m.decode("latin-1"))
    return sorted(found)


def ai_label_findings(path, declared_ai, caption=""):
    out = []
    markers = ai_metadata_markers(path) if path else []
    caption_disclosed = bool(re.search(r"ذكاء اصطناعي|الذكاء الاصطناعي|ai[- ]generated|made with ai|#ai|بالذكاء", caption.lower()))
    if markers:
        out.append(Finding(id="ai.metadata", level=YELLOW, category="ai_label", policy="ai_label", confidence="metadata",
                           title_ar="الملف فيه علامات إنه اتولّد أو اتعدل بالذكاء الاصطناعي", title_en="File carries AI-provenance markers",
                           detail_ar="فيسبوك بيقرا العلامات دي ويحط 'AI info' تلقائي.", detail_en="Facebook reads these markers and may add an 'AI info' label automatically.",
                           fix_ar="خلي علامة الإفصاح شغالة وماتشيلش الميتاداتا.", fix_en="Use the disclosure toggle and do not strip the metadata.",
                           where="file", evidence=", ".join(markers)))
    if declared_ai and not markers and not caption_disclosed:
        out.append(Finding(id="ai.undisclosed", level=YELLOW, category="ai_label", policy="ai_label", confidence="heuristic",
                           title_ar="المحتوى متولّد بالذكاء الاصطناعي ومفيش إفصاح", title_en="AI-generated but no disclosure",
                           detail_ar="ميتا بتطلب الإفصاح عن الفيديو الواقعي والصوت الواقعي المصنوع بالذكاء الاصطناعي.",
                           detail_en="Meta asks creators to disclose photorealistic AI video and realistic AI audio.",
                           fix_ar="فعّل علامة 'AI info' عند النشر، وممكن تذكر ده في الكابشن.", fix_en="Turn on the AI info label when posting; optionally say so in the caption.",
                           where="caption/file"))
    elif declared_ai:
        out.append(Finding(id="ai.disclosed", level=GREEN, category="ai_label", policy="ai_label",
                           title_ar="إفصاح الذكاء الاصطناعي متغطي", title_en="AI disclosure covered"))
    elif not markers:
        out.append(Finding(id="ai.none", level=GREEN, category="ai_label", policy="ai_label", confidence="metadata",
                           title_ar="مفيش علامات ذكاء اصطناعي في الملف", title_en="No AI markers in the file",
                           detail_ar="ده مش دليل إنه مش مولّد. لو استخدمت أدوات ذكاء اصطناعي، قولها بنفسك (--ai).",
                           detail_en="This does not prove it is not AI. If you used AI tools, say so (--ai)."))
    return out


# ---------------- video ----------------
def _run(cmd, timeout=180):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def have_ffmpeg():
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def probe(path):
    r = _run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    if r.returncode:
        raise RuntimeError("ffprobe failed: " + r.stderr[:300])
    return json.loads(r.stdout)


def loudness(path):
    """Integrated loudness (LUFS) and true peak via ffmpeg ebur128. Returns (lufs, tp) or None."""
    r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], timeout=300)
    txt = r.stderr
    sec = txt.rsplit("Summary:", 1)[-1] if "Summary:" in txt else ""
    m = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", sec)
    p = re.search(r"Peak:\s+(-?[\d.]+)\s+dBFS", sec)
    if not m:
        return None
    return float(m.group(1)), (float(p.group(1)) if p else None)


def black_start(path, seconds=1.0):
    r = _run(["ffmpeg", "-hide_banner", "-nostats", "-t", "3", "-i", str(path), "-vf", "blackdetect=d=0.5:pix_th=0.10", "-an", "-f", "null", "-"])
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr):
        if float(m.group(1)) < 0.05 and float(m.group(2)) - float(m.group(1)) >= seconds:
            return float(m.group(2))
    return None


def extract_frames(path, n=6, outdir=None, duration=None):
    outdir = Path(outdir or tempfile.mkdtemp(prefix="fbcheck_"))
    dur = duration or float(probe(path)["format"].get("duration", 0) or 0)
    frames = []
    for i in range(n):
        t = dur * (i + 0.5) / n if dur else 0
        p = outdir / f"frame_{i:02d}.jpg"
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-q:v", "3", str(p)])
        if p.exists():
            frames.append((t, p))
    return frames


def video_findings(path, placement="reel"):
    """Returns (findings, meta, frames)."""
    from PIL import Image
    out = []
    info = probe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    subs = [s for s in info["streams"] if s["codec_type"] == "subtitle"]
    if not v:
        raise RuntimeError("no video stream")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0) or rot
    if abs(rot) in (90, 270):
        w, h = h, w
    dur = float(info["format"].get("duration", 0) or 0)
    fps_s = v.get("avg_frame_rate", "0/1")
    try:
        n_, d_ = fps_s.split("/")
        fps = float(n_) / float(d_) if float(d_) else 0
    except Exception:
        fps = 0
    meta = {"width": w, "height": h, "duration_s": round(dur, 2), "fps": round(fps, 2), "video_codec": v.get("codec_name"),
            "audio_codec": a.get("codec_name") if a else None, "subtitle_streams": len(subs), "container": info["format"].get("format_name")}
    out.append(resolution_check(w, h, placement))
    out.append(aspect_check(w, h, placement))
    if fps and fps < 24:
        out.append(_f(id="q.fps", level=YELLOW, title_ar="عدد الفريمات قليل", title_en="Low frame rate",
                      detail_ar=f"{fps:.0f} فريم/ث.", detail_en=f"{fps:.0f} fps.", fix_ar="صدّر 30 فريم/ث.", fix_en="Export at 30 fps.", evidence=f"{fps:.1f}"))
    if v.get("codec_name") not in ("h264", "hevc") or "mp4" not in (info["format"].get("format_name") or ""):
        out.append(_f(id="q.codec", level=YELLOW, title_ar="الصيغة مش MP4/H.264", title_en="Not MP4/H.264",
                      detail_ar="ميتا بتوصي بـ MP4. صيغ تانية ممكن تتضغط وتقلّ جودتها.", detail_en="Meta recommends MP4. Other formats may be re-compressed harder.",
                      fix_ar="حوّل لـ MP4 (H.264 + AAC).", fix_en="Convert to MP4 (H.264 + AAC).", evidence=f"{v.get('codec_name')}/{info['format'].get('format_name')}"))
    # duration
    if placement == "reel":
        if dur > 180:
            out.append(_f(id="q.dur_long", level=YELLOW, title_ar="الريلز أطول من 3 دقايق", title_en="Reel longer than 3 minutes",
                          fix_ar="قصّره أو انشره كفيديو عادي.", fix_en="Trim it or post as a regular video.", evidence=f"{dur:.0f}s", confidence="heuristic"))
        elif dur > 90:
            out.append(_f(id="q.dur_90", level=YELLOW, title_ar="الريلز أطول من 90 ثانية", title_en="Reel longer than 90 seconds",
                          detail_ar="الأقصر عادة بيكمّله الناس أكتر.", detail_en="Shorter reels are usually watched to the end more often.",
                          fix_ar="جرّب تقصّه أقل من 60 ثانية.", fix_en="Try to get under 60 seconds.", evidence=f"{dur:.0f}s", confidence="heuristic"))
        elif dur < 3:
            out.append(_f(id="q.dur_short", level=YELLOW, title_ar="الفيديو قصير جدا", title_en="Very short video", evidence=f"{dur:.1f}s",
                          fix_ar="زوّد المحتوى.", fix_en="Add content."))
    # audio
    if not a:
        out.append(_f(id="q.no_audio", level=YELLOW, title_ar="مفيش صوت في الفيديو", title_en="No audio track",
                      fix_ar="ضيف موسيقى أو تعليق صوتي.", fix_en="Add music or voice-over."))
    else:
        ld = loudness(path)
        if ld:
            lufs, tp = ld
            meta["loudness_lufs"] = lufs
            meta["true_peak_dbfs"] = tp
            if lufs < -26:
                out.append(_f(id="q.quiet", level=YELLOW, title_ar="الصوت واطي جدا", title_en="Audio too quiet",
                              detail_ar=f"{lufs:.1f} LUFS. المناسب حوالي -16 لـ -12.", detail_en=f"{lufs:.1f} LUFS. Aim for about -16 to -12.",
                              fix_ar="ارفع مستوى الصوت (normalize).", fix_en="Normalize the volume.", evidence=f"{lufs:.1f} LUFS"))
            elif lufs > -9 or (tp is not None and tp > -0.5):
                out.append(_f(id="q.loud", level=YELLOW, title_ar="الصوت عالي أو مقطّع (clipping)", title_en="Audio too loud or clipping",
                              detail_ar=f"{lufs:.1f} LUFS، ذروة {tp} dBFS.", detail_en=f"{lufs:.1f} LUFS, peak {tp} dBFS.",
                              fix_ar="قلل المستوى لحوالي -14 LUFS.", fix_en="Lower to about -14 LUFS.", evidence=f"{lufs:.1f} LUFS"))
            else:
                out.append(_f(id="q.loud_ok", level=GREEN, title_ar="مستوى الصوت مظبوط", title_en="Loudness is fine", evidence=f"{lufs:.1f} LUFS"))
    # subtitles
    if subs:
        out.append(_f(id="q.subs_ok", level=GREEN, title_ar="فيه مسار ترجمة", title_en="Subtitle track present"))
    else:
        out.append(_f(id="q.subs", level=YELLOW, title_ar="مفيش ترجمة مدمجة أو مسار ترجمة", title_en="No subtitle track found",
                      detail_ar="أغلب الناس بتشوف من غير صوت. لو الترجمة محروقة على الفيديو تجاهل التنبيه ده (مش بنكتشفها من غير OCR).",
                      detail_en="Most people watch muted. If captions are burned in, ignore this (we cannot detect burned-in text without OCR).",
                      fix_ar="ضيف ترجمة محروقة أو ملف SRT.", fix_en="Add burned-in captions or an SRT.", confidence="heuristic"))
    bs = black_start(path)
    if bs:
        out.append(_f(id="q.black_start", level=YELLOW, title_ar="الفيديو بيبدأ بشاشة سودا", title_en="Video starts black",
                      detail_ar=f"أول {bs:.1f} ثانية سودا. أول ثانيتين هما الهوك.", detail_en=f"First {bs:.1f}s are black. The first seconds are the hook.",
                      fix_ar="اقصّ البداية.", fix_en="Trim the start.", evidence=f"{bs:.1f}s"))
    frames = extract_frames(path, 6, duration=dur)
    blurs = []
    for t, p in frames:
        with Image.open(p) as im:
            blurs.append(laplacian_var(im))
    if blurs:
        meta["median_sharpness"] = round(sorted(blurs)[len(blurs) // 2], 1)
        if meta["median_sharpness"] < 15:
            out.append(_f(id="q.blur", level=YELLOW, title_ar="الفيديو باين ضبابي", title_en="Video looks blurry",
                          detail_ar=f"حدة اللقطات {meta['median_sharpness']}.", detail_en=f"Sampled-frame sharpness {meta['median_sharpness']}.",
                          fix_ar="صدّر بجودة أعلى.", fix_en="Export at higher quality.", evidence=f"median={meta['median_sharpness']}"))
        else:
            out.append(_f(id="q.blur_ok", level=GREEN, title_ar="حدة الصورة كويسة", title_en="Sharpness is fine", evidence=f"median={meta['median_sharpness']}"))
        mid = frames[len(frames) // 2][1]
        with Image.open(mid) as im:
            sz = safe_zone_finding(im, placement, label=f"t={frames[len(frames)//2][0]:.1f}s")
            if sz:
                out.append(sz)
    return out, meta, frames


def image_findings(path, placement="feed"):
    from PIL import Image
    out = []
    with Image.open(path) as im:
        w, h = im.size
        meta = {"width": w, "height": h, "format": im.format}
        out.append(resolution_check(w, h, placement))
        out.append(aspect_check(w, h, placement))
        out += image_quality_findings(im)
        sz = safe_zone_finding(im, placement)
        if sz:
            out.append(sz)
    if os.path.getsize(path) > 30_000_000:
        out.append(_f(id="q.size", level=YELLOW, title_ar="حجم الصورة كبير", title_en="Large file", fix_ar="ضغطها.", fix_en="Compress."))
    return out, meta
