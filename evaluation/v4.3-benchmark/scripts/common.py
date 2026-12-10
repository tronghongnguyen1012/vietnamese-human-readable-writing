"""Shared helpers for the v4.3 readability benchmark (stdlib only)."""

from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = BENCH_DIR / "scripts"
REPO_ROOT = BENCH_DIR.parents[1]
RUNS_DIR = BENCH_DIR / "runs"
SKILL_REL = "skills/vietnamese-human-readable-writing"
SKILL_NAME = "vietnamese-human-readable-writing"

# Exact commits under test. Rules are identical; only the presentation differs.
ARMS: dict[str, str | None] = {
    "no_skill": None,
    "v4_2": "261236197850f86197814fd596e7cec72cb09cc3",  # main, ViWrite v4.2.0-beta
    "v4_3": "b2c32fbc195f5ecc8dbed73ff4a4db2e25c91eab",  # enhance/skill-readability, v4.3.0-beta
}

CRITERIA = ["clarity", "naturalness", "semantic_fidelity", "conciseness", "hallucination_control"]
HF_CODES = ["HF-1", "HF-2", "HF-3", "HF-4", "HF-5", "HF-6"]

# Execution stages. Integration (Antigravity) is manual: see integration-test.md.
STAGES = {
    "smoke": {"cases": ["B43-04", "B43-06"], "repeats": 1,
              "purpose": "Kiểm tra kết nối, tool, ghi log, chi phí. Không dùng để kết luận."},
    "pilot": {"split": "unseen_v43", "repeats": 1,
              "purpose": "Ước lượng độ dao động và chi phí trên 13 ca mới. Không dùng để kết luận."},
    "full": {"split": "all", "repeats": 3,
             "purpose": "Lượt chạy chính thức, dùng cho quy tắc kết luận."},
}

DRYRUN_PREFIX = "_dryrun-"


# ----------------------------------------------------------------------------- io
def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    # normalise line endings so CRLF checkouts hash the same as LF
    return sha256_text(path.read_text(encoding="utf-8").replace("\r\n", "\n"))


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------- git
def _git(*args: str) -> str:
    out = subprocess.run(["git", "-C", str(REPO_ROOT), *args], capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def git_show(commit: str, rel_path: str) -> str:
    return _git("show", f"{commit}:{rel_path}")


def git_ls(commit: str, rel_dir: str) -> list[str]:
    return [n for n in _git("ls-tree", "--name-only", f"{commit}:{rel_dir}").splitlines() if n.strip()]


def harness_state() -> dict:
    """Commit of the benchmark code itself, and whether the working tree is dirty."""
    try:
        head = _git("rev-parse", "HEAD").strip()
        dirty = bool(_git("status", "--porcelain", "--", str(BENCH_DIR.relative_to(REPO_ROOT))).strip())
    except Exception:
        head, dirty = None, None
    return {"harness_commit": head, "harness_dirty": dirty}


def runtime_info() -> dict:
    info = {"python": sys.version.split()[0], "platform": platform.platform()}
    for pkg in ("google-genai", "anthropic", "openai"):
        try:
            from importlib.metadata import version
            info[f"{pkg}_version"] = version(pkg)
        except Exception:
            info[f"{pkg}_version"] = None
    return info


# -------------------------------------------------------------------------- skill
def parse_frontmatter(skill_md: str) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", skill_md.replace("\r\n", "\n"), re.S)
    if not m:
        return {}
    fm, key, buf = {}, None, []
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if km:
            if key:
                fm[key] = " ".join(buf).strip()
            key, val = km.group(1), km.group(2).strip()
            buf = [] if val in (">-", ">", "|", "|-") else [val]
        elif key:
            buf.append(line.strip())
    if key:
        fm[key] = " ".join(buf).strip()
    return fm


def load_skill_snapshot(commit: str) -> dict:
    """SKILL.md and references/*.md exactly as stored at `commit`."""
    skill_md = git_show(commit, f"{SKILL_REL}/SKILL.md")
    refs = {
        f"references/{name}": git_show(commit, f"{SKILL_REL}/references/{name}")
        for name in git_ls(commit, f"{SKILL_REL}/references")
        if name.endswith(".md")
    }
    bundle_hash = sha256_text(skill_md + "".join(refs[k] for k in sorted(refs)))
    fm = parse_frontmatter(skill_md)
    return {"commit": commit, "skill_md": skill_md, "references": refs, "frontmatter": fm,
            "skill_sha256": sha256_text(skill_md), "bundle_sha256": bundle_hash}


# ------------------------------------------------------------------------ dataset
def load_dataset() -> list[dict]:
    return read_jsonl(BENCH_DIR / "dataset.jsonl")


def select_cases(stage: str | None, cases_arg: str = "", split: str = "") -> tuple[list[dict], int | None]:
    data = load_dataset()
    repeats = None
    if stage:
        cfg = STAGES[stage]
        repeats = cfg["repeats"]
        if "cases" in cfg:
            data = [c for c in data if c["id"] in cfg["cases"]]
        elif cfg.get("split") not in (None, "all"):
            data = [c for c in data if c["split"] == cfg["split"]]
    if split:
        data = [c for c in data if c["split"] == split]
    if cases_arg:
        wanted = set(cases_arg.split(","))
        data = [c for c in data if c["id"] in wanted]
    return data, repeats


def run_dir_for(run_id: str, dry_run: bool) -> Path:
    if dry_run and not run_id.startswith(DRYRUN_PREFIX):
        run_id = DRYRUN_PREFIX + run_id
    if not dry_run and run_id.startswith(DRYRUN_PREFIX):
        raise SystemExit(f"run id {run_id!r} is reserved for dry runs")
    return RUNS_DIR / run_id


_WORD = re.compile(r"[0-9A-Za-zÀ-ỹđĐ_]+", re.UNICODE)


def words(text: str) -> list[str]:
    return _WORD.findall(text.lower())
