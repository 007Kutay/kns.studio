"""Kalite denetimi tool'ları: taslaklar üzerinde kural tabanlı kontroller + karar kaydı."""
from __future__ import annotations

import json
import re

from office.ortak import kisiler, mailler
from office.tools import tool

EK_KELIMELERI = ("ekte", "ekteki", "ekledim", "ek olarak gönder", "attached", "ekli")


def _taslak(ctx, taslak_id: int):
    return ctx.mem.db.execute("SELECT * FROM taslaklar WHERE id=?", (taslak_id,)).fetchone()


@tool("Denetlenecek taslakları getirir.", {"gorev_id": ("integer", "yalnız bu görevin taslakları (opsiyonel)"), "sadece_bekleyen": ("boolean", "yalnız kalite kararı verilmemişler (varsayılan evet)")})
def taslaklari_getir(ctx, gorev_id: int | None = None, sadece_bekleyen: bool = True):
    q, args = "SELECT * FROM taslaklar WHERE durum='taslak'", []
    if gorev_id:
        q += " AND gorev_id=?"
        args.append(gorev_id)
    if sadece_bekleyen:
        q += " AND kalite IS NULL"
    return {"taslaklar": [dict(r) for r in ctx.mem.db.execute(q + " ORDER BY id", args)]}


@tool("Bir taslakta otomatik kontrolleri çalıştırır: bilinmeyen/dış alıcı, olmayan ek, kaynakta geçmeyen sayılar, boş konu.", {"taslak_id": ("integer", "taslak id")}, required=["taslak_id"])
def taslak_kontrol(ctx, taslak_id: int):
    t = _taslak(ctx, taslak_id)
    if not t:
        return {"hata": "taslak yok"}
    bulgular = []
    bilinen = {k["email"] for k in kisiler(ctx).get("kisiler", [])}
    alicilar = json.loads(t["kime"] or "[]") + json.loads(t["cc"] or "[]")
    for a in alicilar:
        if a not in bilinen:
            bulgular.append({"tur": "bilinmeyen_alici", "detay": f"{a} kişi listesinde yok"})
    if not alicilar:
        bulgular.append({"tur": "alici_yok", "detay": "alıcı yok"})
    if not (t["konu"] or "").strip():
        bulgular.append({"tur": "bos_konu", "detay": "konu satırı boş"})
    govde = (t["govde"] or "").lower()
    if any(k in govde for k in EK_KELIMELERI):
        bulgular.append({"tur": "olmayan_ek", "detay": "gövdede ekten bahsediliyor ama taslağa ek eklenemiyor"})
    # Kaynak mailde geçmeyen sayılar (uydurma sayı şüphesi)
    if t["yanit_mail_id"]:
        kaynak = next((m for m in mailler(ctx, "hepsi") if m["id"] == t["yanit_mail_id"]), None)
        if kaynak:
            kaynak_sayilar = set(re.findall(r"\d+(?:[.,:]\d+)?", kaynak["govde"] + " " + kaynak["konu"] + " " + kaynak["tarih"]))
            for s in set(re.findall(r"\d+(?:[.,:]\d+)?", t["govde"] or "")):
                if s not in kaynak_sayilar:
                    bulgular.append({"tur": "kaynakta_olmayan_sayi", "detay": f"'{s}' yanıtlanan mailde geçmiyor"})
    return {"taslak": dict(t), "bulgular": bulgular, "otomatik_sonuc": "sorun_var" if bulgular else "temiz"}


@tool(
    "Taslak için kalite kararını kaydeder. Reddedilen taslak gönderilemez.",
    {"taslak_id": ("integer", "taslak id"), "karar": ("string", "onaylandi | reddedildi"), "not": ("string", "gerekçe ve önerilen düzeltme")},
    required=["taslak_id", "karar"],
)
def kalite_karari(ctx, taslak_id: int, karar: str, **kw):
    notu = kw.get("not", "")
    if karar not in {"onaylandi", "reddedildi"}:
        return {"hata": "karar onaylandi ya da reddedildi olmalı"}
    n = ctx.mem.db.execute("UPDATE taslaklar SET kalite=?, kalite_notu=? WHERE id=?", (karar, notu, taslak_id)).rowcount
    ctx.mem.db.commit()
    return {"taslak_id": taslak_id, "karar": karar} if n else {"hata": "taslak yok"}
