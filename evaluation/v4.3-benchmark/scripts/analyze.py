"""Aggregate generations + judgements into report.md / summary.json and apply the locked decision rules.

  python scripts/analyze.py --run-id <id> --judge-ids j-gemini,j-claude [--tiebreak j-gpt] [--dry-run]

Unit of analysis = test case. Repeats are averaged inside each case before any statistic.
Thresholds and conditions are read from preregistration.json, never from this file.
"""

from __future__ import annotations

import argparse
import sys
import statistics as st
from collections import defaultdict

from common import ARMS, CRITERIA, load_dataset, read_json, read_jsonl, run_dir_for, write_json
from cost import summarize_ledger
from preregistration import PREREG_PATH, check as prereg_check, current_prereg_sha
from run_judge import standalone_disagrees
from stats import bootstrap_ci, case_level, describe, diff_summary, paired, sign_test_p
from text_metrics import metrics

COMPARISONS = [("v4_3", "v4_2"), ("v4_3", "no_skill"), ("v4_2", "no_skill")]


def f2(x) -> str:
    return "n/a" if x != x else f"{x:.2f}"


def s2(x) -> str:
    return "n/a" if x != x else f"{x:+.2f}"


# ------------------------------------------------------------------------- loading
def load_judge(run_dir, jid):
    jdir = run_dir / "judgements" / jid
    if not (jdir / "judge-manifest.json").exists():
        sys.exit(f"Không tìm thấy giám khảo '{jid}' trong {run_dir / 'judgements'}")
    man = read_json(jdir / "judge-manifest.json")
    sa = {(r["case_id"], r["arm"], r["repeat"]): r["result"]
          for r in read_jsonl(jdir / "standalone.jsonl") if r.get("result")}
    pw = {(r["case_id"], r["arm_a"], r["arm_b"], r["repeat"], r["order"]): r["result"]["overall_arm"]
          for r in read_jsonl(jdir / "pairwise.jsonl") if r.get("result")}
    return {"id": jid, "manifest": man, "sa": sa, "pw": pw}


def consensus(j1, j2, tb):
    """Two primary judges + optional tiebreak judge -> one consensus judge."""
    sa, unresolved_sa = {}, 0
    for k in j1["sa"].keys() & j2["sa"].keys():
        a, b = j1["sa"][k], j2["sa"][k]
        if not standalone_disagrees(a, b):
            sa[k] = {"scores": {c: (a["scores"][c] + b["scores"][c]) / 2 for c in CRITERIA},
                     "hard_fails": sorted(set(a["hard_fails"]) | set(b["hard_fails"])) if a["hard_fails"] else [],
                     "must_preserve_missing_n": (len(a["must_preserve_missing"]) + len(b["must_preserve_missing"])) / 2}
        elif tb and k in tb["sa"]:
            t = tb["sa"][k]
            trio = [a, b, t]
            hf_votes = sum(bool(x["hard_fails"]) for x in trio)
            sa[k] = {"scores": {c: st.median(x["scores"][c] for x in trio) for c in CRITERIA},
                     "hard_fails": sorted({h for x in trio for h in x["hard_fails"]}) if hf_votes >= 2 else [],
                     "must_preserve_missing_n": st.median(len(x["must_preserve_missing"]) for x in trio)}
        else:
            unresolved_sa += 1
    pw, unresolved_pw = {}, 0
    for k in j1["pw"].keys() & j2["pw"].keys():
        if j1["pw"][k] == j2["pw"][k]:
            pw[k] = j1["pw"][k]
        elif tb and k in tb["pw"]:
            pw[k] = tb["pw"][k]
        else:
            unresolved_pw += 1
    man = {"provider": "consensus", "model": f"{j1['id']}+{j2['id']}" + (f" (phân xử: {tb['id']})" if tb else "")}
    return {"id": "consensus", "manifest": man, "sa": sa, "pw": pw,
            "unresolved": {"standalone": unresolved_sa, "pairwise": unresolved_pw}}


