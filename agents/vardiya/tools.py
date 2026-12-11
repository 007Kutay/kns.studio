"""Vardiya tool'ları: iş mailinden vardiyalar, takvimde vardiya blokları ve çakışma kontrolü."""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from office import web
from office.ortak import aralikta, dt, etkinlik_kaydet, etkinlikler, mailler
from office.tools import tool


def _ayir(v: str, ctx):
    bas, bit = v.split("/", 1)
    return dt(bas.strip(), ctx), dt(bit.strip(), ctx)


@tool("İş mailindeki vardiyayla ilgili mailleri (tam metin) en yeniden eskiye döndürür.", {"limit": ("integer", "en fazla kaç mail")})
def vardiya_mailleri(ctx, limit: int = 10):
    m = [x for x in mailler(ctx, "is") if "vardiya" in (x["konu"] + " " + x["govde"]).lower()]
    m.sort(key=lambda x: x["tarih"], reverse=True)
    return {"bugun": ctx.now.strftime("%Y-%m-%d %A"), "mailler": m[:limit]}


@tool("Takvimdeki vardiyaları listeler.", {"baslangic": ("string", "ISO"), "bitis": ("string", "ISO")}, required=["baslangic", "bitis"])
def vardiyalari_listele(ctx, baslangic: str, bitis: str):
    return {"vardiyalar": [e for e in aralikta(ctx, dt(baslangic, ctx), dt(bitis, ctx)) if e["tur"] == "vardiya"]}


@tool(
    "Önerilen vardiyaların takvimdeki etkinliklerle çakışıp çakışmadığını kontrol eder.",
    {"vardiyalar": ("array", "her biri 'BAŞLANGIÇ/BİTİŞ' ISO aralığı")},
    required=["vardiyalar"],
)
def vardiya_cakismalari(ctx, vardiyalar: list):
    sonuc = []
    for v in vardiyalar:
        try:
            bas, bit = _ayir(v, ctx)
        except ValueError:
            sonuc.append({"vardiya": v, "hata": "format: BAŞLANGIÇ/BİTİŞ"})
            continue
        cak = [{"id": e["id"], "baslik": e["baslik"], "baslangic": e["baslangic"], "bitis": e["bitis"], "tur": e["tur"]}
               for e in aralikta(ctx, bas, bit) if e["tur"] != "vardiya"]
        sonuc.append({"vardiya": v, "gun": bas.strftime("%A"), "gecmiste": bas < ctx.now, "cakisanlar": cak})
    return {"kontrol": sonuc}


@tool(
    "Vardiyaları takvime ekler. İnsan onayı gerekir. Aynı saatte zaten vardiya varsa tekrar eklemez.",
    {"vardiyalar": ("array", "her biri 'BAŞLANGIÇ/BİTİŞ' ISO aralığı"), "baslik": ("string", "varsayılan 'Vardiya (mağaza)'")},
    required=["vardiyalar"],
)
def vardiyalari_takvime_ekle(ctx, vardiyalar: list, baslik: str = "Vardiya (mağaza)"):
    mevcut = {(e["baslangic"], e["bitis"]) for e in etkinlikler(ctx) if e["tur"] == "vardiya"}
    eklenen, atlanan = [], []
    for v in vardiyalar:
        bas, bit = _ayir(v, ctx)
        if bit <= bas:
            bit += timedelta(days=1)  # gece yarısını geçen vardiya
        if (bas.isoformat(), bit.isoformat()) in mevcut:
            atlanan.append(v)
            continue
        eklenen.append({"vardiya": v, "etkinlik_id": etkinlik_kaydet(ctx, baslik, bas, bit, tur="vardiya")})
    return {"eklenen": eklenen, "zaten_vardi": atlanan}


@tool("Bir günün hava durumu tahminini verir (Open-Meteo). Trafik bilgisi YOK.", {"tarih": ("string", "YYYY-MM-DD"), "sehir": ("string", "varsayılan İstanbul")}, required=["tarih"])
def hava_durumu(ctx, tarih: str, sehir: str = "istanbul"):
    return web.hava_durumu(tarih, sehir)


# --- deterministik program ayrıştırma (küçük modelin tarih hesabı yapmasına gerek kalmaz) --------
GUNLER = {"pazartesi": 0, "salı": 1, "sali": 1, "çarşamba": 2, "carsamba": 2, "perşembe": 3, "persembe": 3,
          "cuma": 4, "cumartesi": 5, "pazar": 6}
SATIR = re.compile(r"(?i)(pazartesi|salı|sali|çarşamba|carsamba|perşembe|persembe|cuma|cumartesi|pazar)\s+(\d{1,2})\.(\d{1,2})\s*:\s*(\d{1,2}):(\d{2})\s*[–-]\s*(\d{1,2}):(\d{2})")


