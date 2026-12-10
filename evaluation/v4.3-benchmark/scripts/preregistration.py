"""Lock the decision rules, thresholds and judged materials BEFORE any real run.

preregistration.json stores the rules plus SHA-256 hashes of every file that can change a verdict.
analyze.py refuses to issue a verdict when a hash no longer matches, or when the run / judgements were
produced under a different preregistration.

  python scripts/preregistration.py lock --reason "Khóa lần đầu, trước mọi lượt chạy thật"
  python scripts/preregistration.py check
"""

from __future__ import annotations

import argparse
import sys

from common import BENCH_DIR, now_utc, read_json, sha256_file, write_json

PREREG_PATH = BENCH_DIR / "preregistration.json"
LOCKED_FILES = ["dataset.jsonl", "new-cases.json", "skill-example-catalog.json", "rubric-5c.md",
                "scripts/common.py", "scripts/providers.py", "scripts/run_generation.py",
                "scripts/run_judge.py", "scripts/analyze.py", "scripts/stats.py", "scripts/text_metrics.py"]

RULES = {
    "primary": {"stage": "full", "split": "unseen_v43", "loading": "inline",
                "comparison": "v4_3 vs v4_2"},
    "unit_of_analysis": ("Đơn vị phân tích là test case. Điểm của mỗi (ca, cấu hình) là trung bình các lần lặp. "
                         "Các lần lặp trên cùng một ca KHÔNG được coi là mẫu độc lập. Khoảng tin cậy dùng bootstrap "
                         "lấy mẫu lại theo ca."),
    "thresholds": {
        "practical_gain_min": 0.30,
        "noninferiority_margin": 0.25,
        "case_tie_band": 0.25,
        "ci_level": 0.95,
        "bootstrap_resamples": 10000,
        "bootstrap_seed": 7,
    },
    "gain_criteria": ["clarity", "naturalness", "conciseness"],
    "preservation_criteria": ["semantic_fidelity", "hallucination_control"],
    "conditions_for_improved": [
        "C1 Bảo toàn HF: tỷ lệ HF theo ca của v4.3 không cao hơn v4.2 (chênh lệch điểm <= 0).",
        "C2 Bảo toàn Semantic Fidelity: cận dưới CI 95% của (v4.3 - v4.2) >= -0.25.",
        "C3 Bảo toàn Hallucination Control: cận dưới CI 95% của (v4.3 - v4.2) >= -0.25.",
        "C4 Bảo toàn must_preserve: số mục must_preserve bị thiếu (trung bình theo ca) của v4.3 không cao hơn v4.2.",
        "C5 Cải thiện có ý nghĩa thực tế: ít nhất một tiêu chí trong gain_criteria có chênh lệch trung bình >= +0.30 "
        "VÀ cận dưới CI 95% > 0.",
        "C6 So sánh trực tiếp: số ca v4.3 thắng > số ca v4.3 thua (gộp các lần lặp và hai thứ tự vị trí trong từng ca).",
        "C7 Không hồi quy: trên tập regression_v42, tỷ lệ HF theo ca của v4.3 không cao hơn v4.2.",
        "C8 Độ bền với rò rỉ ngữ nghĩa: trên tập con unseen có semantic_overlap none/low, chênh lệch ở tiêu chí đạt C5 "
        "vẫn > 0.",
    ],
    "verdicts": {
        "improved": "Mọi giám khảo hợp lệ (hoặc kết quả đồng thuận sau phân xử) đều thỏa C1–C8.",
        "worse": "Có giám khảo cho thấy cận trên CI của Semantic Fidelity hoặc Hallucination Control < 0, "
                 "hoặc tỷ lệ HF theo ca của v4.3 cao hơn v4.2 với cận dưới CI > 0.",
        "inconclusive": "Mọi trường hợp còn lại, kể cả khi các giám khảo không thống nhất mà chưa phân xử.",
        "invalid": "Dry run, phiên bản model không đồng nhất giữa các cấu hình, thiếu dữ liệu, "
                   "hoặc file đã khóa bị thay đổi.",
    },
    "judges": {
        "min_judges": 2,
        "require_non_gemini_judge": True,
        "disagreement": ("Khi hai giám khảo khác kết luận: chạy giám khảo thứ ba chỉ trên các mục bất đồng "
                         "(run_judge.py --only-disagreements) rồi tổng hợp đồng thuận (analyze.py --tiebreak)."),
    },
    "stages_not_for_conclusion": ["smoke", "pilot"],
    "change_policy": ("Không sửa rubric, ngưỡng hoặc điều kiện kết luận sau khi đã xem kết quả của lượt pilot/full. "
                      "Sau smoke test chỉ được sửa lỗi kỹ thuật, phải khóa lại kèm lý do; mọi lượt chạy trước đó "
                      "tự động không còn hợp lệ để kết luận."),
}


def file_hashes() -> dict:
    return {f: sha256_file(BENCH_DIR / f) for f in LOCKED_FILES}


def current_prereg_sha() -> str | None:
    return sha256_file(PREREG_PATH) if PREREG_PATH.exists() else None


def check() -> list[str]:
    if not PREREG_PATH.exists():
        return ["preregistration.json chưa tồn tại"]
    pre = read_json(PREREG_PATH)
    problems = []
    if pre.get("rules") != RULES:
        problems.append("quy tắc trong preregistration.py khác với bản đã khóa")
    for f, h in file_hashes().items():
        if pre["files"].get(f) != h:
            problems.append(f"{f} đã thay đổi sau khi khóa")
    return problems


def require_locked(dry_run: bool) -> None:
    """Real (paid) runs need a valid lock; dry runs only warn."""
    problems = check()
    if not problems:
        return
    msg = "Preregistration chưa hợp lệ:\n- " + "\n- ".join(problems)
    if dry_run:
        print("[cảnh báo dry run] " + msg)
        return
    sys.exit(msg + "\nKhông chạy thật khi điều kiện kết luận chưa được khóa.")


def lock(reason: str) -> None:
    history = read_json(PREREG_PATH).get("history", []) if PREREG_PATH.exists() else []
    history.append({"locked_utc": now_utc(), "reason": reason})
    write_json(PREREG_PATH, {"version": len(history), "rules": RULES, "files": file_hashes(), "history": history})
    print(f"Đã khóa preregistration v{len(history)}: {PREREG_PATH}")


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    lk = sub.add_parser("lock")
    lk.add_argument("--reason", required=True)
    sub.add_parser("check")
    args = ap.parse_args()
    if args.cmd == "lock":
        lock(args.reason)
        return 0
    problems = check()
    print("PASS" if not problems else "FAIL\n- " + "\n- ".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