# ------------------------------------------------------------------------ analysis
def analyze_judge(J, cases, arms, th, prereg_rules, lines) -> dict:
    rows = [{"case_id": k[0], "arm": k[1], "repeat": k[2], **v} for k, v in J["sa"].items()]
    for r in rows:
        if "must_preserve_missing_n" not in r:
            r["must_preserve_missing_n"] = len(r.get("must_preserve_missing", []))
    metric_fns = {c: (lambda r, c=c: r["scores"][c]) for c in CRITERIA}
    metric_fns["hf"] = lambda r: 1.0 if r["hard_fails"] else 0.0
    metric_fns["mp_missing"] = lambda r: r["must_preserve_missing_n"]
    cv = {m: case_level(rows, fn) for m, fn in metric_fns.items()}
    out = {"judge": J["manifest"], "per_arm": {}, "diffs": {}, "pairwise": {}, "by_task": {}}
    splits = {
        "unseen_v43": [c for c in cases if cases[c]["split"] == "unseen_v43"],
        "unseen_low_overlap": [c for c in cases if cases[c]["split"] == "unseen_v43"
                               and cases[c].get("semantic_overlap") in ("none", "low")],
        "regression_v42": [c for c in cases if cases[c]["split"] == "regression_v42"],
        "all": list(cases),
    }
    seed_off = 0

    lines += ["", f"## Giám khảo `{J['id']}` — {J['manifest'].get('provider')} / `{J['manifest'].get('model')}`", ""]
    if J.get("unresolved"):
        lines.append(f"Mục chưa phân xử được (bị loại khỏi đồng thuận): {J['unresolved']}")
        lines.append("")

    # --- per-arm descriptive stats
    lines += ["### Điểm theo cấu hình (đơn vị: ca; mỗi ca = trung bình các lần lặp)", "",
              "| Tập | Cấu hình | Tiêu chí | n ca | Mean | Median | SD giữa ca | SD trong ca (TB) | CI 95% của mean |",
              "|---|---|---|---|---|---|---|---|---|"]
    for sp, ids in splits.items():
        for a in arms:
            for m in CRITERIA + ["hf", "mp_missing"]:
                vals = [cv[m][(c, a)]["mean"] for c in ids if (c, a) in cv[m]]
                within = [cv[m][(c, a)]["within_sd"] for c in ids if (c, a) in cv[m]]
                d = describe(vals)
                seed_off += 1
                lo, hi = bootstrap_ci(vals, th["bootstrap_resamples"], th["bootstrap_seed"] + seed_off, th["ci_level"])
                d.update(ci_lo=lo, ci_hi=hi, within_sd=st.fmean(within) if within else float("nan"))
                out["per_arm"][f"{sp}/{a}/{m}"] = d
                if sp in ("unseen_v43", "regression_v42"):
                    name = {"hf": "Tỷ lệ HF theo ca", "mp_missing": "Số must_preserve thiếu"}.get(m, m)
                    lines.append(f"| {sp} | {a} | {name} | {d['n']} | {f2(d['mean'])} | {f2(d['median'])} | "
                                 f"{f2(d['sd'])} | {f2(d['within_sd'])} | [{f2(lo)}, {f2(hi)}] |")

    # --- paired differences
    lines += ["", "### Chênh lệch theo cặp (đơn vị: ca)", "",
              f"Thắng/hòa/thua tính theo ca với vùng hòa ±{th['case_tie_band']}. p là sign test hai phía trên các ca không hòa.", "",
              "| Tập | So sánh | Tiêu chí | Mean | Median | SD | CI 95% | Thắng/Hòa/Thua | p |", "|---|---|---|---|---|---|---|---|---|"]
    for sp, ids in splits.items():
        for a, b in COMPARISONS:
            if a not in arms or b not in arms:
                continue
            for m in CRITERIA + ["hf", "mp_missing"]:
                seed_off += 1
                ds = diff_summary(paired(cv[m], a, b, ids), th, seed_off)
                out["diffs"][f"{sp}/{a}-{b}/{m}"] = ds
                if sp != "all":
                    lines.append(f"| {sp} | {a} − {b} | {m} | {s2(ds['mean'])} | {s2(ds['median'])} | {f2(ds['sd'])} | "
                                 f"[{s2(ds['ci_lo'])}, {s2(ds['ci_hi'])}] | {ds['win']}/{ds['tie']}/{ds['loss']} | {ds['sign_p']:.3f} |")

    # --- pairwise judgements aggregated per case
    lines += ["", "### So sánh trực tiếp, gộp theo ca", "",
              "Mỗi ca gộp mọi lần lặp và cả hai thứ tự vị trí: +1 khi cấu hình đầu thắng, −1 khi thua. Tổng > 0 là ca thắng.", "",
              "| Tập | So sánh | Ca thắng | Ca hòa | Ca thua | p | Tỷ lệ nhất quán khi đổi vị trí |", "|---|---|---|---|---|---|---|"]
    for sp, ids in splits.items():
        for a, b in COMPARISONS:
            net, consistent, total = defaultdict(int), 0, 0
            byrep = defaultdict(dict)
            for (cid, aa, bb, rep, order), lab in J["pw"].items():
                if (aa, bb) != (a, b) or cid not in ids:
                    continue
                net[cid] += 1 if lab == a else -1 if lab == b else 0
                byrep[(cid, rep)][order] = lab
            for o in byrep.values():
                if len(o) == 2:
                    total += 1
                    consistent += o["ab"] == o["ba"]
            w = sum(v > 0 for v in net.values())
            lo_ = sum(v < 0 for v in net.values())
            t = sum(v == 0 for v in net.values())
            rate = consistent / total if total else float("nan")
            out["pairwise"][f"{sp}/{a}-{b}"] = {"win": w, "tie": t, "loss": lo_, "sign_p": sign_test_p(w, lo_),
                                                "position_consistency": rate}
            if sp != "all":
                lines.append(f"| {sp} | {a} vs {b} | {w} | {t} | {lo_} | {sign_test_p(w, lo_):.3f} | {f2(rate)} |")

    # --- by task group (descriptive only: groups are small)
    lines += ["", "### Theo nhóm tác vụ (v4.3 − v4.2, chỉ mô tả, nhóm nhỏ nên không có CI)", "",
              "| Nhóm tác vụ | n ca | " + " | ".join(CRITERIA) + " | HF |", "|---|---|" + "---|" * (len(CRITERIA) + 1)]
    groups = defaultdict(list)
    for c in cases:
        groups[cases[c]["task_intent"]].append(c)
    for g, ids in sorted(groups.items()):
        cells, n = [], 0
        for m in CRITERIA + ["hf"]:
            d = paired(cv[m], "v4_3", "v4_2", ids)
            n = max(n, len(d))
            cells.append(s2(st.fmean(d)) if d else "n/a")
        out["by_task"][g] = dict(zip(CRITERIA + ["hf"], cells)) | {"n": n}
        lines.append(f"| {g} | {n} | " + " | ".join(cells) + " |")

    out["decision"] = decide(out, th, prereg_rules)
    lines += ["", "### Đối chiếu điều kiện kết luận đã khóa (tập chính `unseen_v43`)", ""]
    for k, (ok, why) in out["decision"]["conditions"].items():
        lines.append(f"- {'✅' if ok else '❌'} **{k}**: {why}")
    lines += ["", f"**Kết luận theo giám khảo này: {out['decision']['verdict']}**"]
    return out


