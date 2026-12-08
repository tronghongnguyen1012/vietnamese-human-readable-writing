"""Aggregate generations + judgements into report.md and summary.json, and apply the
pre-registered decision rule (see README.md, "Quy tắc kết luận").

Usage: python scripts/analyze.py --run-id <name> --judge-ids <id1>[,<id2>]
"""

from __future__ import annotations

import argparse
import json
import random
import statistics as st
from collections import defaultdict

from common import ARMS, BENCH_DIR, CRITERIA, load_dataset, read_jsonl, write_json
from text_metrics import metrics

COMPARISONS = [("v4_3", "v4_2"), ("v4_3", "no_skill"), ("v4_2", "no_skill")]
SPLITS = ["all", "unseen_v43", "regression_v42"]
NONINF_MARGIN = 0.25  # on the 1-5 scale
BOOT = 10000


def boot_ci(diffs: list[float], seed: int = 7) -> tuple[float, float, float]:
    if not diffs:
        return (float("nan"),) * 3
    rnd = random.Random(seed)
    n = len(diffs)
    means = sorted(st.fmean(rnd.choices(diffs, k=n)) for _ in range(BOOT))
    return st.fmean(diffs), means[int(0.025 * BOOT)], means[int(0.975 * BOOT) - 1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--judge-ids", required=True)
    args = ap.parse_args()
    run_dir = BENCH_DIR / "runs" / args.run_id
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    cases = {c["id"]: c for c in load_dataset()}
    gens = [g for g in read_jsonl(run_dir / "generations.jsonl") if g.get("text")]
    gens = list({(g["case_id"], g["arm"], g["repeat"]): g for g in gens}.values())
    arms = [a for a in ARMS if any(g["arm"] == a for g in gens)]
    judge_ids = args.judge_ids.split(",")

    summary: dict = {"run_id": args.run_id, "dry_run": manifest.get("dry_run"), "model": manifest.get("model"),
                     "judges": {}, "generation": {}}
    lines: list[str] = []
    if manifest.get("dry_run"):
        lines += ["> **DRY RUN — số liệu giả do script tự sinh. Không dùng để kết luận.**", ""]
    lines += [f"# Kết quả benchmark v4.3 — run `{args.run_id}`", "",
              f"- Mô hình sinh câu trả lời: `{manifest.get('model')}`, temperature: `{manifest.get('temperature')}`, "
              f"số lần lặp mỗi ca: {manifest.get('repeats')}"]

    # ---- generation sanity: same model version for every arm
    versions = defaultdict(set)
    for g in gens:
        versions[g["arm"]].add(g.get("model_version"))
    all_versions = set().union(*versions.values()) if versions else set()
    same_version = len(all_versions) == 1
    summary["generation"]["model_versions"] = {a: sorted(map(str, v)) for a, v in versions.items()}
    summary["generation"]["same_model_version_all_arms"] = same_version
    lines.append(f"- Phiên bản mô hình trả về: {sorted(map(str, all_versions))} "
                 f"→ {'cùng một phiên bản cho cả 3 cấu hình' if same_version else '**KHÔNG cùng phiên bản, kết quả không hợp lệ**'}")
    missing = [(c, a, r) for c in cases for a in arms for r in range(1, manifest["repeats"] + 1)
               if not any(g["case_id"] == c and g["arm"] == a and g["repeat"] == r for g in gens)]
    summary["generation"]["missing_jobs"] = len(missing)
    lines.append(f"- Số câu trả lời: {len(gens)}; còn thiếu: {len(missing)}")

    # ---- reference reads + text metrics
    lines += ["", "## Chỉ số tự động (chỉ để tham khảo)", "",
              "| Cấu hình | Tỷ lệ mở file tham chiếu | Số từ TB | Từ/câu TB | Cụm cứng /100 từ | Số mới không có trong nguồn (TB) |",
              "|---|---|---|---|---|---|"]
    tm = defaultdict(list)
    for g in gens:
        m = metrics(g["text"], cases[g["case_id"]])
        m["read_any_ref"] = bool(g.get("reference_reads"))
        tm[g["arm"]].append(m)
    summary["text_metrics"] = {}
    for a in arms:
        ms = tm[a]
        row = {"ref_read_rate": st.fmean(m["read_any_ref"] for m in ms),
               "words": st.fmean(m["words"] for m in ms),
               "avg_words_per_sentence": st.fmean(m["avg_words_per_sentence"] for m in ms),
               "stiff_per_100w": st.fmean(m["stiff_phrases_per_100w"] for m in ms),
               "new_numbers": st.fmean(len(m["new_numbers"]) for m in ms)}
        summary["text_metrics"][a] = row
        lines.append(f"| {a} | {row['ref_read_rate']:.0%} | {row['words']:.0f} | {row['avg_words_per_sentence']:.1f} | "
                     f"{row['stiff_per_100w']:.2f} | {row['new_numbers']:.2f} |")

    verdicts = []
    for jid in judge_ids:
        jdir = run_dir / "judgements" / jid
        jm = json.loads((jdir / "judge-manifest.json").read_text(encoding="utf-8"))
        sa = [r for r in read_jsonl(jdir / "standalone.jsonl") if r.get("result")]
        sa = list({(r["case_id"], r["arm"], r["repeat"]): r for r in sa}.values())
        pw = [r for r in read_jsonl(jdir / "pairwise.jsonl") if r.get("result")]
        js: dict = {"judge_model": jm.get("judge_model")}
        lines += ["", f"## Giám khảo `{jid}` (`{jm.get('judge_model')}`)", ""]

        # case-level means (average over repeats)
        per_case = defaultdict(lambda: defaultdict(list))  # (case, arm) -> criterion -> [scores]
        for r in sa:
            for c in CRITERIA:
                per_case[(r["case_id"], r["arm"])][c].append(r["result"]["scores"][c])
        case_mean = {k: {c: st.fmean(v[c]) for c in CRITERIA} for k, v in per_case.items()}

        lines += ["### Điểm trung bình (thang 1–5, trung bình theo ca)", "",
                  "| Tập | Cấu hình | " + " | ".join(CRITERIA) + " | Tỷ lệ có HF |", "|---|---|" + "---|" * (len(CRITERIA) + 1)]
        js["means"] = {}
        for sp in SPLITS:
            ids = [c for c in cases if sp == "all" or cases[c]["split"] == sp]
            for a in arms:
                vals = {c: [case_mean[(i, a)][c] for i in ids if (i, a) in case_mean] for c in CRITERIA}
                hf = [bool(r["result"]["hard_fails"]) for r in sa if r["arm"] == a and r["case_id"] in ids]
                row = {c: (st.fmean(v) if v else float("nan")) for c, v in vals.items()}
                row["hf_rate"] = st.fmean(hf) if hf else float("nan")
                js["means"][f"{sp}/{a}"] = row
                lines.append(f"| {sp} | {a} | " + " | ".join(f"{row[c]:.2f}" for c in CRITERIA) + f" | {row['hf_rate']:.0%} |")

        lines += ["", "### Chênh lệch theo cặp (trung bình, khoảng tin cậy 95% bootstrap theo ca)", "",
                  "| Tập | So sánh | " + " | ".join(CRITERIA) + " |", "|---|---|" + "---|" * len(CRITERIA)]
        js["diffs"] = {}
        for sp in SPLITS:
            ids = [c for c in cases if sp == "all" or cases[c]["split"] == sp]
            for a, b in COMPARISONS:
                cells = []
                for c in CRITERIA:
                    d = [case_mean[(i, a)][c] - case_mean[(i, b)][c] for i in ids
                         if (i, a) in case_mean and (i, b) in case_mean]
                    m, lo, hi = boot_ci(d)
                    js["diffs"][f"{sp}/{a}-{b}/{c}"] = {"mean": m, "lo": lo, "hi": hi, "n_cases": len(d)}
                    cells.append(f"{m:+.2f} [{lo:+.2f}, {hi:+.2f}]")
                lines.append(f"| {sp} | {a} − {b} | " + " | ".join(cells) + " |")

        # pairwise with position consistency
        lines += ["", "### So sánh trực tiếp (mỗi cặp chấm 2 lần, đổi vị trí)", "",
                  "| So sánh | Thắng chắc | Thua chắc | Hòa | Không nhất quán khi đổi vị trí |", "|---|---|---|---|---|"]
        js["pairwise"] = {}
        grouped = defaultdict(dict)
        for r in pw:
            grouped[(r["case_id"], r["arm_a"], r["arm_b"], r["repeat"])][r["order"]] = r["result"]["overall_arm"]
        for a, b in COMPARISONS:
            w = l = t = inc = 0
            for (cid, aa, bb, rep), orders in grouped.items():
                if (aa, bb) != (a, b) or len(orders) < 2:
                    continue
                o1, o2 = orders["ab"], orders["ba"]
                if o1 == o2 == a:
                    w += 1
                elif o1 == o2 == b:
                    l += 1
                elif o1 == o2 == "TIE":
                    t += 1
                else:
                    inc += 1
            js["pairwise"][f"{a}-{b}"] = {"win": w, "loss": l, "tie": t, "inconsistent": inc}
            lines.append(f"| {a} vs {b} | {w} | {l} | {t} | {inc} |")

        # pre-registered rule (unseen split is primary; 'all' reported alongside)
        sp = "unseen_v43"
        d = lambda c: js["diffs"][f"{sp}/v4_3-v4_2/{c}"]  # noqa: E731
        hf43, hf42 = js["means"][f"{sp}/v4_3"]["hf_rate"], js["means"][f"{sp}/v4_2"]["hf_rate"]
        pwc = js["pairwise"].get("v4_3-v4_2", {"win": 0, "loss": 0})
        conds = {
            "1_hf_not_higher": hf43 <= hf42,
            "2_fidelity_noninferior": d("semantic_fidelity")["lo"] >= -NONINF_MARGIN,
            "3_hallucination_noninferior": d("hallucination_control")["lo"] >= -NONINF_MARGIN,
            "4_readability_gain": any(d(c)["lo"] > 0 for c in ("clarity", "naturalness", "conciseness")),
            "5_pairwise_wins_gt_losses": pwc["win"] > pwc["loss"],
        }
        worse = d("semantic_fidelity")["hi"] < 0 or d("hallucination_control")["hi"] < 0 or hf43 > hf42
        verdict = ("ĐỦ BẰNG CHỨNG v4.3 tốt hơn v4.2" if all(conds.values())
                   else "v4.3 KÉM HƠN v4.2 ở độ trung thành hoặc kiểm soát bịa đặt" if worse
                   else "CHƯA ĐỦ BẰNG CHỨNG để nói v4.3 tốt hơn v4.2")
        js["decision"] = {"split": sp, "conditions": conds, "verdict": verdict}
        verdicts.append((jid, verdict))
        lines += ["", f"### Quy tắc kết luận (tập `{sp}`)", ""] + \
                 [f"- {'✅' if ok else '❌'} {k}" for k, ok in conds.items()] + ["", f"**Kết luận của giám khảo này: {verdict}**"]
        summary["judges"][jid] = js

    if manifest.get("dry_run") or not same_version:
        overall = "KHÔNG KẾT LUẬN (dry run hoặc phiên bản mô hình không đồng nhất)"
    elif len({v for _, v in verdicts}) == 1:
        overall = verdicts[0][1]
    else:
        overall = "CHƯA ĐỦ BẰNG CHỨNG (các giám khảo không thống nhất)"
    summary["overall_verdict"] = overall
    lines[2:2] = [f"**Kết luận chung: {overall}**", ""]
    lines += ["", "_Kết luận chỉ là bước sàng lọc. Cần người review đọc gói chấm mù trước khi merge._"]

    (run_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_json(run_dir / "summary.json", summary)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
