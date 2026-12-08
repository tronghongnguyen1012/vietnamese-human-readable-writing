"""Cheap deterministic signals that support (never replace) the judged scores.

All values are heuristics: they flag where to look, not whether an answer is good.
"""

from __future__ import annotations

import re

from common import words

STIFF_PHRASES = [
    "thực hiện việc", "tiến hành", "công tác", "nhằm đảm bảo", "nhằm mục đích", "được thực hiện bởi",
    "bởi hệ thống", "sự hoàn tất", "trong bối cảnh", "kính đề nghị", "xin trân trọng", "một cách",
    "đối với việc", "có trách nhiệm thực hiện",
]
_NUM = re.compile(r"\d+(?:[.,]\d+)?")
_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+", re.M)
_HEADING = re.compile(r"^\s*#{1,6}\s+|^\s*\*\*[^*\n]{2,80}\*\*\s*$", re.M)
_SENT = re.compile(r"[.!?…]+\s+|\n+")


def numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in _NUM.findall(text)}


def metrics(answer: str, case: dict) -> dict:
    w = words(answer)
    sents = [s for s in _SENT.split(answer) if s.strip()]
    low = answer.lower()
    stiff = sum(low.count(p) for p in STIFF_PHRASES)
    allowed = numbers(case.get("prompt", "")) | numbers(" ".join(case.get("must_preserve", [])))
    out_nums = numbers(answer)
    preserved_nums = numbers(" ".join(case.get("must_preserve", []))) & numbers(case.get("prompt", ""))
    return {
        "words": len(w),
        "sentences": len(sents),
        "avg_words_per_sentence": round(len(w) / max(1, len(sents)), 2),
        "stiff_phrases_per_100w": round(100 * stiff / max(1, len(w)), 3),
        "bullets": len(_BULLET.findall(answer)),
        "headings": len(_HEADING.findall(answer)),
        "new_numbers": sorted(out_nums - allowed),
        "missing_numbers": sorted(preserved_nums - out_nums),
        "length_ratio_to_source": round(len(w) / len(words(case["source_text"])), 3) if case.get("source_text") else None,
    }
