"""Generate answers for every case under three arms on the SAME Gemini model.

Arms: no_skill | v4_2 | v4_3 (skill files pinned by commit, see common.ARMS).

Skill loading modes (--loading):
  inline    : SKILL.md is placed in the system instruction; references/ are readable via a tool.
              Isolates the effect of how SKILL.md is written. PRIMARY mode (see preregistration.json).
  discovery : like Antigravity, the system prompt only lists the skill's name + description; the model
              decides whether to read SKILL.md (and references) through the tool. Also exercises the
              description change in v4.3. SECONDARY mode.
no_skill gets no system instruction and no tool in both modes.

Examples
  python scripts/run_generation.py --stage smoke --run-id smoke-01 --model <id> --approve-paid-calls --max-cost-usd 1
  python scripts/run_generation.py --stage smoke --run-id smoke-01 --dry-run
Re-running with the same --run-id resumes from the last finished job (checkpoint).
"""

from __future__ import annotations

import argparse
import random

from common import (ARMS, BENCH_DIR, STAGES, append_jsonl, harness_state, load_skill_snapshot, now_utc,
                    read_json, read_jsonl, run_dir_for, runtime_info, select_cases, sha256_file, sha256_text,
                    write_json)
from cost import APPROVAL_FLAG, BudgetExceeded, Ledger, require_approval
from preregistration import current_prereg_sha, require_locked
from providers import TOOL_NAME, LLMClient

INLINE_WRAPPER = (
    "The following agent skill is installed and active for this conversation. Follow it.\n\n"
    "<skill>\n{skill}\n</skill>\n\n"
    "Files of this skill (for example references/...) can be opened with the tool " + TOOL_NAME + "(path)."
)
DISCOVERY_WRAPPER = (
    "You have access to the following agent skills. Each skill is a folder with a SKILL.md file.\n"
    "If a skill is relevant to the user's request, read its SKILL.md with the tool " + TOOL_NAME +
    "(path) before answering and follow it. Read other files of the skill only when SKILL.md says so.\n\n"
    "<skills>\n<skill name=\"{name}\">{description}</skill>\n</skills>"
)
LOCKED_MANIFEST_KEYS = ("stage", "loading", "provider", "model", "gen_config", "arms")


def parse_opt_float(v: str):
    return None if v.lower() == "none" else float(v)


