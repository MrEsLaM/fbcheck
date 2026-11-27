"""Optional Claude review (Anthropic Messages API, stdlib only). Off by default. Needs ANTHROPIC_API_KEY.
Set FBCHECK_CLAUDE_MODEL to the model id you want. Frames and text leave your machine when this is on."""
from __future__ import annotations
import base64, json, os, urllib.request
from pathlib import Path
from .model import Finding, GREEN, YELLOW, RED, load_pack

API = "https://api.anthropic.com/v1/messages"
_LEVEL = {"green": GREEN, "yellow": YELLOW, "red": RED}


def build_prompt(caption, transcript_text):
    pack = load_pack()
    pol = "\n".join(f"- {k}: {v['name_en']} ({v['source_url']})" for k, v in pack["policies"].items())
    return (
        "You are a pre-publish reviewer for a Facebook creator. Review the content against Meta's published "
        "Community Standards areas below. You are NOT Meta and cannot predict its decision; give a risk estimate. "
        "The content may be Egyptian Arabic comedy with fictional characters: fiction and satire are not harassment of real people. "
        "Reply with ONLY a JSON array. Each item: {\"policy\": <key from the list>, \"level\": \"green|yellow|red\", "
        "\"title_ar\": <Egyptian Arabic>, \"title_en\": ..., \"detail_ar\": ..., \"detail_en\": ..., \"fix_ar\": ..., \"fix_en\": ..., \"where\": <timestamp or 'frame N' or 'caption'>}. "
        "Return [] if nothing is risky.\n\nPolicy keys:\n" + pol +
        f"\n\nCAPTION:\n{caption}\n\nTRANSCRIPT:\n{transcript_text or ''}\n")


def parse_response(text):
    text = text.strip()
    a, b = text.find("["), text.rfind("]")
    data = json.loads(text[a:b + 1]) if a >= 0 and b > a else []
    pack = load_pack()["policies"]
    out = []
    for i, d in enumerate(data):
        pol = d.get("policy") if d.get("policy") in pack else "best_practice"
        out.append(Finding(id=f"llm.{pol}.{i}", level=_LEVEL.get(d.get("level"), YELLOW), category="policy", policy=pol,
                           title_ar=d.get("title_ar", ""), title_en=d.get("title_en", ""), detail_ar=d.get("detail_ar", ""),
                           detail_en=d.get("detail_en", ""), fix_ar=d.get("fix_ar", ""), fix_en=d.get("fix_en", ""),
                           where=str(d.get("where", "")), confidence="llm"))
    return out


def review(caption, transcript, image_paths, mode="claude", _opener=None):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    model = os.environ.get("FBCHECK_CLAUDE_MODEL", "claude-sonnet-4-5")
    ttext = ""
    if transcript:
        p = Path(str(transcript))
        ttext = p.read_text(encoding="utf-8") if len(str(transcript)) < 400 and p.exists() else str(transcript)
    content = []
    for p in list(image_paths)[:6]:
        mt = "image/png" if str(p).lower().endswith(".png") else "image/jpeg"
        content.append({"type": "image", "source": {"type": "base64", "media_type": mt, "data": base64.b64encode(Path(p).read_bytes()).decode()}})
    content.append({"type": "text", "text": build_prompt(caption, ttext)})
    body = json.dumps({"model": model, "max_tokens": 2000, "messages": [{"role": "user", "content": content}]}).encode()
    req = urllib.request.Request(API, data=body, headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with (_opener or urllib.request.urlopen)(req, timeout=120) as r:
        resp = json.loads(r.read().decode())
    return parse_response("".join(b.get("text", "") for b in resp.get("content", [])))
