"""Blind judging of generations with the 5-criterion rubric, by any provider.

standalone : each answer scored alone (judge never sees the arm or other answers)
pairwise   : two answers of the same case and repeat, judged in BOTH orders (X/Y swapped)

Judges can come from different model families (--judge-provider gemini|anthropic|openai).
--only-disagreements J1,J2 limits judging to items where judges J1 and J2 disagree (tiebreak judge).

Examples
  python scripts/run_judge.py --run-id smoke-01 --judge-id j-claude --judge-provider anthropic \
      --judge-model <model-id> --approve-paid-calls --max-cost-usd 1
  python scripts/run_judge.py --run-id smoke-01 --judge-id j-dry --judge-provider anthropic --dry-run
"""

from __future__ import annotations

import argparse
import json
import random
import re

from common import (BENCH_DIR, CRITERIA, HF_CODES, append_jsonl, harness_state, load_dataset, now_utc, read_json,
                    read_jsonl, run_dir_for, runtime_info, sha256_file, sha256_text, write_json)
from cost import APPROVAL_FLAG, BudgetExceeded, Ledger, require_approval
from preregistration import current_prereg_sha, require_locked
from providers import PROVIDERS, LLMClient

PAIRS = [("v4_3", "v4_2"), ("v4_3", "no_skill"), ("v4_2", "no_skill")]
RUBRIC_PATH = BENCH_DIR / "rubric-5c.md"
RUBRIC = RUBRIC_PATH.read_text(encoding="utf-8")
DISAGREE_SCORE_GAP = 2  # standalone: any criterion differing by >= 2 points counts as disagreement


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
    m = re.search(r"\{.*\}", text.strip(), re.S)
    if not m:
        raise ValueError("no JSON object in judge output")
    return json.loads(m.group(0))


def validate_standalone(d: dict) -> dict:
    scores = {c: int(d["scores"][c]) for c in CRITERIA}
    if any(not 1 <= v <= 5 for v in scores.values()):
        raise ValueError(f"score out of range: {scores}")
    return {"scores": scores, "hard_fails": sorted({h for h in d.get("hard_fails", []) if h in HF_CODES}),
            "evidence": d.get("evidence", []), "must_preserve_missing": d.get("must_preserve_missing", []),
            "must_not_add_violations": d.get("must_not_add_violations", [])}


def validate_pairwise(d: dict) -> dict:
    ok = {"X", "Y", "TIE"}
    per = {c: str(d["per_criterion"][c]).upper() for c in CRITERIA}
    overall = str(d["overall"]).upper()
    if overall not in ok or any(v not in ok for v in per.values()):
        raise ValueError(f"bad pairwise labels: {per} {overall}")
    return {"per_criterion": per, "overall": overall, "rationale": d.get("rationale", "")}


# ------------------------------------------------------------------ disagreement
def _standalone_map(run_dir, jid) -> dict:
    rows = [r for r in read_jsonl(run_dir / "judgements" / jid / "standalone.jsonl") if r.get("result")]
    return {(r["case_id"], r["arm"], r["repeat"]): r["result"] for r in rows}


def _pairwise_map(run_dir, jid) -> dict:
    rows = [r for r in read_jsonl(run_dir / "judgements" / jid / "pairwise.jsonl") if r.get("result")]
    return {(r["case_id"], r["arm_a"], r["arm_b"], r["repeat"], r["order"]): r["result"]["overall_arm"] for r in rows}


def standalone_disagrees(r1: dict, r2: dict) -> bool:
    if bool(r1["hard_fails"]) != bool(r2["hard_fails"]):
        return True
    return any(abs(r1["scores"][c] - r2["scores"][c]) >= DISAGREE_SCORE_GAP for c in CRITERIA)


def disagreement_items(run_dir, j1: str, j2: str) -> tuple[set, set]:
    s1, s2 = _standalone_map(run_dir, j1), _standalone_map(run_dir, j2)
    p1, p2 = _pairwise_map(run_dir, j1), _pairwise_map(run_dir, j2)
    sa = {k for k in s1.keys() & s2.keys() if standalone_disagrees(s1[k], s2[k])}
    pw = {k for k in p1.keys() & p2.keys() if p1[k] != p2[k]}
    return sa, pw


