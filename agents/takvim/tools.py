"""Takvim tool'ları. Etkinlikler SQLite'taki 'etkinlikler' tablosunda tutulur
(ilk açılışta data/synthetic/calendar.json'dan yüklenir)."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta

from office.tools import tool


def _dt(s: str, ctx) -> datetime:
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=ctx.now.tzinfo)


def _satir(r) -> dict:
    d = dict(r)
    d["katilimcilar"] = json.loads(d.get("katilimcilar") or "[]")
    return d


def _hepsi(ctx) -> list[dict]:
    return [_satir(r) for r in ctx.mem.db.execute("SELECT * FROM etkinlikler ORDER BY baslangic")]


def _aralikta(ctx, bas: datetime, bit: datetime) -> list[dict]:
    return [e for e in _hepsi(ctx) if _dt(e["baslangic"], ctx) < bit and _dt(e["bitis"], ctx) > bas]


@tool(
    "Verilen aralıktaki etkinlikleri listeler. Tek gün için baslangic=gün 00:00, bitis=ertesi gün 00:00 ver.",
    {"baslangic": ("string", "ISO tarih-saat"), "bitis": ("string", "ISO tarih-saat")},
    required=["baslangic", "bitis"],
)
def etkinlik_listele(ctx, baslangic: str, bitis: str):
    return {"etkinlikler": _aralikta(ctx, _dt(baslangic, ctx), _dt(bitis, ctx))}


@tool("Başlık, yer ya da katılımcıda geçen kelimeyle etkinlik arar.", {"sorgu": ("string", "ör. 'sprint', 'final', 'selin'")}, required=["sorgu"])
def etkinlik_ara(ctx, sorgu: str):
    q = sorgu.lower()
    bulunan = [e for e in _hepsi(ctx)
               if q in e["baslik"].lower() or q in (e["yer"] or "").lower() or any(q in k.lower() for k in e["katilimcilar"])]
    return {"etkinlikler": bulunan}


@tool(
    "Verilen aralıkta birbiriyle çakışan etkinlik çiftlerini bulur.",
    {"baslangic": ("string", "ISO tarih-saat"), "bitis": ("string", "ISO tarih-saat")},
    required=["baslangic", "bitis"],
)
def cakismalari_bul(ctx, baslangic: str, bitis: str):
    ev = _aralikta(ctx, _dt(baslangic, ctx), _dt(bitis, ctx))
    ciftler = []
    for i, a in enumerate(ev):
        for b in ev[i + 1:]:
            if _dt(a["baslangic"], ctx) < _dt(b["bitis"], ctx) and _dt(b["baslangic"], ctx) < _dt(a["bitis"], ctx):
                ciftler.append({"a": a, "b": b})
    return {"cakismalar": ciftler, "sayi": len(ciftler)}


@tool(
    "Yeni etkinlik ekler. Çakışma varsa yine ekler ama çakışanları döndürür.",
    {
        "baslik": ("string", "etkinlik adı"),
        "baslangic": ("string", "ISO tarih-saat"),
        "bitis": ("string", "ISO tarih-saat (verilmezse 1 saat)"),
        "yer": ("string", "yer ya da link"),
        "katilimcilar": ("array", "katılımcı e-postaları"),
        "tur": ("string", "toplanti | ders | sinav | calisma | kisisel"),
    },
    required=["baslik", "baslangic"],
)
def etkinlik_ekle(ctx, baslik: str, baslangic: str, bitis: str = "", yer: str = "", katilimcilar: list | None = None, tur: str = "kisisel"):
    bas = _dt(baslangic, ctx)
    bit = _dt(bitis, ctx) if bitis else bas + timedelta(hours=1)
    cakisan = _aralikta(ctx, bas, bit)
    eid = "e" + uuid.uuid4().hex[:6]
    ctx.mem.db.execute(
        "INSERT INTO etkinlikler VALUES (?,?,?,?,?,?,?)",
        (eid, baslik, bas.isoformat(), bit.isoformat(), yer, json.dumps(katilimcilar or [], ensure_ascii=False), tur),
    )
    ctx.mem.db.commit()
    return {"eklendi": eid, "cakisanlar": cakisan}


@tool(
    "Bir etkinliği yeni zamana TAŞIR. İnsan onayı gerekir.",
    {"etkinlik_id": ("string", "ör. e08"), "yeni_baslangic": ("string", "ISO"), "yeni_bitis": ("string", "ISO (verilmezse süre korunur)")},
    required=["etkinlik_id", "yeni_baslangic"],
)
def etkinlik_tasi(ctx, etkinlik_id: str, yeni_baslangic: str, yeni_bitis: str = ""):
    r = ctx.mem.db.execute("SELECT * FROM etkinlikler WHERE id=?", (etkinlik_id,)).fetchone()
    if not r:
        return {"hata": f"{etkinlik_id} yok"}
    bas = _dt(yeni_baslangic, ctx)
    sure = _dt(r["bitis"], ctx) - _dt(r["baslangic"], ctx)
    bit = _dt(yeni_bitis, ctx) if yeni_bitis else bas + sure
    ctx.mem.db.execute("UPDATE etkinlikler SET baslangic=?, bitis=? WHERE id=?", (bas.isoformat(), bit.isoformat(), etkinlik_id))
    ctx.mem.db.commit()
    return {"tasindi": etkinlik_id, "yeni_baslangic": bas.isoformat(), "yeni_bitis": bit.isoformat(),
            "yeni_cakisanlar": [e for e in _aralikta(ctx, bas, bit) if e["id"] != etkinlik_id]}


@tool("Tek bir etkinliği SİLER. İnsan onayı gerekir.", {"etkinlik_id": ("string", "ör. e05")}, required=["etkinlik_id"])
def etkinlik_sil(ctx, etkinlik_id: str):
    n = ctx.mem.db.execute("DELETE FROM etkinlikler WHERE id=?", (etkinlik_id,)).rowcount
    ctx.mem.db.commit()
    return {"silindi": etkinlik_id} if n else {"hata": f"{etkinlik_id} yok"}
