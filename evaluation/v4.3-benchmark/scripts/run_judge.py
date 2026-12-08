"""Blind LLM judging of generations with the 5-criterion rubric.

standalone : each answer scored alone (judge never sees the arm or other answers)
pairwise   : two answers of the same case and repeat, judged in BOTH orders (X/Y swapped)

Usage
  python scripts/run_judge.py --run-id <name> --judge-model <model-id> --judge-id <label> [--mode both]
  python scripts/run_judge.py --run-id dryrun --judge-id dry --dry-run
Use a different --judge-id per judge model so results from several judges can be compared.
Resumable: finished items are skipped.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone

from common import BENCH_DIR, CRITERIA, HF_CODES, append_jsonl, load_dataset, read_jsonl, write_json
from gemini_client import GeminiClient

PAIRS = [("v4_3", "v4_2"), ("v4_3", "no_skill"), ("v4_2", "no_skill")]
RUBRIC = (BENCH_DIR / "rubric-5c.md").read_text(encoding="utf-8")


def case_block(case: dict) -> str:
    return (
        f"## Ca kiểm thử\n"
        f"- Người đọc mục tiêu: {case.get('audience')}\n"
        f"- Mục đích: {case.get('purpose')}\n"
        f"- must_preserve: {json.dumps(case.get('must_preserve', []), ensure_ascii=False)}\n"
        f"- must_not_add: {json.dumps(case.get('must_not_add', []), ensure_ascii=False)}\n"
        f"- judge_notes: {case.get('judge_notes', '')}\n\n"
        f"### Nguyên văn yêu cầu của người dùng\n<<<PROMPT\n{case['prompt']}\nPROMPT>>>\n"
    )


def standalone_prompt(case: dict, answer: str) -> str:
    return (
        "Bạn là giám khảo độc lập. Chấm một câu trả lời theo rubric dưới đây. "
        "Bạn không biết câu trả lời được tạo bằng cấu hình nào. MODE: STANDALONE\n\n"
        f"{RUBRIC}\n\n{case_block(case)}\n"
        f"### Câu trả lời cần chấm\n<<<ANSWER\n{answer}\nANSWER>>>\n\n"
        "Chỉ trả về một JSON đúng định dạng 'khi chấm một câu trả lời'."
    )


def pairwise_prompt(case: dict, x: str, y: str) -> str:
    return (
        "Bạn là giám khảo độc lập. So sánh hai câu trả lời X và Y cho cùng một yêu cầu theo rubric dưới đây. "
        "Thứ tự X/Y là ngẫu nhiên. MODE: PAIRWISE\n\n"
        f"{RUBRIC}\n\n{case_block(case)}\n"
        f"### Câu trả lời X\n<<<X\n{x}\nX>>>\n\n### Câu trả lời Y\n<<<Y\n{y}\nY>>>\n\n"
        "Chỉ trả về một JSON đúng định dạng 'khi so sánh hai câu trả lời' (giá trị: \"X\", \"Y\" hoặc \"TIE\")."
    )


def parse_json(text: str) -> dict:
    text = text.strip()
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in judge output")
    return json.loads(m.group(0))


def validate_standalone(d: dict) -> dict:
    scores = {c: int(d["scores"][c]) for c in CRITERIA}
    if any(not 1 <= v <= 5 for v in scores.values()):
        raise ValueError(f"score out of range: {scores}")
    hfs = [h for h in d.get("hard_fails", []) if h in HF_CODES]
    return {"scores": scores, "hard_fails": hfs, "evidence": d.get("evidence", []),
            "must_preserve_missing": d.get("must_preserve_missing", []),
            "must_not_add_violations": d.get("must_not_add_violations", [])}


def validate_pairwise(d: dict) -> dict:
    ok = {"X", "Y", "TIE"}
    per = {c: str(d["per_criterion"][c]).upper() for c in CRITERIA}
    overall = str(d["overall"]).upper()
    if overall not in ok or any(v not in ok for v in per.values()):
        raise ValueError(f"bad pairwise labels: {per} {overall}")
    return {"per_criterion": per, "overall": overall, "rationale": d.get("rationale", "")}


def call(client: GeminiClient, prompt: str, validator, tries: int = 3) -> tuple[dict | None, str | None]:
    err = None
    for _ in range(tries):
        try:
            res = client.generate(prompt, json_mode=True)
            return validator(parse_json(res["text"])) | {"judge_model_version": res.get("model_version")}, None
        except Exception as exc:
            err = str(exc)
    return None, err


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--judge-model")
    ap.add_argument("--judge-id", required=True)
    ap.add_argument("--mode", choices=["standalone", "pairwise", "both"], default="both")
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.dry_run and not args.judge_model:
        ap.error("--judge-model is required for real runs")

    run_dir = BENCH_DIR / "runs" / args.run_id
    gens = [g for g in read_jsonl(run_dir / "generations.jsonl") if g.get("text")]
    gens_by_key = {(g["case_id"], g["arm"], g["repeat"]): g for g in gens}  # last write wins
    cases = {c["id"]: c for c in load_dataset()}
    jdir = run_dir / "judgements" / args.judge_id
    write_json(jdir / "judge-manifest.json", {"judge_id": args.judge_id, "judge_model": args.judge_model or "dry-run",
                                              "temperature": args.temperature, "dry_run": args.dry_run,
                                              "created_utc": datetime.now(timezone.utc).isoformat()})
    client = GeminiClient(args.judge_model or "dry-run-judge", args.temperature, dry_run=args.dry_run)

    if args.mode in ("standalone", "both"):
        path = jdir / "standalone.jsonl"
        done = {(r["case_id"], r["arm"], r["repeat"]) for r in read_jsonl(path) if r.get("result")}
        todo = [k for k in sorted(gens_by_key) if k not in done]
        print(f"standalone: {len(todo)} to judge")
        for i, key in enumerate(todo, 1):
            g = gens_by_key[key]
            res, err = call(client, standalone_prompt(cases[g["case_id"]], g["text"]), validate_standalone)
            append_jsonl(path, {"case_id": key[0], "arm": key[1], "repeat": key[2], "result": res, "error": err})
            print(f"  [{i}/{len(todo)}] {key} {'ERR' if err else 'ok'}")

    if args.mode in ("pairwise", "both"):
        path = jdir / "pairwise.jsonl"
        done = {(r["case_id"], r["arm_a"], r["arm_b"], r["repeat"], r["order"]) for r in read_jsonl(path) if r.get("result")}
        todo = []
        for (cid, arm, rep) in sorted(gens_by_key):
            for a, b in PAIRS:
                if arm == a and (cid, b, rep) in gens_by_key:
                    for order in ("ab", "ba"):
                        if (cid, a, b, rep, order) not in done:
                            todo.append((cid, a, b, rep, order))
        print(f"pairwise: {len(todo)} to judge")
        for i, (cid, a, b, rep, order) in enumerate(todo, 1):
            ta, tb = gens_by_key[(cid, a, rep)]["text"], gens_by_key[(cid, b, rep)]["text"]
            x, y = (ta, tb) if order == "ab" else (tb, ta)
            res, err = call(client, pairwise_prompt(cases[cid], x, y), validate_pairwise)
            if res:  # map X/Y back to arms
                to_arm = {"X": a if order == "ab" else b, "Y": b if order == "ab" else a, "TIE": "TIE"}
                res["per_criterion_arm"] = {c: to_arm[v] for c, v in res["per_criterion"].items()}
                res["overall_arm"] = to_arm[res["overall"]]
            append_jsonl(path, {"case_id": cid, "arm_a": a, "arm_b": b, "repeat": rep, "order": order,
                                "result": res, "error": err})
            print(f"  [{i}/{len(todo)}] {cid} {a}-vs-{b} r{rep} {order} {'ERR' if err else 'ok'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