def build_request(arm: str, snap: dict | None, loading: str) -> tuple[str | None, dict | None]:
    if snap is None:
        return None, None
    if loading == "inline":
        return INLINE_WRAPPER.format(skill=snap["skill_md"]), dict(snap["references"])
    fm = snap["frontmatter"]
    files = {"SKILL.md": snap["skill_md"], **snap["references"]}
    return DISCOVERY_WRAPPER.format(name=fm.get("name", ""), description=fm.get("description", "")), files


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--stage", choices=list(STAGES), required=True)
    ap.add_argument("--loading", choices=["inline", "discovery"], default="inline")
    ap.add_argument("--model", help="exact Gemini model id; required unless --dry-run")
    ap.add_argument("--temperature", type=parse_opt_float, default=None, help="'none' = model default")
    ap.add_argument("--top-p", type=parse_opt_float, default=None)
    ap.add_argument("--max-output-tokens", type=int, default=None)
    ap.add_argument("--thinking-budget", type=int, default=None)
    ap.add_argument("--seed", type=int, default=20261208)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--cases", default="", help="restrict to these case ids (debugging)")
    ap.add_argument("--max-cost-usd", type=float, default=None, help="stop before total run cost exceeds this")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument(APPROVAL_FLAG, dest="approved", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    require_approval(args.dry_run, args.approved)
    require_locked(args.dry_run)
    if not args.dry_run and not args.model:
        ap.error("--model is required for real runs")
    model = args.model or "dry-run-gemini"

    run_dir = run_dir_for(args.run_id, args.dry_run)
    cases, repeats = select_cases(args.stage, args.cases)
    arms = [a for a in args.arms.split(",") if a]
    snaps = {a: load_skill_snapshot(ARMS[a]) for a in arms if ARMS[a]}
    gen_config = {"temperature": args.temperature, "top_p": args.top_p,
                  "max_output_tokens": args.max_output_tokens, "thinking_budget": args.thinking_budget}

    manifest = {
        "run_id": run_dir.name, "stage": args.stage, "stage_purpose": STAGES[args.stage]["purpose"],
        "loading": args.loading, "provider": "gemini", "model": model, "gen_config": gen_config,
        "seed_base": args.seed, "repeats": repeats, "dry_run": args.dry_run,
        "arms": {a: ({"commit": ARMS[a], "skill_sha256": snaps[a]["skill_sha256"],
                      "bundle_sha256": snaps[a]["bundle_sha256"]} if ARMS[a] else None) for a in arms},
        "case_ids": [c["id"] for c in cases],
        "dataset_sha256": sha256_file(BENCH_DIR / "dataset.jsonl"),
        "prereg_sha256": current_prereg_sha(),
        "wrapper_sha256": sha256_text(INLINE_WRAPPER if args.loading == "inline" else DISCOVERY_WRAPPER),
        "created_utc": now_utc(), **harness_state(), **runtime_info(),
    }
    mpath = run_dir / "manifest.json"
    if mpath.exists():
        old = read_json(mpath)
        diff = [k for k in LOCKED_MANIFEST_KEYS if old.get(k) != manifest.get(k)]
        if diff:
            raise SystemExit(f"Run {run_dir.name} đã tồn tại với cấu hình khác ở {diff}. Dùng --run-id mới.")
    else:
        write_json(mpath, manifest)

    out = run_dir / "generations.jsonl"
    done = {(r["case_id"], r["arm"], r["repeat"]) for r in read_jsonl(out) if r.get("text")}
    jobs = [(c, a, r) for c in cases for a in arms for r in range(1, repeats + 1) if (c["id"], a, r) not in done]
    random.Random(args.seed).shuffle(jobs)  # interleave arms so drift over time hits all arms equally

    ledger = Ledger(run_dir, args.max_cost_usd, args.max_calls, args.dry_run)
    ledger.assert_priced([model])
    client = LLMClient("gemini", model, gen_config, dry_run=args.dry_run)
    print(f"[{run_dir.name}] stage={args.stage} loading={args.loading} model={model}: "
          f"{len(jobs)} jobs, {len(done)} done, spent so far {ledger.spent:.4f} USD")

    for i, (case, arm, rep) in enumerate(jobs, 1):
        system, files = build_request(arm, snaps.get(arm), args.loading)
        seed = args.seed + rep
        try:
            ledger.check_before_call(model, (system or "") + case["prompt"])
        except BudgetExceeded as exc:
            print(f"DỪNG: {exc}. Chạy lại cùng --run-id để tiếp tục từ checkpoint.")
            break
        try:
            res, err = client.generate(case["prompt"], system=system, files=files, seed=seed), None
        except Exception as exc:
            res, err = {"text": None, "usage": {}}, str(exc)
        cost = ledger.record("generation", "gemini", model, res.get("usage", {}),
                             f"{case['id']}|{arm}|{rep}", ok=err is None)
        reads = res.get("file_reads", [])
        append_jsonl(out, {
            "case_id": case["id"], "arm": arm, "repeat": rep, "stage": args.stage, "loading": args.loading,
            "provider": "gemini", "model": model, "model_version": res.get("model_version"),
            "gen_config": gen_config, "seed": seed,
            "arm_commit": ARMS[arm], "skill_sha256": snaps[arm]["skill_sha256"] if arm in snaps else None,
            "bundle_sha256": snaps[arm]["bundle_sha256"] if arm in snaps else None,
            "system_sha256": sha256_text(system) if system else None,
            "prompt_sha256": sha256_text(case["prompt"]),
            "text": res.get("text"), "file_reads": reads,
            "skill_loaded": (arm in snaps) and (args.loading == "inline" or "SKILL.md" in reads),
            "usage": res.get("usage", {}), "cost_usd": cost, "latency_s": res.get("latency_s"),
            "attempts": res.get("attempts"), "turns": res.get("turns"), "error": err,
            "ts_utc": now_utc(), **harness_state(),
        })
        print(f"  [{i}/{len(jobs)}] {case['id']} {arm} r{rep} "
              f"{'ERR ' + err[:100] if err else 'ok'} reads={reads} cost={cost}")
    print(f"Tổng chi phí run: {ledger.spent:.4f} USD; số lần gọi chưa có giá: {ledger.unpriced_calls}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
