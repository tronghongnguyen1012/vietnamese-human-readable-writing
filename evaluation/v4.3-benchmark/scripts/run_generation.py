"""Generate answers for every case under three arms on the SAME Gemini model.

Arms
  no_skill : user prompt only, no system instruction, no tools
  v4_2     : SKILL.md from commit ARMS['v4_2'] as system instruction + reference-file tool
  v4_3     : SKILL.md from commit ARMS['v4_3'] as system instruction + reference-file tool
The wrapper text around SKILL.md is identical for v4_2 and v4_3; only the skill files differ.

Usage
  python scripts/run_generation.py --model <gemini-model-id> --run-id <name> [--repeats 3]
  python scripts/run_generation.py --dry-run --run-id dryrun
Re-running with the same --run-id resumes and skips finished (case, arm, repeat) jobs.
"""

from __future__ import annotations

import argparse
import platform
import random
import sys
from datetime import datetime, timezone

from common import ARMS, BENCH_DIR, append_jsonl, load_dataset, load_skill_snapshot, read_jsonl, sha256_text, write_json
from gemini_client import TOOL_NAME, GeminiClient

SKILL_WRAPPER = (
    "The following agent skill is installed and active for this conversation. Follow it.\n\n"
    "<skill>\n{skill}\n</skill>\n\n"
    "Files under ./references/ can be opened with the tool " + TOOL_NAME + "(filename)."
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", help="exact Gemini model id; required unless --dry-run")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--temperature", type=float, default=None,
                    help="leave unset to use the model default; whatever is used is recorded")
    ap.add_argument("--seed", type=int, default=20261208, help="job-order shuffle seed and base API seed")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--cases", default="", help="comma-separated case ids (default: all)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not args.dry_run and not args.model:
        ap.error("--model is required for real runs")
    model = args.model or "dry-run-model"

    run_dir = BENCH_DIR / "runs" / args.run_id
    out_path = run_dir / "generations.jsonl"
    cases = load_dataset()
    if args.cases:
        wanted = set(args.cases.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    arms = [a for a in args.arms.split(",") if a]
    snapshots = {a: load_skill_snapshot(ARMS[a]) for a in arms if ARMS[a]}

    manifest_path = run_dir / "manifest.json"
    if not manifest_path.exists():
        write_json(manifest_path, {
            "run_id": args.run_id,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "dry_run": args.dry_run,
            "model": model,
            "temperature": args.temperature,
            "repeats": args.repeats,
            "seed": args.seed,
            "arms": {a: ({"commit": ARMS[a], "skill_sha256": snapshots[a]["skill_sha256"],
                          "bundle_sha256": snapshots[a]["bundle_sha256"]} if ARMS[a] else None) for a in arms},
            "dataset_sha256": sha256_text((BENCH_DIR / "dataset.jsonl").read_text(encoding="utf-8")),
            "case_ids": [c["id"] for c in cases],
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "google_genai_version": _sdk_version(),
            "skill_wrapper": SKILL_WRAPPER,
        })

    done = {(r["case_id"], r["arm"], r["repeat"]) for r in read_jsonl(out_path) if r.get("text") is not None}
    jobs = [(c, a, r) for c in cases for a in arms for r in range(1, args.repeats + 1)
            if (c["id"], a, r) not in done]
    random.Random(args.seed).shuffle(jobs)  # interleave arms so drift over time hits all arms equally
    client = GeminiClient(model, args.temperature, dry_run=args.dry_run)

    print(f"{len(jobs)} jobs to run ({len(done)} already done) -> {out_path}")
    for i, (case, arm, rep) in enumerate(jobs, 1):
        snap = snapshots.get(arm)
        system = SKILL_WRAPPER.format(skill=snap["skill_md"]) if snap else None
        refs = snap["references"] if snap else None
        try:
            res = client.generate(case["prompt"], system_instruction=system, ref_files=refs,
                                  seed=args.seed + rep)
            err = None
        except Exception as exc:  # keep going; failed jobs are retried on the next run
            res, err = {"text": None}, str(exc)
        append_jsonl(out_path, {
            "case_id": case["id"], "arm": arm, "repeat": rep, "model": model,
            "model_version": res.get("model_version"), "text": res.get("text"),
            "reference_reads": res.get("reference_reads", []), "usage": res.get("usage", {}),
            "latency_s": res.get("latency_s"), "error": err,
            "ts_utc": datetime.now(timezone.utc).isoformat(),
        })
        print(f"[{i}/{len(jobs)}] {case['id']} {arm} r{rep} {'ERR ' + err[:80] if err else 'ok'}")
    return 0


def _sdk_version() -> str | None:
    try:
        from importlib.metadata import version
        return version("google-genai")
    except Exception:
        return None


if __name__ == "__main__":
    raise SystemExit(main())
