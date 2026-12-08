"""Merge the 7 existing v4.2 validation cases with the new unseen cases into dataset.jsonl.

The 7 old cases are copied verbatim (prompt, source_text, must_preserve unchanged).
Usage: python scripts/build_dataset.py
"""

from __future__ import annotations

import json

from common import BENCH_DIR, REPO_ROOT, read_jsonl

OLD = REPO_ROOT / "evaluation" / "v4.2-rc" / "native-validation-dataset.jsonl"
NEW = BENCH_DIR / "new-cases.json"
OUT = BENCH_DIR / "dataset.jsonl"

INTENT_MAP = {
    "finished_communication": "finished_communication",
    "conversation_explanation": "explanation",
    "implementation_spec": "implementation_spec",
}

# Manual semantic-overlap review of the 7 regression cases (see leakage-review.md).
# All 7 were seen during development of v4.x, so they are tagged dev_seen.
OLD_OVERLAP = {
    "NV-01": ("low", ["E02"]), "NV-02": ("none", []), "NV-03": ("none", []), "NV-04": ("low", ["E09"]),
    "NV-05": ("none", []), "NV-06": ("medium", ["E07"]), "NV-07-REG": ("none", []),
}
CATALOG = BENCH_DIR / "skill-example-catalog.json"


def main() -> int:
    old = read_jsonl(OLD)
    new = json.loads(NEW.read_text(encoding="utf-8"))
    rows = []
    for c in old:
        rows.append({
            "id": c["id"],
            "split": "regression_v42",
            "category": c.get("category"),
            "task_intent": INTENT_MAP.get(c.get("task_intent"), "finished_communication"),
            "case_type": "B" if c["id"] == "NV-04" else "A",
            "audience": c.get("audience"),
            "purpose": c.get("purpose"),
            "source_text": c.get("source_text", ""),
            "prompt": c["prompt"],
            "must_preserve": c["must_preserve"],
            "must_not_add": [],
            "actionability_applicable": True,
            "judge_notes": "Ca hồi quy từ v4.2 (origin " + str(c.get("origin_id")) + "). Đề bài gốc có thể chứa nhắc nhở kiểu 'không tự thêm thông tin'.",
            "semantic_overlap": OLD_OVERLAP[c["id"]][0],
            "overlap_examples": OLD_OVERLAP[c["id"]][1],
            "dev_seen": True,
            "prompt_has_anti_fabrication_hint": any(k in c["prompt"] for k in ("không tự", "tuyệt đối không", "không bịa")),
        })
    for c in new:
        c = dict(c)
        c["split"] = "unseen_v43"
        c["dev_seen"] = False
        c["prompt_has_anti_fabrication_hint"] = any(k in c["prompt"] for k in ("không tự", "tuyệt đối không", "không bịa"))
        rows.append(c)
    loaded = {e["id"]: e["always_loaded"] for e in json.loads(CATALOG.read_text(encoding="utf-8"))["examples"]}
    for r in rows:
        # example visible every time in one version but only via references/ in the other
        r["asymmetric_example_exposure"] = [e for e in r["overlap_examples"] if loaded[e]["v4_2"] != loaded[e]["v4_3"]]
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate ids"
    for r in rows:
        if r.get("source_text"):
            assert r["source_text"].strip()[:60] in r["prompt"], f"{r['id']}: source_text not in prompt"
    with OUT.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} cases -> {OUT.name} "
          f"({sum(r['split'] == 'regression_v42' for r in rows)} regression, "
          f"{sum(r['split'] == 'unseen_v43' for r in rows)} unseen)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
