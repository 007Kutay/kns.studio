"""Skills: skills/<ad>/SKILL.md (frontmatter: name, description + talimat gövdesi).

Gerektiğinde yükleme (progressive disclosure): ajanın sistem prompt'una yalnız ad + açıklama girer.
Model işine yarayacağını düşündüğünde skill_yukle(ad) çağırır ve gövdeyi o zaman alır.
"""
from __future__ import annotations

import re
from pathlib import Path


def _ayristir(metin: str) -> tuple[dict, str]:
    m = re.match(r"(?s)^---\s*\n(.*?)\n---\s*\n(.*)$", metin)
    if not m:
        return {}, metin
    meta = {}
    for satir in m.group(1).splitlines():
        if ":" in satir:
            a, b = satir.split(":", 1)
            meta[a.strip()] = b.strip().strip('"')
    return meta, m.group(2).strip()


def skill_bul(kok: Path, ad: str) -> dict | None:
    f = kok / "skills" / ad / "SKILL.md"
    if not f.exists():
        return None
    meta, govde = _ayristir(f.read_text(encoding="utf-8"))
    ekler = sorted(p.name for p in f.parent.iterdir() if p.name != "SKILL.md")
    return {"ad": meta.get("name", ad), "aciklama": meta.get("description", ""), "govde": govde, "ek_dosyalar": ekler}


def katalog(kok: Path, adlar: list[str]) -> list[dict]:
    return [s for s in (skill_bul(kok, a) for a in adlar or []) if s]


SKILL_SEMASI = {
    "type": "function",
    "function": {
        "name": "skill_yukle",
        "description": "Listelenen bir skill'in tam talimatını yükler. Görev o skill'in alanına giriyorsa önce bunu çağır.",
        "parameters": {"type": "object", "properties": {"ad": {"type": "string", "description": "skill adı"}}, "required": ["ad"]},
    },
}
