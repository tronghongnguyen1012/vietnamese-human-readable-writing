"""Shared helpers for the v4.3 readability benchmark (stdlib only)."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_DIR.parents[1]
SKILL_REL = "skills/vietnamese-human-readable-writing"

# Exact commits under test. Rules are identical; only the presentation differs.
ARMS: dict[str, str | None] = {
    "no_skill": None,
    "v4_2": "261236197850f86197814fd596e7cec72cb09cc3",  # main, ViWrite v4.2.0-beta
    "v4_3": "b2c32fbc195f5ecc8dbed73ff4a4db2e25c91eab",  # enhance/skill-readability, v4.3.0-beta
}

CRITERIA = ["clarity", "naturalness", "semantic_fidelity", "conciseness", "hallucination_control"]
HF_CODES = ["HF-1", "HF-2", "HF-3", "HF-4", "HF-5", "HF-6"]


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


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def git_show(commit: str, rel_path: str) -> str:
    out = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "show", f"{commit}:{rel_path}"],
        capture_output=True, check=True,
    )
    return out.stdout.decode("utf-8")


def git_ls(commit: str, rel_dir: str) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "ls-tree", "--name-only", f"{commit}:{rel_dir}"],
        capture_output=True, check=True,
    )
    return [n for n in out.stdout.decode("utf-8").splitlines() if n.strip()]


def load_skill_snapshot(commit: str) -> dict:
    """Return SKILL.md and references/*.md exactly as stored at `commit`."""
    skill_md = git_show(commit, f"{SKILL_REL}/SKILL.md")
    refs = {
        name: git_show(commit, f"{SKILL_REL}/references/{name}")
        for name in git_ls(commit, f"{SKILL_REL}/references")
        if name.endswith(".md")
    }
    bundle_hash = sha256_text(skill_md + "".join(refs[k] for k in sorted(refs)))
    return {"commit": commit, "skill_md": skill_md, "references": refs,
            "skill_sha256": sha256_text(skill_md), "bundle_sha256": bundle_hash}


def load_dataset() -> list[dict]:
    return read_jsonl(BENCH_DIR / "dataset.jsonl")


_WORD = re.compile(r"[0-9A-Za-zÀ-ỹđĐ_]+", re.UNICODE)


def words(text: str) -> list[str]:
    return _WORD.findall(text.lower())
