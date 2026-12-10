"""Pricing, per-call cost ledger, budget limits, and the paid-call approval gate.

pricing.json is filled in by the person running the benchmark from each provider's official
price page. This repo ships it with null prices on purpose: no price is guessed here.
"""

from __future__ import annotations

from pathlib import Path

from common import BENCH_DIR, append_jsonl, now_utc, read_json, read_jsonl
from providers import estimate_tokens

PRICING_PATH = BENCH_DIR / "pricing.json"
APPROVAL_FLAG = "--approve-paid-calls"


class BudgetExceeded(RuntimeError):
    pass


def load_pricing() -> dict:
    return read_json(PRICING_PATH).get("models", {}) if PRICING_PATH.exists() else {}


def price_for(model: str, pricing: dict) -> dict | None:
    p = pricing.get(model)
    if not p or p.get("input_per_mtok") is None or p.get("output_per_mtok") is None:
        return None
    return p


def cost_usd(usage: dict, price: dict | None) -> float | None:
    if price is None:
        return None
    think_rate = price.get("thinking_per_mtok")
    if think_rate is None:  # most providers bill thinking/reasoning tokens as output
        think_rate = price["output_per_mtok"]
    return (usage.get("input_tokens", 0) * price["input_per_mtok"]
            + usage.get("output_tokens", 0) * price["output_per_mtok"]
            + usage.get("thinking_tokens", 0) * think_rate) / 1_000_000


def require_approval(dry_run: bool, approved: bool) -> None:
    if not dry_run and not approved:
        raise SystemExit(
            "Lần chạy này sẽ gọi API tính phí. Chạy lại với " + APPROVAL_FLAG +
            " khi đã được chấp thuận, hoặc dùng --dry-run để chạy thử miễn phí.")


class Ledger:
    """Append-only log of every model call in a run (generation and judging).

    Totals are recomputed from disk, so budgets keep working across restarts (checkpoint resume).
    """

    def __init__(self, run_dir: Path, max_cost_usd: float | None = None, max_calls: int | None = None,
                 dry_run: bool = False):
        self.path = run_dir / "ledger.jsonl"
        self.pricing = load_pricing()
        self.max_cost_usd, self.max_calls, self.dry_run = max_cost_usd, max_calls, dry_run
        rows = read_jsonl(self.path)
        self.calls = len(rows)
        self.spent = sum(r["cost_usd"] or 0.0 for r in rows)
        self.unpriced_calls = sum(1 for r in rows if r["cost_usd"] is None)

    def assert_priced(self, models: list[str]) -> None:
        if self.dry_run:
            return
        if self.max_cost_usd is None:
            raise SystemExit("Chạy thật phải có --max-cost-usd (giới hạn ngân sách bằng USD).")
        missing = [m for m in models if price_for(m, self.pricing) is None]
        if missing:
            raise SystemExit(f"Đã đặt --max-cost-usd nhưng pricing.json chưa có giá cho: {missing}. "
                             "Điền giá từ trang giá chính thức trước khi chạy.")

    def check_before_call(self, model: str, est_input_text: str, est_output_tokens: int = 2000) -> None:
        if self.max_calls is not None and self.calls >= self.max_calls:
            raise BudgetExceeded(f"đạt giới hạn {self.max_calls} lần gọi")
        if self.max_cost_usd is None:
            return
        est = cost_usd({"input_tokens": estimate_tokens(est_input_text), "output_tokens": est_output_tokens},
                       price_for(model, self.pricing)) or 0.0
        if self.spent + est > self.max_cost_usd:
            raise BudgetExceeded(f"đã chi {self.spent:.4f} USD, lần gọi tiếp theo ước tính {est:.4f} USD "
                                 f"sẽ vượt ngân sách {self.max_cost_usd} USD")

    def record(self, role: str, provider: str, model: str, usage: dict, key: str, ok: bool) -> float | None:
        c = None if self.dry_run else cost_usd(usage, price_for(model, self.pricing))
        append_jsonl(self.path, {"ts_utc": now_utc(), "role": role, "provider": provider, "model": model,
                                 "key": key, "ok": ok, "dry_run": self.dry_run, **{f"usage_{k}": v for k, v in usage.items()},
                                 "cost_usd": c})
        self.calls += 1
        self.spent += c or 0.0
        self.unpriced_calls += c is None
        return c


def summarize_ledger(run_dir: Path) -> dict:
    rows = read_jsonl(run_dir / "ledger.jsonl")
    out: dict = {}
    for r in rows:
        k = f"{r['role']}|{r['provider']}|{r['model']}"
        s = out.setdefault(k, {"calls": 0, "failed_calls": 0, "input_tokens": 0, "output_tokens": 0,
                               "thinking_tokens": 0, "cost_usd": 0.0, "unpriced_calls": 0})
        s["calls"] += 1
        s["failed_calls"] += not r["ok"]
        for t in ("input_tokens", "output_tokens", "thinking_tokens"):
            s[t] += r.get(f"usage_{t}", 0) or 0
        if r["cost_usd"] is None:
            s["unpriced_calls"] += 1
        else:
            s["cost_usd"] += r["cost_usd"]
    return out
