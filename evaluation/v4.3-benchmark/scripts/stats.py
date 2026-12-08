"""Statistics with the test case as the unit of analysis (stdlib only).

Repeats of the same case are averaged first; they are never treated as independent samples.
Confidence intervals come from a percentile bootstrap that resamples cases.
"""

from __future__ import annotations

import math
import random
import statistics as st
from collections import defaultdict

NAN = float("nan")


def describe(values: list[float]) -> dict:
    if not values:
        return {"n": 0, "mean": NAN, "median": NAN, "sd": NAN}
    return {"n": len(values), "mean": st.fmean(values), "median": st.median(values),
            "sd": st.stdev(values) if len(values) > 1 else 0.0}


def bootstrap_ci(values: list[float], resamples: int, seed: int, level: float = 0.95) -> tuple[float, float]:
    if not values:
        return NAN, NAN
    rnd = random.Random(seed)
    n = len(values)
    means = sorted(st.fmean(rnd.choices(values, k=n)) for _ in range(resamples))
    lo_i = int(((1 - level) / 2) * resamples)
    hi_i = int((1 - (1 - level) / 2) * resamples) - 1
    return means[lo_i], means[hi_i]


def case_level(rows: list[dict], value_fn) -> dict[tuple[str, str], dict]:
    """rows: items with case_id, arm, repeat. Returns (case, arm) -> {'mean', 'within_sd', 'n_repeats'}."""
    groups: dict[tuple[str, str], list[float]] = defaultdict(list)
    for r in rows:
        v = value_fn(r)
        if v is not None:
            groups[(r["case_id"], r["arm"])].append(float(v))
    return {k: {"mean": st.fmean(v), "within_sd": st.stdev(v) if len(v) > 1 else 0.0, "n_repeats": len(v)}
            for k, v in groups.items()}


def paired(case_vals: dict, a: str, b: str, case_ids: list[str]) -> list[float]:
    return [case_vals[(c, a)]["mean"] - case_vals[(c, b)]["mean"]
            for c in case_ids if (c, a) in case_vals and (c, b) in case_vals]


def wtl(diffs: list[float], tie_band: float) -> dict:
    return {"win": sum(d > tie_band for d in diffs), "tie": sum(abs(d) <= tie_band for d in diffs),
            "loss": sum(d < -tie_band for d in diffs)}


def sign_test_p(wins: int, losses: int) -> float:
    """Exact two-sided sign test on cases that are not ties."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def diff_summary(diffs: list[float], th: dict, seed_offset: int = 0) -> dict:
    d = describe(diffs)
    lo, hi = bootstrap_ci(diffs, th["bootstrap_resamples"], th["bootstrap_seed"] + seed_offset, th["ci_level"])
    w = wtl(diffs, th["case_tie_band"])
    return {**d, "ci_lo": lo, "ci_hi": hi, **w, "sign_p": sign_test_p(w["win"], w["loss"])}
