"""Estimate calls, tokens and cost of a stage BEFORE running it. Makes no API call.

Token counts are a heuristic (~3 characters per token for Vietnamese) and output length is an
assumption you can change. Treat the result as an order of magnitude, then compare with the real
numbers in ledger.jsonl after the smoke test.

  python scripts/estimate_cost.py --stage smoke --model <gemini-id> --judge-models <id1>,<id2>
"""

from __future__ import annotations

import argparse

from common import ARMS, STAGES, load_skill_snapshot, select_cases
from cost import cost_usd, load_pricing, price_for
from providers import estimate_tokens
from run_generation import DISCOVERY_WRAPPER, INLINE_WRAPPER
from run_judge import PAIRS, RUBRIC, case_block


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=list(STAGES), required=True)
    ap.add_argument("--loading", choices=["inline", "discovery"], default="inline")
    ap.add_argument("--model", default="", help="Gemini generation model id (for pricing lookup)")
    ap.add_argument("--judge-models", default="", help="comma-separated judge model ids")
    ap.add_argument("--est-output-tokens", type=int, default=1200, help="assumed answer length")
    ap.add_argument("--est-thinking-tokens", type=int, default=0, help="assumed thinking tokens per call")
    ap.add_argument("--est-judge-output-tokens", type=int, default=700)
    args = ap.parse_args()

    cases, repeats = select_cases(args.stage)
    snaps = {a: load_skill_snapshot(c) for a, c in ARMS.items() if c}
    pricing = load_pricing()
    gen = {"calls": 0, "input": 0, "output": 0, "thinking": 0}
    for case in cases:
        p = estimate_tokens(case["prompt"])
        for arm in ARMS:
            for _ in range(repeats):
                gen["calls"] += 1
                if arm == "no_skill":
                    inp, turns = p, 1
                else:
                    s = snaps[arm]
                    ref = max(estimate_tokens(t) for t in s["references"].values())
                    if args.loading == "inline":  # turn 1 + one reference read
                        base = estimate_tokens(INLINE_WRAPPER.format(skill=s["skill_md"])) + p
                        inp, turns = 2 * base + ref, 2
                    else:  # list -> read SKILL.md -> read one reference
                        base = estimate_tokens(DISCOVERY_WRAPPER) + p
                        sk = estimate_tokens(s["skill_md"])
                        inp, turns = 3 * base + 2 * sk + ref, 3
                gen["input"] += inp
                gen["output"] += args.est_output_tokens
                gen["thinking"] += args.est_thinking_tokens * turns
    n_gen = gen["calls"]
    answer = args.est_output_tokens
    block = sum(estimate_tokens(RUBRIC + case_block(c)) for c in cases) / max(1, len(cases))
    sa_calls = n_gen
    pw_calls = len(cases) * repeats * len(PAIRS) * 2
    judge = {"calls": sa_calls + pw_calls,
             "input": int(sa_calls * (block + answer) + pw_calls * (block + 2 * answer)),
             "output": (sa_calls + pw_calls) * args.est_judge_output_tokens, "thinking": 0}

    print(f"Giai đoạn {args.stage}: {len(cases)} ca × {len(ARMS)} cấu hình × {repeats} lần lặp; nạp skill: {args.loading}")
    print("(Ước tính heuristic: ~3 ký tự/token; độ dài câu trả lời giả định "
          f"{args.est_output_tokens} token; thinking giả định {args.est_thinking_tokens} token/lượt)\n")

    def show(label, d, model):
        price = price_for(model, pricing) if model else None
        c = cost_usd({"input_tokens": d["input"], "output_tokens": d["output"], "thinking_tokens": d["thinking"]}, price)
        cost = f"{c:.4f} USD (thấp {c * 0.5:.4f} – cao {c * 2:.4f})" if c is not None else "chưa có giá trong pricing.json"
        print(f"- {label} [{model or 'chưa chỉ định model'}]: {d['calls']} lần gọi, ~{d['input']:,} token vào, "
              f"~{d['output']:,} token ra, ~{d['thinking']:,} thinking → {cost}")

    show("Sinh câu trả lời (Gemini)", gen, args.model)
    for jm in [j for j in args.judge_models.split(",") if j] or [""]:
        show("Chấm (mỗi giám khảo)", judge, jm)
    print("\nGợi ý: đặt --max-cost-usd khi chạy thật; ledger.jsonl ghi chi phí thực tế của từng lần gọi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
