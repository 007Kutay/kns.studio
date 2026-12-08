"""Ders kaydı tool'ları. Gerçek entegrasyon: yerel dosya sistemi.
Transkript klasörü office.yaml -> klasorler.videolar (kendi Pusula/Whisper klasörünü gösterebilirsin)."""
from __future__ import annotations

import re

from office.tools import tool


def _meta(metin: str) -> dict:
    m = re.match(r"(?s)^---\n(.*?)\n---\n", metin)
    if not m:
        return {}
    return dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line) | {}


def _klasor(ctx):
    return ctx.klasor("videolar")


@tool("Klasördeki ders kayıtlarını (transkriptleri) en yeniden eskiye listeler.", {"ders": ("string", "ders adı/kodu filtresi, boş = hepsi")})
def videolari_listele(ctx, ders: str = ""):
    k = _klasor(ctx)
    if not k.exists():
        return {"hata": f"klasör yok: {k}"}
    liste = []
    for f in k.glob("*.md"):
        meta = {a.strip(): b.strip() for a, b in _meta(f.read_text(encoding="utf-8")).items()}
        if ders and ders.lower() not in (f.stem + " " + meta.get("ders", "")).lower():
            continue
        liste.append({"dosya": f.name, "ders": meta.get("ders", ""), "hafta": meta.get("hafta", ""),
                      "konu": meta.get("konu", ""), "tarih": meta.get("tarih", ""), "sure_dk": meta.get("sure_dk", "")})
    for f in k.glob("*.txt"):  # Whisper çıktısı gibi düz metinler
        liste.append({"dosya": f.name, "ders": "", "konu": "", "tarih": ""})
    liste.sort(key=lambda x: x.get("tarih", ""), reverse=True)
    return {"kayitlar": liste}


@tool("Bir kaydın transkriptini okur.", {"dosya": ("string", "dosya adı (videolari_listele'den)")}, required=["dosya"])
def transkript_oku(ctx, dosya: str):
    f = _klasor(ctx) / dosya
    if not f.exists() or f.parent.resolve() != _klasor(ctx).resolve():
        return {"hata": "dosya bulunamadı"}
    return {"dosya": dosya, "metin": f.read_text(encoding="utf-8")[:20000]}


@tool("Kaydın özetini ders notu olarak kaydeder.", {"dosya": ("string", "kaynak transkript dosyası"), "ozet": ("string", "Markdown özet")}, required=["dosya", "ozet"])
def ozet_kaydet(ctx, dosya: str, ozet: str):
    yol = ctx.cikti("ders_notlari", dosya.rsplit(".", 1)[0] + "_ozet.md")
    yol.write_text(ozet, encoding="utf-8")
    return {"kaydedildi": str(yol)}


@tool("Kaydedilmiş özetleri listeler.", {})
def ozetleri_listele(ctx):
    k = ctx.cikti("ders_notlari", "x").parent
    return {"ozetler": sorted(f.name for f in k.glob("*_ozet.md"))}
