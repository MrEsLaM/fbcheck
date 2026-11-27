from __future__ import annotations
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path

GREEN, YELLOW, RED = "green", "yellow", "red"
_ORDER = {GREEN: 0, YELLOW: 1, RED: 2}

_PACK_PATH = Path(__file__).parent / "data" / "policy_pack_2026-11-27.json"


def load_pack() -> dict:
    return json.loads(_PACK_PATH.read_text(encoding="utf-8"))


def worst(levels):
    levels = list(levels)
    return max(levels, key=lambda l: _ORDER[l]) if levels else GREEN


@dataclass
class Finding:
    id: str
    level: str                 # green | yellow | red
    category: str              # policy | originality | ai_label | best_practice | quality
    policy: str                # key in the policy pack
    title_ar: str
    title_en: str
    detail_ar: str = ""
    detail_en: str = ""
    fix_ar: str = ""
    fix_en: str = ""
    where: str = ""            # e.g. "caption", "00:12-00:15", "frame 3"
    evidence: str = ""
    confidence: str = "heuristic"   # heuristic | metadata | measured | llm

    def source_url(self, pack=None):
        pack = pack or load_pack()
        return pack["policies"][self.policy]["source_url"]


@dataclass
class Report:
    items: list = field(default_factory=list)
    inputs: dict = field(default_factory=dict)
    notes_ar: list = field(default_factory=list)
    notes_en: list = field(default_factory=list)
    suggestions: dict = field(default_factory=dict)
    version: str = "0.1.0"

    @property
    def level(self):
        return worst(f.level for f in self.items if f.level != GREEN) if any(
            f.level != GREEN for f in self.items) else GREEN

    def by_level(self, level):
        return [f for f in self.items if f.level == level]

    def counts(self):
        return {l: len(self.by_level(l)) for l in (RED, YELLOW, GREEN)}

    def to_dict(self):
        pack = load_pack()
        d = {
            "tool": "fbcheck", "version": self.version,
            "policy_pack_pinned_on": pack["pinned_on"],
            "overall": self.level, "counts": self.counts(),
            "inputs": self.inputs,
            "disclaimer_en": "Advisory estimate. Not a Meta decision.",
            "disclaimer_ar": "تقدير مبدئي. مش قرار من فيسبوك.",
            "findings": [],
            "notes_en": self.notes_en, "notes_ar": self.notes_ar, "suggestions": self.suggestions,
        }
        for f in sorted(self.items, key=lambda f: -_ORDER[f.level]):
            x = asdict(f)
            x["source_url"] = pack["policies"][f.policy]["source_url"]
            d["findings"].append(x)
        return d

    def to_json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