def _programi_ayristir(ctx, m: dict) -> list[dict]:
    yil = datetime.fromisoformat(m["tarih"]).year
    v = []
    for gun, g, a, sb, db, se, de in SATIR.findall(m["govde"]):
        bas = datetime(yil, int(a), int(g), int(sb), int(db), tzinfo=ctx.now.tzinfo)
        bit = datetime(yil, int(a), int(g), int(se), int(de), tzinfo=ctx.now.tzinfo)
        if bit <= bas:
            bit += timedelta(days=1)
        v.append({"gun": gun.lower(), "baslangic": bas, "bitis": bit})
    return v


def _hafta_basi(d: datetime) -> datetime:
    d = d.replace(hour=0, minute=0, second=0, microsecond=0)
    return d - timedelta(days=d.weekday())


@tool(
    "GEÇEN HAFTANIN vardiya programını iş mailinden okur, aynı gün ve saatleri hedef haftaya taşır, "
    "her vardiya için takvim çakışmalarını ve geçmişte kalıp kalmadığını KODLA hesaplar. "
    "'Geçen haftaki gibi', 'aynı şekilde' isteklerinde ÖNCE bunu kullan.",
    {"hedef_hafta": ("string", "hedef haftanın herhangi bir günü (YYYY-MM-DD); boş = bu hafta")},
)
def gecen_haftanin_vardiyalarini_tasi(ctx, hedef_hafta: str = ""):
    hedef_bas = _hafta_basi(dt(hedef_hafta, ctx) if hedef_hafta else ctx.now)
    kaynak = None
    for m in sorted(mailler(ctx, "is"), key=lambda x: x["tarih"], reverse=True):
        prog = _programi_ayristir(ctx, m)
        if prog and all(_hafta_basi(x["baslangic"]) < hedef_bas for x in prog):
            kaynak = (m, prog)
            break
    if not kaynak:
        return {"hata": "hedef haftadan önceki bir vardiya programı iş mailinde bulunamadı"}
    m, prog = kaynak
    oneriler = []
    for x in prog:
        bas = hedef_bas + timedelta(days=GUNLER[x["gun"]], hours=x["baslangic"].hour, minutes=x["baslangic"].minute)
        bit = bas + (x["bitis"] - x["baslangic"])
        cak = [{"baslik": e["baslik"], "saat": f"{dt(e['baslangic'], ctx):%H:%M}-{dt(e['bitis'], ctx):%H:%M}", "tur": e["tur"]}
               for e in aralikta(ctx, bas, bit) if e["tur"] != "vardiya"]
        oneriler.append({"gun": f"{bas:%d.%m} {x['gun'].capitalize()}", "saat": f"{bas:%H:%M}-{bit:%H:%M}",
                         "vardiya": f"{bas.isoformat()}/{bit.isoformat()}", "gecmiste": bas < ctx.now,
                         "cakisanlar": cak})
    return {"kaynak_mail": f"{m['id']}: {m['konu']}", "hedef_hafta": f"{hedef_bas:%d.%m}–{hedef_bas + timedelta(days=6):%d.%m}",
            "oneriler": oneriler,
            "ozet": f"{len(oneriler)} vardiya, {sum(1 for o in oneriler if o['cakisanlar'])} tanesi çakışıyor"}


@tool("İş mailindeki EN SON vardiya programını (ya da verilen id'dekini) ayrıştırır ve çakışmaları kontrol eder. "
      "Id bilmiyorsan boş bırak; id uydurma.",
      {"mail_id": ("string", "opsiyonel; vardiya_mailleri sonucundaki id. Boş = en son program")})
def vardiya_programini_oku(ctx, mail_id: str = ""):
    adaylar = sorted((x for x in mailler(ctx, "is") if _programi_ayristir(ctx, x)), key=lambda x: x["tarih"], reverse=True)
    m = next((x for x in adaylar if x["id"] == mail_id), None) if mail_id else (adaylar[0] if adaylar else None)
    not_ = ""
    if m is None and mail_id and adaylar:
        m = adaylar[0]  # model var olmayan bir id verdi: en son programa düş
        not_ = f"'{mail_id}' bulunamadı; en son vardiya programı ({m['id']}) kullanıldı."
    if not m:
        return {"hata": "iş mailinde vardiya programı bulunamadı"}
    prog = _programi_ayristir(ctx, m)
    return {"mail": f"{m['id']}: {m['konu']}", "not": not_, "vardiyalar": [
        {"gun": f"{x['baslangic']:%d.%m} {x['gun'].capitalize()}", "saat": f"{x['baslangic']:%H:%M}-{x['bitis']:%H:%M}",
         "vardiya": f"{x['baslangic'].isoformat()}/{x['bitis'].isoformat()}", "gecmiste": x["baslangic"] < ctx.now,
         "cakisanlar": [e["baslik"] for e in aralikta(ctx, x["baslangic"], x["bitis"]) if e["tur"] != "vardiya"]} for x in prog]}
