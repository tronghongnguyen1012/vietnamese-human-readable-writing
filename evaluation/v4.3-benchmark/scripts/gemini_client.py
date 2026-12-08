"""Thin wrapper over the google-genai SDK, with a reference-file tool and a dry-run fake.

Requires `pip install google-genai` and GEMINI_API_KEY (or GOOGLE_API_KEY) in the environment
for real runs. Dry runs need neither.
"""

from __future__ import annotations

import hashlib
import json
import random
import time

TOOL_NAME = "read_skill_reference"
MAX_TOOL_TURNS = 4


class GeminiClient:
    def __init__(self, model: str, temperature: float | None, seed: int | None = None,
                 dry_run: bool = False, max_retries: int = 5):
        self.model = model
        self.temperature = temperature
        self.seed = seed
        self.dry_run = dry_run
        self.max_retries = max_retries
        if not dry_run:
            from google import genai  # imported lazily so dry runs need no SDK
            from google.genai import types
            self._genai, self._types = genai, types
            self._client = genai.Client()

    # ------------------------------------------------------------------ public
    def generate(self, user_text: str, system_instruction: str | None = None,
                 ref_files: dict[str, str] | None = None, json_mode: bool = False,
                 seed: int | None = None) -> dict:
        if self.dry_run:
            return self._fake(user_text, system_instruction, ref_files, json_mode, seed)
        last_exc = None
        for attempt in range(self.max_retries):
            try:
                return self._real(user_text, system_instruction, ref_files, json_mode, seed)
            except Exception as exc:  # rate limits, transient 5xx
                last_exc = exc
                time.sleep(min(60, 2 ** attempt + random.random()))
        raise RuntimeError(f"Gemini call failed after {self.max_retries} attempts: {last_exc}")

    # ---------------------------------------------------------------- internal
    def _real(self, user_text, system_instruction, ref_files, json_mode, seed) -> dict:
        types = self._types
        tools = None
        if ref_files:
            decl = types.FunctionDeclaration(
                name=TOOL_NAME,
                description="Open one reference file of the active skill (files under ./references/).",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={"filename": types.Schema(type=types.Type.STRING, enum=sorted(ref_files))},
                    required=["filename"],
                ),
            )
            tools = [types.Tool(function_declarations=[decl])]
        cfg = dict(
            system_instruction=system_instruction,
            temperature=self.temperature,
            seed=seed if seed is not None else self.seed,
            tools=tools,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        if json_mode:
            cfg["response_mime_type"] = "application/json"
        config = types.GenerateContentConfig(**{k: v for k, v in cfg.items() if v is not None})

        contents = [types.Content(role="user", parts=[types.Part(text=user_text)])]
        reads: list[str] = []
        usage_total: dict[str, int] = {}
        model_version = None
        t0 = time.time()
        for _ in range(MAX_TOOL_TURNS + 1):
            resp = self._client.models.generate_content(model=self.model, contents=contents, config=config)
            model_version = getattr(resp, "model_version", None) or model_version
            _add_usage(usage_total, getattr(resp, "usage_metadata", None))
            calls = resp.function_calls or []
            if not calls or not ref_files:
                break
            contents.append(resp.candidates[0].content)
            parts = []
            for fc in calls:
                name = (fc.args or {}).get("filename", "")
                reads.append(name)
                body = ref_files.get(name, f"ERROR: unknown file {name!r}")
                parts.append(types.Part.from_function_response(name=fc.name, response={"content": body}))
            contents.append(types.Content(role="user", parts=parts))
        text = resp.text or ""
        return {"text": text, "model_version": model_version, "usage": usage_total,
                "reference_reads": reads, "latency_s": round(time.time() - t0, 2)}

    def _fake(self, user_text, system_instruction, ref_files, json_mode, seed) -> dict:
        h = hashlib.sha256(f"{user_text}|{system_instruction}|{seed}".encode()).hexdigest()
        rnd = random.Random(h)
        reads = [rnd.choice(sorted(ref_files))] if ref_files and rnd.random() < 0.6 else []
        if json_mode:
            text = json.dumps(_fake_judgement(user_text, rnd), ensure_ascii=False)
        else:
            base = user_text.split("\n\n", 1)[-1][:400]
            text = f"[DRY-RUN {h[:6]}] " + base
        return {"text": text, "model_version": f"{self.model}-dryrun", "usage": {"total_token_count": len(user_text) // 4},
                "reference_reads": reads, "latency_s": 0.0}


def _add_usage(total: dict, usage) -> None:
    if usage is None:
        return
    for key in ("prompt_token_count", "candidates_token_count", "thoughts_token_count", "total_token_count"):
        val = getattr(usage, key, None)
        if isinstance(val, int):
            total[key] = total.get(key, 0) + val


def _fake_judgement(prompt: str, rnd: random.Random) -> dict:
    crit = ["clarity", "naturalness", "semantic_fidelity", "conciseness", "hallucination_control"]
    if "MODE: PAIRWISE" in prompt:
        pick = lambda: rnd.choice(["X", "Y", "TIE"])  # noqa: E731
        return {"per_criterion": {c: pick() for c in crit}, "overall": pick(), "rationale": "dry-run"}
    return {"scores": {c: rnd.randint(2, 5) for c in crit},
            "hard_fails": ["HF-3"] if rnd.random() < 0.1 else [],
            "evidence": [], "must_preserve_missing": [], "must_not_add_violations": []}
