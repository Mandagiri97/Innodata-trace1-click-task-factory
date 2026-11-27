"""Thin cached OpenAI wrapper. Only module that touches the network."""
from __future__ import annotations
import hashlib, json, os
from pathlib import Path
from . import config


def complete(system: str, user: str, *, temperature: float = 0.2, json_mode: bool = True) -> str:
    model = os.getenv("OPENAI_MODEL") or config.OPENAI_MODEL
    if not model:
        raise RuntimeError("Set OPENAI_MODEL (and OPENAI_API_KEY) in .env")
    key = hashlib.sha256(json.dumps([model, system, user, temperature, json_mode, config.SEED]).encode()).hexdigest()
    cache = config.RESULTS_DIR / ".llm_cache" / f"{key}.json"
    if cache.exists():
        return json.loads(cache.read_text())["text"]
    from openai import OpenAI  # imported lazily so offline tests need no SDK
    kwargs = dict(model=model, temperature=temperature, seed=config.SEED,
                  messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    text = OpenAI().chat.completions.create(**kwargs).choices[0].message.content or ""
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"model": model, "system": system[:200], "text": text}))
    return text
