"""Build a blind packet for human review: per case, the 3 arms' answers (one repeat) under
shuffled labels A/B/C, a CSV score sheet, and a separate key file to open only after scoring.

Usage: python scripts/make_blind_packet.py --run-id <name> [--repeat 1]
Then after filling human-scores.csv: python scripts/make_blind_packet.py --run-id <name> --unblind
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import statistics as st
from collections import defaultdict

from common import CRITERIA, load_dataset, read_jsonl, run_dir_for, write_json

LABELS = ["A", "B", "C"]


def build(run_dir, repeat: int, seed: int) -> None:
    gens = {(g["case_id"], g["arm"], g["repeat"]): g for g in read_jsonl(run_dir / "generations.jsonl") if g.get("text")}
    pdir = run_dir / "blind-packet"
    pdir.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(seed)
    key, md = {}, ["# Gói chấm mù", "",
                   "Chấm theo [rubric-5c.md](../../../rubric-5c.md). Điền điểm vào `human-scores.csv`. "
                   "**Không mở `key.json` trước khi chấm xong.**", ""]
    rows = []
    for case in load_dataset():
        arms = [a for a in ("no_skill", "v4_2", "v4_3") if (case["id"], a, repeat) in gens]
        if not arms:
            continue
        rnd.shuffle(arms)
        key[case["id"]] = dict(zip(LABELS, arms))
        md += [f"---", f"## {case['id']} — {case['category']}", "",
               f"**Người đọc:** {case['audience']}  ", f"**Mục đích:** {case['purpose']}", "",
               "**Phải giữ:**"] + [f"- {x}" for x in case["must_preserve"]]
        if case.get("must_not_add"):
            md += ["", "**Không được tự thêm:**"] + [f"- {x}" for x in case["must_not_add"]]
        md += ["", "<details><summary>Yêu cầu gốc</summary>", "", "```text", case["prompt"], "```", "</details>", ""]
        for lab, arm in zip(LABELS, arms):
            md += [f"### Câu trả lời {lab}", "", gens[(case["id"], arm, repeat)]["text"], ""]
            rows.append({"case_id": case["id"], "label": lab, **{c: "" for c in CRITERIA}, "hard_fail": "", "note": ""})
    (pdir / "packet.md").write_text("\n".join(md), encoding="utf-8")
    write_json(pdir / "key.json", {"repeat": repeat, "seed": seed, "key": key})
    with (pdir / "human-scores.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {pdir / 'packet.md'} ({len(key)} cases), human-scores.csv, key.json")


def unblind(run_dir) -> None:
    pdir = run_dir / "blind-packet"
    key = json.loads((pdir / "key.json").read_text(encoding="utf-8"))["key"]
    scores = defaultdict(lambda: defaultdict(list))
    hf = defaultdict(list)
    with (pdir / "human-scores.csv").open(encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            arm = key[r["case_id"]][r["label"]]
            for c in CRITERIA:
                if r[c].strip():
                    scores[arm][c].append(float(r[c]))
            hf[arm].append(bool(r["hard_fail"].strip()))
    print("| Cấu hình | " + " | ".join(CRITERIA) + " | Tỷ lệ HF |")
    print("|---|" + "---|" * (len(CRITERIA) + 1))
    for arm in ("no_skill", "v4_2", "v4_3"):
        vals = [f"{st.fmean(scores[arm][c]):.2f}" if scores[arm][c] else "n/a" for c in CRITERIA]
        rate = f"{st.fmean(hf[arm]):.0%}" if hf[arm] else "n/a"
        print(f"| {arm} | " + " | ".join(vals) + f" | {rate} |")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--seed", type=int, default=4242)
    ap.add_argument("--unblind", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    run_dir = run_dir_for(args.run_id, args.dry_run)
    unblind(run_dir) if args.unblind else build(run_dir, args.repeat, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