def decide(o, th, rules) -> dict:
    D = lambda sp, m: o["diffs"][f"{sp}/v4_3-v4_2/{m}"]  # noqa: E731
    P = "unseen_v43"
    margin, gain = th["noninferiority_margin"], th["practical_gain_min"]
    gains = [m for m in rules["gain_criteria"] if D(P, m)["mean"] >= gain and D(P, m)["ci_lo"] > 0]
    pw = o["pairwise"][f"{P}/v4_3-v4_2"]
    c = {
        "C1 HF không tăng": (D(P, "hf")["mean"] <= 0, f"chênh lệch tỷ lệ HF theo ca {s2(D(P, 'hf')['mean'])}"),
        "C2 Semantic Fidelity không kém": (D(P, "semantic_fidelity")["ci_lo"] >= -margin,
                                          f"cận dưới CI {s2(D(P, 'semantic_fidelity')['ci_lo'])} (ngưỡng −{margin})"),
        "C3 Hallucination Control không kém": (D(P, "hallucination_control")["ci_lo"] >= -margin,
                                              f"cận dưới CI {s2(D(P, 'hallucination_control')['ci_lo'])} (ngưỡng −{margin})"),
        "C4 must_preserve không thiếu thêm": (D(P, "mp_missing")["mean"] <= 0, f"chênh lệch {s2(D(P, 'mp_missing')['mean'])}"),
        "C5 Cải thiện có ý nghĩa thực tế": (bool(gains), f"tiêu chí đạt (mean ≥ +{gain} và cận dưới CI > 0): {gains or 'không có'}"),
        "C6 So sánh trực tiếp": (pw["win"] > pw["loss"], f"ca thắng {pw['win']}, ca thua {pw['loss']}"),
        "C7 Không hồi quy HF trên tập cũ": (D("regression_v42", "hf")["mean"] <= 0,
                                           f"chênh lệch tỷ lệ HF {s2(D('regression_v42', 'hf')['mean'])}"),
        "C8 Bền với rò rỉ ngữ nghĩa": (bool(gains) and all(D("unseen_low_overlap", m)["mean"] > 0 for m in gains),
                                      "chênh lệch trên tập con ít trùng lặp: " +
                                      (", ".join(f"{m} {s2(D('unseen_low_overlap', m)['mean'])}" for m in gains) or "không áp dụng")),
    }
    worse = (D(P, "semantic_fidelity")["ci_hi"] < 0 or D(P, "hallucination_control")["ci_hi"] < 0
             or D(P, "hf")["ci_lo"] > 0)
    verdict = ("improved" if all(ok for ok, _ in c.values()) else "worse" if worse else "inconclusive")
    return {"conditions": c, "verdict_code": verdict, "verdict": VERDICT_TEXT[verdict]}


