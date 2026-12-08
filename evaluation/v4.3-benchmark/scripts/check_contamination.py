"""Check that the new (unseen_v43) cases do not reuse text from the skill or older datasets.

Compares word 5-grams of each new case (prompt + must_preserve) against:
  - SKILL.md + references/*.md of both v4.2 and v4.3 commits
  - every earlier evaluation dataset (*.jsonl under evaluation/, excluding this benchmark)
Also flags the skill's own example phrases if they appear verbatim in a new case.
Exit code 1 if any new case crosses the threshold.

Usage: python scripts/check_contamination.py [--threshold 0.08]
"""

from __future__ import annotations

import argparse
import json

from common import ARMS, BENCH_DIR, REPO_ROOT, load_dataset, load_skill_snapshot, words

N = 5
SKILL_EXAMPLE_PHRASES = [
    "PAY gửi trạng thái", "webhook sẽ tạm hoãn", "token hết hạn", "tối đa 3 phương thức",
    "đối soát", "năng lực xử lý", "đồng bộ trạng thái giao dịch",
]


def ngrams(text: str) -> set[tuple[str, ...]]:
    w = words(text)
    return {tuple(w[i:i + N]) for i in range(len(w) - N + 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=0.08,
                    help="max share of a case's 5-grams found in any one reference corpus")
    args = ap.parse_args()

    corpora: dict[str, set] = {}
    for arm, commit in ARMS.items():
        if commit is None:
            continue
        snap = load_skill_snapshot(commit)
        corpora[f"skill_{arm}"] = ngrams(snap["skill_md"] + "\n".join(snap["references"].values()))
    for path in sorted((REPO_ROOT / "evaluation").rglob("*.jsonl")):
        if BENCH_DIR in path.parents:
            continue
        corpora[str(path.relative_to(REPO_ROOT))] = ngrams(path.read_text(encoding="utf-8"))

    report, failed = [], False
    for case in load_dataset():
        if case["split"] != "unseen_v43":
            continue
        text = case["prompt"] + "\n" + "\n".join(case["must_preserve"])
        grams = ngrams(text)
        worst_name, worst = "", 0.0
        for name, corpus in corpora.items():
            share = len(grams & corpus) / max(1, len(grams))
            if share > worst:
                worst_name, worst = name, share
        phrase_hits = [p for p in SKILL_EXAMPLE_PHRASES if p.lower() in case["prompt"].lower()]
        bad = worst > args.threshold or bool(phrase_hits)
        failed |= bad
        report.append({"id": case["id"], "max_5gram_share": round(worst, 4),
                       "closest_corpus": worst_name, "skill_example_phrases": phrase_hits,
                       "status": "FLAG" if bad else "OK"})
    out = {"threshold": args.threshold, "ngram": N, "corpora_checked": len(corpora), "cases": report,
           "status": "FAIL" if failed else "PASS"}
    (BENCH_DIR / "contamination-report.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                                         encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
