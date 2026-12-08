"""Tool tanımlama yardımcısı.

Kullanım (agents/<ad>/tools.py içinde):

    from office.tools import tool

    @tool("Gelen kutusunda arar", {"sorgu": ("string", "aranacak kelime")}, required=["sorgu"])
    def mail_ara(ctx, sorgu: str):
        ...

İlk parametre her zaman ctx (Context). Tool adları yalnız harf, rakam ve _ içerir.
"""
from __future__ import annotations

from typing import Callable

TYPE_MAP = {"string", "integer", "number", "boolean", "array", "object"}


def tool(description: str, params: dict | None = None, required: list[str] | None = None):
    params = params or {}

    def deco(fn: Callable):
        props = {}
        for name, spec in params.items():
            typ, desc = spec[0], spec[1]
            if typ not in TYPE_MAP:
                raise ValueError(f"{fn.__name__}.{name}: bilinmeyen tip {typ}")
            p = {"type": typ, "description": desc}
            if typ == "array":
                p["items"] = {"type": spec[2] if len(spec) > 2 else "string"}
            props[name] = p
        fn._schema = {
            "type": "function",
            "function": {
                "name": fn.__name__,
                "description": description,
                "parameters": {"type": "object", "properties": props, "required": required or []},
            },
        }
        return fn

    return deco
