"""Brifing tool'ları: takvim, hatırlatıcılar, başvurular, çalışma planı ve maillerden haftalık özet verisi."""
from __future__ import annotations

from datetime import timedelta

from office import web
from office.ortak import aralikta, dt, mailler
from office.tools import tool


def _hafta_basi(ctx):
    g = ctx.now.replace(hour=0, minute=0, second=0, microsecond=0)
    return g - timedelta(days=g.weekday())


@tool("Haftanın etkinliklerini gün gün döndürür ve çakışmaları işaretler.", {"baslangic": ("string", "ISO; boş = bu haftanın Pazartesi'si")})
def hafta_ozeti(ctx, baslangic: str = ""):
    bas = dt(baslangic, ctx) if baslangic else _hafta_basi(ctx)
    bit = bas + timedelta(days=7)
    ev = aralikta(ctx, bas, bit)
    gunler: dict[str, list] = {}
    for e in ev:
        gunler.setdefault(dt(e["baslangic"], ctx).strftime("%Y-%m-%d %A"), []).append(
            {"saat": f"{dt(e['baslangic'], ctx):%H:%M}-{dt(e['bitis'], ctx):%H:%M}", "baslik": e["baslik"], "tur": e["tur"]})
    cakismalar = []
    for i, a in enumerate(ev):
        for b in ev[i + 1:]:
            if dt(a["baslangic"], ctx) < dt(b["bitis"], ctx) and dt(b["baslangic"], ctx) < dt(a["bitis"], ctx):
                cakismalar.append(f"{a['baslik']} ↔ {b['baslik']} ({dt(a['baslangic'], ctx):%d.%m %H:%M})")
    return {"hafta": f"{bas:%d.%m}–{bit - timedelta(days=1):%d.%m}", "simdi": ctx.now.isoformat(), "gunler": gunler, "cakismalar": cakismalar}


@tool("Bekleyen hatırlatıcılar, takipteki başvurular ve kaçırılan çalışma bloklarını döndürür.", {})
def bekleyen_isler(ctx):
    db = ctx.mem.db
    return {
        "hatirlaticilar": [dict(r) for r in db.execute("SELECT metin, zaman FROM hatirlaticilar WHERE durum='bekliyor' ORDER BY zaman")],
        "basvurular": [dict(r) for r in db.execute("SELECT baslik, firma, durum, son_basvuru, eksik_belgeler FROM basvurular")],
        "kacirilan_calisma": [dict(r) for r in db.execute("SELECT ders, konu, baslangic FROM calisma_plani WHERE durum='kacirildi'")],
    }


@tool("Kullanıcının gönderdiği mailleri döndürür (verilen sözleri bulmak için).", {"limit": ("integer", "en fazla")})
def gonderilen_sozler(ctx, limit: int = 15):
    g = sorted((m for m in mailler(ctx, "hepsi") if m["klasor"] == "sent"), key=lambda m: m["tarih"], reverse=True)
    return {"simdi": ctx.now.isoformat(), "gonderilenler": [{k: m[k] for k in ("id", "tarih", "kime", "konu", "govde")} for m in g[:limit]]}


@tool("Okunmamış mailleri hesap bazında özetler (gövdenin başıyla).", {})
def okunmamis_mailler(ctx):
    sonuc: dict[str, list] = {}
    for m in sorted(mailler(ctx, "hepsi"), key=lambda m: m["tarih"], reverse=True):
        if m["klasor"] == "inbox" and not m.get("okundu", True):
            sonuc.setdefault(m["hesap"], []).append({"id": m["id"], "kimden": m["kimden"], "konu": m["konu"], "bas": m["govde"][:160]})
    return {"okunmamis": sonuc, "sayi": {k: len(v) for k, v in sonuc.items()}}


@tool("Brifingi Markdown dosyası olarak kaydeder.", {"icerik": ("string", "brifing metni (Markdown)")}, required=["icerik"])
def brif_kaydet(ctx, icerik: str):
    yol = ctx.cikti("brif", f"{_hafta_basi(ctx):%Y-%m-%d}-haftalik-brif.md")
    yol.write_text(icerik, encoding="utf-8")
    return {"dosya": str(yol)}


@tool("Bir günün hava durumu tahmini (Open-Meteo).", {"tarih": ("string", "YYYY-MM-DD"), "sehir": ("string", "varsayılan İstanbul")}, required=["tarih"])
def hava_durumu(ctx, tarih: str, sehir: str = "istanbul"):
    return web.hava_durumu(tarih, sehir)
