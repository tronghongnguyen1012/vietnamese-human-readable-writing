"""Tools for the manual Integration Test inside Antigravity (see integration-test.md).

  export  : write one arm's skill folder exactly as committed, to install project-locally
  prompts : write the prompts of a stage, plus an outputs template to fill in by hand
  import  : turn the filled template into a run that run_judge.py / analyze.py can read

  python scripts/integration_pack.py export --arm v4_3 --dest <project>/.agents/skills
  python scripts/integration_pack.py prompts --stage smoke --out <folder>
  python scripts/integration_pack.py import --run-id native-smoke-01 --stage smoke --file <filled.jsonl>
"""

from __future__ import annotations

import argparse
from pathlib import Path

from common import (ARMS, BENCH_DIR, SKILL_NAME, STAGES, append_jsonl, harness_state, load_skill_snapshot, now_utc,
                    read_jsonl, run_dir_for, runtime_info, select_cases, sha256_file, sha256_text, write_json)
from preregistration import current_prereg_sha


def export(arm: str, dest: Path) -> None:
    snap = load_skill_snapshot(ARMS[arm])
    root = dest / SKILL_NAME
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"{root} đã có nội dung. Xóa hoặc chọn thư mục khác để tránh trộn hai phiên bản.")
    (root / "references").mkdir(parents=True, exist_ok=True)
    (root / "SKILL.md").write_text(snap["skill_md"], encoding="utf-8")
    for rel, text in snap["references"].items():
        (root / rel).write_text(text, encoding="utf-8")
    print(f"Đã xuất {arm} (commit {ARMS[arm][:7]}, bundle {snap['bundle_sha256'][:12]}) vào {root}")


def prompts(stage: str, out: Path) -> None:
    cases, repeats = select_cases(stage)
    out.mkdir(parents=True, exist_ok=True)
    tmpl = out / "outputs-template.jsonl"
    if tmpl.exists():
        raise SystemExit(f"{tmpl} đã tồn tại")
    for c in cases:
        (out / f"{c['id']}.txt").write_text(c["prompt"], encoding="utf-8")
    for c in cases:
        for arm in ARMS:
            for r in range(1, repeats + 1):
                append_jsonl(tmpl, {"case_id": c["id"], "arm": arm, "repeat": r, "text": "",
                                    "model_label": "", "antigravity_version": "",
                                    "skill_md_read_path": "", "reference_read_paths": [],
                                    "other_skills_read": [], "new_conversation": True, "notes": ""})
    print(f"Đã ghi {len(cases)} đề bài và {tmpl.name} vào {out}")


def do_import(run_id: str, stage: str, src: Path, dry_run: bool = False) -> None:
    rows = read_jsonl(src)
    empty = [r for r in rows if not r.get("text", "").strip()]
    if empty:
        raise SystemExit(f"Còn {len(empty)} dòng chưa có câu trả lời (text rỗng).")
    labels = {r.get("model_label") for r in rows}
    if len(labels) != 1:
        raise SystemExit(f"model_label phải giống nhau cho mọi dòng, đang có: {labels}")
    run_dir = run_dir_for(run_id, dry_run=dry_run)
    if (run_dir / "generations.jsonl").exists():
        raise SystemExit(f"{run_dir} đã có dữ liệu")
    cases, repeats = select_cases(stage)
    snaps = {a: load_skill_snapshot(c) for a, c in ARMS.items() if c}
    write_json(run_dir / "manifest.json", {
        "run_id": run_dir.name, "stage": stage, "stage_purpose": STAGES[stage]["purpose"],
        "loading": "antigravity_native", "runtime": "antigravity_native", "provider": "gemini",
        "model": labels.pop(), "gen_config": "do Antigravity quyết định, không kiểm soát được",
        "seed_base": None, "repeats": repeats, "dry_run": dry_run,
        "arms": {a: ({"commit": ARMS[a], "bundle_sha256": snaps[a]["bundle_sha256"]} if ARMS[a] else None) for a in ARMS},
        "case_ids": [c["id"] for c in cases], "dataset_sha256": sha256_file(BENCH_DIR / "dataset.jsonl"),
        "prereg_sha256": current_prereg_sha(), "created_utc": now_utc(), "imported_from": src.name,
        **harness_state(), **runtime_info()})
    for r in rows:
        path = (r.get("skill_md_read_path") or "").replace("\\", "/")
        loaded = bool(path)
        wrong = loaded and r["arm"] != "no_skill" and f"/{SKILL_NAME}/SKILL.md" not in path
        append_jsonl(run_dir / "generations.jsonl", {
            "case_id": r["case_id"], "arm": r["arm"], "repeat": r["repeat"], "stage": stage,
            "loading": "antigravity_native", "provider": "gemini", "model": r["model_label"],
            "model_version": r["model_label"], "arm_commit": ARMS[r["arm"]],
            "prompt_sha256": sha256_text(next(c["prompt"] for c in cases if c["id"] == r["case_id"])),
            "text": r["text"], "file_reads": ([path] if path else []) + list(r.get("reference_read_paths", [])),
            "skill_loaded": loaded, "skill_leak_in_no_skill_arm": r["arm"] == "no_skill" and loaded,
            "unexpected_skill_path": wrong, "other_skills_read": r.get("other_skills_read", []),
            "antigravity_version": r.get("antigravity_version"), "usage": {}, "cost_usd": None,
            "notes": r.get("notes", ""), "ts_utc": now_utc()})
    leaks = [r for r in rows if r["arm"] == "no_skill" and r.get("skill_md_read_path")]
    print(f"Đã nhập {len(rows)} câu trả lời vào {run_dir}")
    if leaks:
        print(f"CẢNH BÁO: {len(leaks)} câu trả lời của no_skill có đọc SKILL.md — nhóm đối chứng bị rò skill.")


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--arm", choices=[a for a in ARMS if ARMS[a]], required=True)
    e.add_argument("--dest", type=Path, required=True)
    p = sub.add_parser("prompts")
    p.add_argument("--stage", choices=list(STAGES), required=True)
    p.add_argument("--out", type=Path, required=True)
    i = sub.add_parser("import")
    i.add_argument("--run-id", required=True)
    i.add_argument("--stage", choices=list(STAGES), required=True)
    i.add_argument("--file", type=Path, required=True)
    i.add_argument("--dry-run", action="store_true", help="kiểm thử với dữ liệu giả; ghi vào runs/_dryrun-*")
    args = ap.parse_args()
    if args.cmd == "export":
        export(args.arm, args.dest)
    elif args.cmd == "prompts":
        prompts(args.stage, args.out)
    else:
        do_import(args.run_id, args.stage, args.file, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