# -------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--judge-id", required=True, help="label for this judge, e.g. j-gemini, j-claude")
    ap.add_argument("--judge-provider", choices=PROVIDERS, required=True)
    ap.add_argument("--judge-model", help="exact model id; required unless --dry-run")
    ap.add_argument("--mode", choices=["standalone", "pairwise", "both"], default="both")
    ap.add_argument("--temperature", default="0", help="number, or 'none' for the provider default")
    ap.add_argument("--max-output-tokens", type=int, default=4096)
    ap.add_argument("--only-disagreements", default="", help="J1,J2: judge only items where J1 and J2 disagree")
    ap.add_argument("--max-cost-usd", type=float, default=None)
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--seed", type=int, default=99)
    ap.add_argument(APPROVAL_FLAG, dest="approved", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    require_approval(args.dry_run, args.approved)
    require_locked(args.dry_run)
    if not args.dry_run and not args.judge_model:
        ap.error("--judge-model is required for real runs")
    model = args.judge_model or f"dry-run-{args.judge_provider}"
    temperature = None if args.temperature.lower() == "none" else float(args.temperature)

    run_dir = run_dir_for(args.run_id, args.dry_run)
    run_manifest = read_json(run_dir / "manifest.json")
    gens = {(g["case_id"], g["arm"], g["repeat"]): g for g in read_jsonl(run_dir / "generations.jsonl") if g.get("text")}
    cases = {c["id"]: c for c in load_dataset()}
    jdir = run_dir / "judgements" / args.judge_id
    jman = {"judge_id": args.judge_id, "provider": args.judge_provider, "model": model,
            "temperature": temperature, "max_output_tokens": args.max_output_tokens, "dry_run": args.dry_run,
            "rubric_sha256": sha256_file(RUBRIC_PATH), "judge_script_sha256": sha256_file(BENCH_DIR / "scripts/run_judge.py"),
            "prereg_sha256": current_prereg_sha(), "run_prereg_sha256": run_manifest.get("prereg_sha256"),
            "tiebreak_for": args.only_disagreements or None,
            "created_utc": now_utc(), **harness_state(), **runtime_info()}
    mpath = jdir / "judge-manifest.json"
    if mpath.exists():
        old = read_json(mpath)
        diff = [k for k in ("provider", "model", "temperature", "rubric_sha256", "judge_script_sha256")
                if old.get(k) != jman.get(k)]
        if diff:
            raise SystemExit(f"Giám khảo {args.judge_id} đã tồn tại với cấu hình khác ở {diff}. Dùng --judge-id mới.")
    else:
        write_json(mpath, jman)

    only_sa = only_pw = None
    if args.only_disagreements:
        j1, j2 = args.only_disagreements.split(",")
        only_sa, only_pw = disagreement_items(run_dir, j1, j2)
        print(f"Chỉ chấm mục bất đồng giữa {j1} và {j2}: {len(only_sa)} chấm riêng, {len(only_pw)} so sánh cặp")

    ledger = Ledger(run_dir, args.max_cost_usd, args.max_calls, args.dry_run)
    ledger.assert_priced([model])
    client = LLMClient(args.judge_provider, model,
                       {"temperature": temperature, "max_output_tokens": args.max_output_tokens}, dry_run=args.dry_run)
    rnd = random.Random(args.seed)

    def judge(prompt: str, validator, key: str):
        err = None
        for _ in range(3):
            ledger.check_before_call(model, prompt, est_output_tokens=800)  # every attempt is billed
            try:
                res = client.generate(prompt, json_mode=args.judge_provider != "anthropic")
                ledger.record("judge", args.judge_provider, model, res.get("usage", {}), key, ok=True)
                try:
                    out = validator(parse_json(res["text"]))
                    return out | {"judge_model_version": res.get("model_version"), "usage": res.get("usage")}, None
                except Exception as exc:  # malformed JSON: retry
                    err = f"parse: {exc}"
            except BudgetExceeded:
                raise
            except Exception as exc:
                ledger.record("judge", args.judge_provider, model, {}, key, ok=False)
                err = str(exc)
        return None, err

    common_fields = {"judge_id": args.judge_id, "judge_provider": args.judge_provider, "judge_model": model,
                     "rubric_sha256": jman["rubric_sha256"]}
    try:
        if args.mode in ("standalone", "both"):
            path = jdir / "standalone.jsonl"
            done = {(r["case_id"], r["arm"], r["repeat"]) for r in read_jsonl(path) if r.get("result")}
            todo = [k for k in gens if k not in done and (only_sa is None or k in only_sa)]
            rnd.shuffle(todo)
            print(f"standalone: {len(todo)} cần chấm")
            for i, key in enumerate(todo, 1):
                prompt = standalone_prompt(cases[key[0]], gens[key]["text"])
                res, err = judge(prompt, validate_standalone, "SA|" + "|".join(map(str, key)))
                append_jsonl(path, {"case_id": key[0], "arm": key[1], "repeat": key[2], "result": res, "error": err,
                                    "prompt_sha256": sha256_text(prompt), "ts_utc": now_utc(), **common_fields})
                print(f"  [{i}/{len(todo)}] {key} {'ERR ' + err[:80] if err else 'ok'}")

        if args.mode in ("pairwise", "both"):
            path = jdir / "pairwise.jsonl"
            done = {(r["case_id"], r["arm_a"], r["arm_b"], r["repeat"], r["order"]) for r in read_jsonl(path) if r.get("result")}
            todo = [(cid, a, b, rep, o) for (cid, arm, rep) in gens for a, b in PAIRS
                    if arm == a and (cid, b, rep) in gens for o in ("ab", "ba")]
            todo = [k for k in todo if k not in done and (only_pw is None or k in only_pw)]
            rnd.shuffle(todo)
            print(f"pairwise: {len(todo)} cần chấm")
            for i, (cid, a, b, rep, order) in enumerate(todo, 1):
                ta, tb = gens[(cid, a, rep)]["text"], gens[(cid, b, rep)]["text"]
                x, y = (ta, tb) if order == "ab" else (tb, ta)
                prompt = pairwise_prompt(cases[cid], x, y)
                res, err = judge(prompt, validate_pairwise, f"PW|{cid}|{a}|{b}|{rep}|{order}")
                if res:
                    to_arm = {"X": a if order == "ab" else b, "Y": b if order == "ab" else a, "TIE": "TIE"}
                    res["per_criterion_arm"] = {c: to_arm[v] for c, v in res["per_criterion"].items()}
                    res["overall_arm"] = to_arm[res["overall"]]
                append_jsonl(path, {"case_id": cid, "arm_a": a, "arm_b": b, "repeat": rep, "order": order,
                                    "result": res, "error": err, "prompt_sha256": sha256_text(prompt),
                                    "ts_utc": now_utc(), **common_fields})
                print(f"  [{i}/{len(todo)}] {cid} {a}-vs-{b} r{rep} {order} {'ERR ' + err[:80] if err else 'ok'}")
    except BudgetExceeded as exc:
        print(f"DỪNG: {exc}. Chạy lại cùng lệnh để tiếp tục từ checkpoint.")
    print(f"Tổng chi phí run (sinh + chấm): {ledger.spent:.4f} USD; số lần gọi chưa có giá: {ledger.unpriced_calls}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