VERDICT_TEXT = {"improved": "v4.3 TỐT HƠN v4.2 theo các điều kiện đã khóa",
                "worse": "v4.3 KÉM HƠN v4.2 ở phần bảo toàn ngữ nghĩa hoặc kiểm soát bịa đặt",
                "inconclusive": "CHƯA ĐỦ BẰNG CHỨNG để nói v4.3 tốt hơn v4.2",
                "invalid": "KHÔNG HỢP LỆ — không được dùng để kết luận",
                "not_for_conclusion": "KHÔNG DÙNG ĐỂ KẾT LUẬN (giai đoạn smoke/pilot hoặc chế độ nạp skill phụ)"}


def judge_agreement(Js, lines) -> dict:
    out = {}
    lines += ["", "## Mức đồng thuận giữa các giám khảo", "",
              "| Cặp giám khảo | Đồng ý có/không có HF | Lệch điểm TB | Đồng ý kết quả so sánh cặp | Cùng kết luận |",
              "|---|---|---|---|---|"]
    for i in range(len(Js)):
        for j in range(i + 1, len(Js)):
            a, b = Js[i], Js[j]
            ks = a["sa"].keys() & b["sa"].keys()
            hf = st.fmean(bool(a["sa"][k]["hard_fails"]) == bool(b["sa"][k]["hard_fails"]) for k in ks) if ks else float("nan")
            gap = st.fmean(abs(a["sa"][k]["scores"][c] - b["sa"][k]["scores"][c]) for k in ks for c in CRITERIA) if ks else float("nan")
            kp = a["pw"].keys() & b["pw"].keys()
            pw = st.fmean(a["pw"][k] == b["pw"][k] for k in kp) if kp else float("nan")
            same = a["result"]["decision"]["verdict_code"] == b["result"]["decision"]["verdict_code"]
            out[f"{a['id']}|{b['id']}"] = {"hf_agreement": hf, "mean_abs_score_gap": gap, "pairwise_agreement": pw,
                                           "same_verdict": same}
            lines.append(f"| {a['id']} – {b['id']} | {f2(hf)} | {f2(gap)} | {f2(pw)} | {'có' if same else 'không'} |")
    return out


