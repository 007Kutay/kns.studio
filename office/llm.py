"""Sağlayıcıdan bağımsız model katmanı (LiteLLM).

- Model listesini sırayla dener (fallback).
- Anahtarı olmayan sağlayıcıyı atlar.
- only_local=True ise yalnız yerel (Ollama) modelleri kullanır (bütçe dolunca).
- Her çağrıyı trace fonksiyonuna bildirir: model, token, süre, $.
"""
from __future__ import annotations

import json
import os
import re
import time
from typing import Callable

import litellm

litellm.suppress_debug_info = True
litellm.drop_params = True  # sağlayıcının desteklemediği parametreleri sessizce at

PROVIDER_KEYS = {
    "gemini": "GEMINI_API_KEY",
    "groq": "GROQ_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "cohere": "COHERE_API_KEY",
    "cohere_chat": "COHERE_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "mistral": "MISTRAL_API_KEY",
}
LOCAL_PROVIDERS = {"ollama", "ollama_chat"}


class LLMError(RuntimeError):
    pass


def provider(model: str) -> str:
    return model.split("/", 1)[0]


def is_local(model: str) -> bool:
    return provider(model) in LOCAL_PROVIDERS


def available(model: str) -> bool:
    if is_local(model):
        return True
    key = PROVIDER_KEYS.get(provider(model))
    return bool(key and os.getenv(key))


def chat(
    models: list[str],
    messages: list[dict],
    tools: list[dict] | None = None,
    trace: Callable[..., None] | None = None,
    ajan: str = "?",
    only_local: bool = False,
):
    """Sırayla modelleri dener; ilk başarılı cevabı (message, model) olarak döndürür."""
    hatalar = []
    for model in models:
        if only_local and not is_local(model):
            hatalar.append(f"{model}: bütçe doldu, yalnız yerel model")
            continue
        if not available(model):
            hatalar.append(f"{model}: anahtar yok")
            continue
        kwargs = {"model": model, "messages": messages, "timeout": 90}
        if tools:
            kwargs["tools"] = tools
        if is_local(model):
            kwargs["api_base"] = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        t0 = time.time()
        try:
            resp = litellm.completion(**kwargs)
        except Exception as e:  # limit doldu, ağ hatası, model yok...
            hatalar.append(f"{model}: {type(e).__name__}: {str(e)[:150]}")
            continue
        sure = time.time() - t0
        try:
            maliyet = float(litellm.completion_cost(completion_response=resp) or 0.0)
        except Exception:
            maliyet = 0.0
        usage = getattr(resp, "usage", None)
        if trace:
            trace(
                ajan=ajan,
                model=model,
                giris=getattr(usage, "prompt_tokens", 0) or 0,
                cikis=getattr(usage, "completion_tokens", 0) or 0,
                sure=sure,
                maliyet=maliyet,
            )
        return resp.choices[0].message, model
    raise LLMError("Hiçbir model çalışmadı:\n  " + "\n  ".join(hatalar))


def extract_json(text: str) -> dict:
    """Model cevabındaki ilk JSON nesnesini çıkarır (```json bloklarını da tolere eder)."""
    if not text:
        raise ValueError("boş cevap")
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start == -1:
        raise ValueError("JSON bulunamadı")
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError("JSON kapanmadı")
