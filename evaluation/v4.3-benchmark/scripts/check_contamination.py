"""Leakage checks for the new (unseen_v43) cases. Makes no API call.

1. Lexical: share of each case's word 5-grams found in SKILL.md + references/ (both commits) or in any
   earlier evaluation dataset.
2. Semantic proxy: character-trigram TF-IDF cosine between each case and each worked example in
   skill-example-catalog.json. This is only a proxy; the authoritative semantic review is the manual
   tag (semantic_overlap / overlap_examples) documented in leakage-review.md.
3. Consistency: flags a case when the proxy finds a close example that the manual review did not list.

Usage: python scripts/check_contamination.py
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter

from common import ARMS, BENCH_DIR, REPO_ROOT, load_dataset, load_skill_snapshot, read_json, words

N = 5
LEXICAL_MAX = 0.08
SEMANTIC_FLAG = 0.30  # cosine above which an unlisted example must be reviewed


def ngrams(text: str) -> set[tuple[str, ...]]:
    w = words(text)
    return {tuple(w[i:i + N]) for i in range(len(w) - N + 1)}


def char3(text: str) -> Counter:
    t = " ".join(words(text))
    return Counter(t[i:i + 3] for i in range(len(t) - 2))


def tfidf_vectors(docs: dict[str, str]) -> dict[str, dict[str, float]]:
    counts = {k: char3(v) for k, v in docs.items()}
    df = Counter(g for c in counts.values() for g in c)
    n = len(docs)
    vecs = {}
    for k, c in counts.items():
        v = {g: tf * math.log((1 + n) / (1 + df[g])) for g, tf in c.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs[k] = {g: x / norm for g, x in v.items()}
    return vecs


def cosine(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(g, 0.0) for g, x in a.items())


def main() -> int:
    argparse.ArgumentParser().parse_args()
    corpora: dict[str, set] = {}
    for arm, commit in ARMS.items():
        if commit:
            s = load_skill_snapshot(commit)
            corpora[f"skill_{arm}"] = ngrams(s["skill_md"] + "\n".join(s["references"].values()))
    for path in sorted((REPO_ROOT / "evaluation").rglob("*.jsonl")):
        if BENCH_DIR not in path.parents:
            corpora[path.relative_to(REPO_ROOT).as_posix()] = ngrams(path.read_text(encoding="utf-8"))

    catalog = read_json(BENCH_DIR / "skill-example-catalog.json")["examples"]
    new_cases = [c for c in load_dataset() if c["split"] == "unseen_v43"]
    docs = {f"case:{c['id']}": c["prompt"] + "\n" + "\n".join(c["must_preserve"]) for c in new_cases}
    docs |= {f"ex:{e['id']}": e["pattern"] + "\n" + e["text"] for e in catalog}
    vecs = tfidf_vectors(docs)

    report, failed = [], False
    for c in new_cases:
        grams = ngrams(docs[f"case:{c['id']}"])
        lex_name, lex = "", 0.0
        for name, corpus in corpora.items():
            share = len(grams & corpus) / max(1, len(grams))
            if share > lex:
                lex_name, lex = name, share
        sims = sorted(((cosine(vecs[f"case:{c['id']}"], vecs[f"ex:{e['id']}"]), e["id"]) for e in catalog), reverse=True)
        top = [{"example": e, "cosine": round(s, 3)} for s, e in sims[:3]]
        unlisted = [t for t in top if t["cosine"] >= SEMANTIC_FLAG and t["example"] not in c["overlap_examples"]]
        status = "OK"
        if lex > LEXICAL_MAX:
            status = "FAIL_LEXICAL"
        elif unlisted:
            status = "REVIEW_SEMANTIC"
        failed |= status != "OK"
        report.append({"id": c["id"], "lexical_max_5gram_share": round(lex, 4), "lexical_closest": lex_name,
                       "semantic_top3": top, "manual_overlap": c["semantic_overlap"],
                       "manual_examples": c["overlap_examples"],
                       "asymmetric_example_exposure": c["asymmetric_example_exposure"], "status": status})
    out = {"lexical_threshold": LEXICAL_MAX, "semantic_flag_threshold": SEMANTIC_FLAG, "ngram": N,
           "corpora_checked": len(corpora), "catalog_examples": len(catalog),
           "manual_overlap_counts": dict(Counter(c["semantic_overlap"] for c in new_cases)),
           "cases": report, "status": "FAIL" if failed else "PASS"}
    (BENCH_DIR / "contamination-report.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                                                         encoding="utf-8")
    for r in report:
        top = ", ".join(f"{t['example']}={t['cosine']}" for t in r["semantic_top3"])
        print(f"{r['id']}: lexical {r['lexical_max_5gram_share']:.3f} | gần nhất {top} | "
              f"tay: {r['manual_overlap']} {r['manual_examples']} | {r['status']}")
    print(f"\n{out['status']} — {out['manual_overlap_counts']}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