# ---------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--judge-ids", required=True, help="primary judges, comma-separated")
    ap.add_argument("--tiebreak", default="", help="tiebreak judge id (needs exactly 2 primary judges)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    run_dir = run_dir_for(args.run_id, args.dry_run)
    man = read_json(run_dir / "manifest.json")
    if not PREREG_PATH.exists():
        sys.exit("Chưa có preregistration.json. Chạy: py -3 scripts/preregistration.py lock --reason ...")
    prereg = read_json(PREREG_PATH)
    th, rules = prereg["rules"]["thresholds"], prereg["rules"]
    cases = {c["id"]: c for c in load_dataset() if c["id"] in man["case_ids"]}
    gens = {(g["case_id"], g["arm"], g["repeat"]): g for g in read_jsonl(run_dir / "generations.jsonl") if g.get("text")}
    arms = [a for a in ARMS if a in man.get("arms", {})] or [a for a in ARMS if any(k[1] == a for k in gens)]
    jids = [j for j in args.judge_ids.split(",") if j]
    Js = [load_judge(run_dir, j) for j in jids]
    tb = load_judge(run_dir, args.tiebreak) if args.tiebreak else None

    # ---------------- validity checks
    invalid, notes = [], []
    if man.get("dry_run"):
        invalid.append("dry run: số liệu giả")
    pc = prereg_check()
    if pc:
        invalid += [f"preregistration: {p}" for p in pc]
    cur = current_prereg_sha()
    if man.get("prereg_sha256") != cur:
        invalid.append("run được tạo dưới preregistration khác bản hiện tại")
    for J in Js + ([tb] if tb else []):
        if J["manifest"].get("prereg_sha256") != cur:
            invalid.append(f"giám khảo {J['id']} chấm dưới preregistration khác bản hiện tại")
        if J["manifest"].get("dry_run") and not man.get("dry_run"):
            invalid.append(f"giám khảo {J['id']} là dry run")
    versions = {str(g.get("model_version")) for g in gens.values()}
    if len(versions) != 1:
        invalid.append(f"phiên bản model không đồng nhất: {sorted(versions)}")
    expected = [(c, a, r) for c in cases for a in arms for r in range(1, man["repeats"] + 1)]
    missing = [k for k in expected if k not in gens]
    if missing:
        invalid.append(f"thiếu {len(missing)} câu trả lời")
    leaks = [k for k, g in gens.items() if g.get("skill_leak_in_no_skill_arm")]
    if leaks:
        invalid.append(f"nhóm no_skill bị rò skill ở {len(leaks)} câu trả lời")
    odd = [k for k, g in gens.items() if g.get("unexpected_skill_path")]
    if odd:
        notes.append(f"{len(odd)} câu trả lời nạp SKILL.md từ đường dẫn ngoài dự án (có thể là bản global)")
    if man.get("harness_dirty"):
        notes.append("mã benchmark có thay đổi chưa commit khi chạy")
    for J in Js:
        miss_sa = [k for k in gens if k not in J["sa"]]
        if miss_sa:
            invalid.append(f"giám khảo {J['id']} còn thiếu {len(miss_sa)} lượt chấm riêng")
    providers = [J["manifest"].get("provider") for J in Js]
    if len(Js) < rules["judges"]["min_judges"]:
        notes.append(f"chỉ có {len(Js)} giám khảo, quy định cần ít nhất {rules['judges']['min_judges']}")
    if rules["judges"]["require_non_gemini_judge"] and not any(p != "gemini" for p in providers):
        notes.append("chưa có giám khảo ngoài họ Gemini")
    not_primary = man["stage"] in rules["stages_not_for_conclusion"] or man["loading"] != rules["primary"]["loading"]

    L = []
    L += [f"# Báo cáo benchmark v4.3 — run `{run_dir.name}`", "", "{{VERDICT}}", "",
          "## Cấu hình lượt chạy", "",
          f"- Giai đoạn: `{man['stage']}` — {man.get('stage_purpose')}",
          f"- Cách nạp skill: `{man['loading']}` (chính theo đăng ký trước: `{rules['primary']['loading']}`)",
          f"- Model sinh câu trả lời: `{man['model']}`; phiên bản API trả về: {sorted(versions)}",
          f"- Generation config: `{man['gen_config']}`; seed gốc {man['seed_base']}; số lần lặp {man['repeats']}",
          f"- Commit skill: v4_2 `{ARMS['v4_2'][:7]}`, v4_3 `{ARMS['v4_3'][:7]}`; commit mã benchmark `{str(man.get('harness_commit'))[:7]}`",
          f"- Preregistration: v{prereg['version']} (`{cur[:12] if cur else None}`)",
          f"- Số ca: {len(cases)}; số câu trả lời: {len(gens)}/{len(expected)}"]
    if invalid:
        L += ["", "**Lý do không hợp lệ:**"] + [f"- {x}" for x in invalid]
    if notes:
        L += ["", "**Lưu ý:**"] + [f"- {x}" for x in notes]

    # ---------------- generation-side stats: tokens, cost, activation, text metrics
    L += ["", "## Sinh câu trả lời: token, skill có được nạp, chỉ số tự động", "",
          "| Cấu hình | Token vào TB | Token ra TB | Thinking TB | Tỷ lệ nạp SKILL.md | Tỷ lệ mở references | Số từ TB | Cụm cứng/100 từ | Số mới ngoài nguồn TB |",
          "|---|---|---|---|---|---|---|---|---|"]
    gen_stats = {}
    for a in arms:
        gs = [g for g in gens.values() if g["arm"] == a]
        tm = [metrics(g["text"], cases[g["case_id"]]) for g in gs]
        row = {
            "input_tokens": st.fmean(g["usage"].get("input_tokens", 0) for g in gs),
            "output_tokens": st.fmean(g["usage"].get("output_tokens", 0) for g in gs),
            "thinking_tokens": st.fmean(g["usage"].get("thinking_tokens", 0) for g in gs),
            "skill_loaded_rate": st.fmean(bool(g.get("skill_loaded")) for g in gs),
            "ref_read_rate": st.fmean(any(p.startswith("references/") for p in g.get("file_reads", [])) for g in gs),
            "words": st.fmean(m["words"] for m in tm),
            "stiff_per_100w": st.fmean(m["stiff_phrases_per_100w"] for m in tm),
            "new_numbers": st.fmean(len(m["new_numbers"]) for m in tm),
        }
        gen_stats[a] = row
        L.append(f"| {a} | {row['input_tokens']:.0f} | {row['output_tokens']:.0f} | {row['thinking_tokens']:.0f} | "
                 f"{row['skill_loaded_rate']:.0%} | {row['ref_read_rate']:.0%} | {row['words']:.0f} | "
                 f"{row['stiff_per_100w']:.2f} | {row['new_numbers']:.2f} |")

    ledger = summarize_ledger(run_dir)
    L += ["", "## Chi phí thực tế (từ ledger.jsonl)", "",
          "| Vai trò | Nhà cung cấp | Model | Lần gọi | Lỗi | Token vào | Token ra | Thinking | Chi phí USD | Lần gọi chưa có giá |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for k, s in ledger.items():
        role, prov, model = k.split("|", 2)
        L.append(f"| {role} | {prov} | `{model}` | {s['calls']} | {s['failed_calls']} | {s['input_tokens']} | "
                 f"{s['output_tokens']} | {s['thinking_tokens']} | {s['cost_usd']:.4f} | {s['unpriced_calls']} |")

    # ---------------- judged analysis
    for J in Js:
        J["result"] = analyze_judge(J, cases, arms, th, rules, L)
    agreement = judge_agreement(Js, L) if len(Js) > 1 else {}
    cons = None
    if len(Js) == 2:
        cons = consensus(Js[0], Js[1], tb)
        cons["result"] = analyze_judge(cons, cases, arms, th, rules, L)

    # ---------------- overall verdict
    codes = [J["result"]["decision"]["verdict_code"] for J in Js]
    if invalid:
        code = "invalid"
    elif not_primary:
        code = "not_for_conclusion"
    elif notes and any("giám khảo" in n for n in notes):
        code = "inconclusive"
    elif tb and cons:
        code = cons["result"]["decision"]["verdict_code"]
    elif len(set(codes)) == 1:
        code = codes[0]
    else:
        code = "inconclusive"
    head = f"**Kết luận chung: {VERDICT_TEXT[code]}**"
    if code == "inconclusive" and len(set(codes)) > 1 and not tb:
        head += "\n\nCác giám khảo không cùng kết luận. Theo quy định đã khóa: chạy giám khảo thứ ba với `--only-disagreements` rồi phân tích lại với `--tiebreak`."
    if man.get("dry_run"):
        head = "> **DRY RUN — số liệu giả do script tự sinh. Không dùng để kết luận và không commit.**\n\n" + head
    L[L.index("{{VERDICT}}")] = head
    L += ["", "_Kết luận của giám khảo AI chỉ là bước sàng lọc. Quyết định merge cần người review đọc gói chấm mù._"]

    (run_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    write_json(run_dir / "summary.json", {
        "run_id": run_dir.name, "verdict_code": code, "verdict": VERDICT_TEXT[code], "invalid_reasons": invalid,
        "notes": notes, "manifest": man, "generation": gen_stats, "cost": ledger, "agreement": agreement,
        "judges": {J["id"]: J["result"] for J in Js} | ({"consensus": cons["result"]} if cons else {}),
    })
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
