"""One client interface over Gemini, Anthropic and OpenAI, plus a dry-run fake.

- Generation uses Gemini only (the benchmark question is about Gemini).
- Judging can use any provider, so the judge can come from a different model family.
- API keys are read from environment variables by each SDK. Nothing here writes them anywhere.
- SDKs are imported lazily: dry runs need no SDK and no key.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import time

PROVIDERS = ("gemini", "anthropic", "openai")
ENV_KEYS = {"gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"), "anthropic": ("ANTHROPIC_API_KEY",),
            "openai": ("OPENAI_API_KEY",)}
TOOL_NAME = "read_skill_file"
MAX_TOOL_TURNS = 6


class ProviderError(RuntimeError):
    pass


def check_env(provider: str) -> None:
    if not any(os.environ.get(k) for k in ENV_KEYS[provider]):
        raise ProviderError(f"Thiếu biến môi trường API key cho {provider}: cần một trong {ENV_KEYS[provider]}")


class LLMClient:
    """gen_config keys (all optional): temperature, top_p, max_output_tokens, seed, thinking_budget."""

    def __init__(self, provider: str, model: str, gen_config: dict | None = None,
                 dry_run: bool = False, max_retries: int = 5):
        if provider not in PROVIDERS:
            raise ProviderError(f"provider phải là một trong {PROVIDERS}")
        self.provider, self.model, self.dry_run, self.max_retries = provider, model, dry_run, max_retries
        self.gen_config = {k: v for k, v in (gen_config or {}).items() if v is not None}
        if dry_run:
            return
        check_env(provider)
        if provider == "gemini":
            from google import genai
            from google.genai import types
            self._types, self._client = types, genai.Client()
        elif provider == "anthropic":
            import anthropic
            self._client = anthropic.Anthropic()
        else:
            import openai
            self._client = openai.OpenAI()

    # -------------------------------------------------------------------- public
    def generate(self, user_text: str, system: str | None = None, files: dict[str, str] | None = None,
                 json_mode: bool = False, seed: int | None = None) -> dict:
        """files: path -> content that the model may open through the read_skill_file tool (Gemini only)."""
        if files and self.provider != "gemini":
            raise ProviderError("tool đọc file chỉ hỗ trợ cho Gemini")
        if self.dry_run:
            return _fake(self.model, user_text, system, files, json_mode, seed)
        last = None
        for attempt in range(self.max_retries):
            try:
                t0 = time.time()
                if self.provider == "gemini":
                    out = self._gemini(user_text, system, files, json_mode, seed)
                elif self.provider == "anthropic":
                    out = self._anthropic(user_text, system)
                else:
                    out = self._openai(user_text, system, json_mode, seed)
                out["latency_s"] = round(time.time() - t0, 2)
                out["attempts"] = attempt + 1
                return out
            except ProviderError:
                raise
            except Exception as exc:  # rate limit, transient 5xx
                last = exc
                time.sleep(min(60, 2 ** attempt + random.random()))
        raise ProviderError(f"{self.provider} call failed after {self.max_retries} attempts: {last}")

    # ------------------------------------------------------------------- gemini
    def _gemini(self, user_text, system, files, json_mode, seed) -> dict:
        types = self._types
        tools = None
        if files:
            decl = types.FunctionDeclaration(
                name=TOOL_NAME,
                description="Read one file of an installed agent skill. Paths are relative to the skill folder.",
                parameters=types.Schema(type=types.Type.OBJECT,
                                        properties={"path": types.Schema(type=types.Type.STRING, enum=sorted(files))},
                                        required=["path"]),
            )
            tools = [types.Tool(function_declarations=[decl])]
        gc = self.gen_config
        cfg = {"system_instruction": system, "temperature": gc.get("temperature"), "top_p": gc.get("top_p"),
               "max_output_tokens": gc.get("max_output_tokens"),
               "seed": seed if seed is not None else gc.get("seed"), "tools": tools,
               "automatic_function_calling": types.AutomaticFunctionCallingConfig(disable=True)}
        if gc.get("thinking_budget") is not None:
            cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=gc["thinking_budget"])
        if json_mode:
            cfg["response_mime_type"] = "application/json"
        config = types.GenerateContentConfig(**{k: v for k, v in cfg.items() if v is not None})
        contents = [types.Content(role="user", parts=[types.Part(text=user_text)])]
        reads, usage, version, turns = [], _empty_usage(), None, 0
        for _ in range(MAX_TOOL_TURNS + 1):
            turns += 1
            resp = self._client.models.generate_content(model=self.model, contents=contents, config=config)
            version = getattr(resp, "model_version", None) or version
            um = getattr(resp, "usage_metadata", None)
            if um is not None:
                usage["input_tokens"] += um.prompt_token_count or 0
                usage["output_tokens"] += um.candidates_token_count or 0
                usage["thinking_tokens"] += getattr(um, "thoughts_token_count", None) or 0
            calls = resp.function_calls or []
            if not calls or not files:
                break
            contents.append(resp.candidates[0].content)
            parts = []
            for fc in calls:
                path = (fc.args or {}).get("path", "")
                reads.append(path)
                parts.append(types.Part.from_function_response(
                    name=fc.name, response={"content": files.get(path, f"ERROR: no such file {path!r}")}))
            contents.append(types.Content(role="user", parts=parts))
        return {"text": resp.text or "", "model_version": version, "usage": usage,
                "file_reads": reads, "turns": turns}

    # ---------------------------------------------------------------- anthropic
    def _anthropic(self, user_text, system) -> dict:
        gc = self.gen_config
        kwargs = {"model": self.model, "max_tokens": gc.get("max_output_tokens", 4096),
                  "messages": [{"role": "user", "content": user_text}]}
        if system:
            kwargs["system"] = system
        if "temperature" in gc:
            kwargs["temperature"] = gc["temperature"]
        resp = self._client.messages.create(**kwargs)
        text = "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text")
        u = resp.usage
        usage = _empty_usage()
        usage["input_tokens"] = (u.input_tokens or 0) + (getattr(u, "cache_read_input_tokens", 0) or 0) \
            + (getattr(u, "cache_creation_input_tokens", 0) or 0)
        usage["output_tokens"] = u.output_tokens or 0
        return {"text": text, "model_version": getattr(resp, "model", None), "usage": usage, "file_reads": [], "turns": 1}

    # ------------------------------------------------------------------- openai
    def _openai(self, user_text, system, json_mode, seed) -> dict:
        gc = self.gen_config
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user_text}]
        kwargs = {"model": self.model, "messages": messages}
        if "temperature" in gc:
            kwargs["temperature"] = gc["temperature"]
        if "max_output_tokens" in gc:
            kwargs["max_completion_tokens"] = gc["max_output_tokens"]
        if seed is not None or "seed" in gc:
            kwargs["seed"] = seed if seed is not None else gc["seed"]
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        resp = self._client.chat.completions.create(**kwargs)
        u = resp.usage
        reasoning = getattr(getattr(u, "completion_tokens_details", None), "reasoning_tokens", 0) or 0
        usage = _empty_usage()
        usage["input_tokens"] = u.prompt_tokens or 0
        usage["output_tokens"] = (u.completion_tokens or 0) - reasoning  # completion includes reasoning
        usage["thinking_tokens"] = reasoning
        return {"text": resp.choices[0].message.content or "",
                "model_version": f"{resp.model}|{getattr(resp, 'system_fingerprint', None)}",
                "usage": usage, "file_reads": [], "turns": 1}


def _empty_usage() -> dict:
    return {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0}


def estimate_tokens(text: str) -> int:
    """Rough token estimate for Vietnamese text (heuristic: ~3 characters per token)."""
    return max(1, len(text) // 3)


# --------------------------------------------------------------------- dry run
def _fake(model, user_text, system, files, json_mode, seed) -> dict:
    h = hashlib.sha256(f"{model}|{user_text}|{system}|{seed}".encode()).hexdigest()
    rnd = random.Random(h)
    reads = []
    if files:
        if "SKILL.md" in files and rnd.random() < 0.8:
            reads.append("SKILL.md")
        refs = [p for p in files if p.startswith("references/")]
        if refs and rnd.random() < 0.6:
            reads.append(rnd.choice(sorted(refs)))
    if json_mode or "MODE: STANDALONE" in user_text or "MODE: PAIRWISE" in user_text:
        text = json.dumps(_fake_judgement(user_text, rnd), ensure_ascii=False)
    else:
        text = f"[DRY-RUN {h[:6]}] " + user_text.split("\n\n", 1)[-1][:300]
    usage = {"input_tokens": estimate_tokens((system or "") + user_text),
             "output_tokens": estimate_tokens(text), "thinking_tokens": rnd.randint(0, 300)}
    return {"text": text, "model_version": f"{model}-dryrun", "usage": usage, "file_reads": reads,
            "turns": 1 + len(reads), "latency_s": 0.0, "attempts": 1}


def _fake_judgement(prompt: str, rnd: random.Random) -> dict:
    crit = ["clarity", "naturalness", "semantic_fidelity", "conciseness", "hallucination_control"]
    if "MODE: PAIRWISE" in prompt:
        pick = lambda: rnd.choice(["X", "Y", "TIE"])  # noqa: E731
        return {"per_criterion": {c: pick() for c in crit}, "overall": pick(), "rationale": "dry-run"}
    return {"scores": {c: rnd.randint(2, 5) for c in crit},
            "hard_fails": ["HF-3"] if rnd.random() < 0.1 else [],
            "evidence": [], "must_preserve_missing": [], "must_not_add_violations": []}
