"""Ajanların ortak kullandığı veri erişim yardımcıları (mail kutuları, kişiler, takvim)."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta

OKUL_ALAN_ADI = "uni.ornek.edu.tr"
HESAPLAR = {"kisisel", "okul", "is", "hepsi"}


def dt(s: str, ctx) -> datetime:
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=ctx.now.tzinfo)


# --- mail -------------------------------------------------------------------
def _okul_mu(m: dict) -> bool:
    adresler = [m["kimden"], *m.get("kime", []), *m.get("cc", [])]
    return any(OKUL_ALAN_ADI in a for a in adresler)


def mailler(ctx, hesap: str = "hepsi") -> list[dict]:
    """hesap: kisisel | okul | is | hepsi. 'Şimdi'den sonraki mailler henüz gelmemiş sayılır."""
    hesap = hesap if hesap in HESAPLAR else "hepsi"
    sonuc = []
    if hesap in {"kisisel", "okul", "hepsi"}:
        for m in ctx.json_oku("inbox.json") or []:
            okul = _okul_mu(m)
            if hesap == "hepsi" or (hesap == "okul" and okul) or (hesap == "kisisel" and not okul):
                sonuc.append({**m, "hesap": "okul" if okul else "kisisel"})
    if hesap in {"is", "hepsi"}:
        sonuc += [{**m, "hesap": "is"} for m in (ctx.json_oku("is_inbox.json") or [])]
    durum = {r["mail_id"]: r for r in ctx.mem.db.execute("SELECT * FROM mail_durum")}
    cikti = []
    for m in sonuc:
        d = durum.get(m["id"])
        if d is not None:
            if d["silindi"]:
                continue
            if d["okundu"] is not None:
                m = {**m, "okundu": bool(d["okundu"])}
        if dt(m["tarih"], ctx) <= ctx.now:
            cikti.append(m)
    return cikti


def kisiler(ctx) -> dict:
    return ctx.json_oku("people.json") or {}


# --- takvim ---------------------------------------------------------------------
def _satir(r) -> dict:
    d = dict(r)
    d["katilimcilar"] = json.loads(d.get("katilimcilar") or "[]")
    return d


def etkinlikler(ctx) -> list[dict]:
    return [_satir(r) for r in ctx.mem.db.execute("SELECT * FROM etkinlikler ORDER BY baslangic")]


def aralikta(ctx, bas: datetime, bit: datetime) -> list[dict]:
    return [e for e in etkinlikler(ctx) if dt(e["baslangic"], ctx) < bit and dt(e["bitis"], ctx) > bas]


def etkinlik_kaydet(ctx, baslik, bas: datetime, bit: datetime, yer="", katilimcilar=None, tur="kisisel") -> str:
    eid = "e" + uuid.uuid4().hex[:6]
    ctx.mem.db.execute(
        "INSERT INTO etkinlikler VALUES (?,?,?,?,?,?,?)",
        (eid, baslik, bas.isoformat(), bit.isoformat(), yer, json.dumps(katilimcilar or [], ensure_ascii=False), tur),
    )
    ctx.mem.db.commit()
    return eid


def bos_araliklar(ctx, bas: datetime, bit: datetime, gun_bas: int = 9, gun_bit: int = 22, min_dk: int = 60) -> list[dict]:
    """Her gün gun_bas–gun_bit arasında, etkinliklerle dolu olmayan ve en az min_dk süren boşluklar."""
    sonuc = []
    gun = bas.replace(hour=0, minute=0, second=0, microsecond=0)
    while gun < bit:
        p_bas = max(gun.replace(hour=gun_bas), bas)
        p_bit = min(gun.replace(hour=gun_bit), bit)
        if p_bas < p_bit:
            dolu = sorted(((dt(e["baslangic"], ctx), dt(e["bitis"], ctx)) for e in aralikta(ctx, p_bas, p_bit)))
            imlec = p_bas
            for a, b in dolu:
                if a > imlec and (a - imlec) >= timedelta(minutes=min_dk):
                    sonuc.append({"baslangic": imlec.isoformat(), "bitis": a.isoformat(), "dk": int((a - imlec).total_seconds() // 60)})
                imlec = max(imlec, b)
            if p_bit > imlec and (p_bit - imlec) >= timedelta(minutes=min_dk):
                sonuc.append({"baslangic": imlec.isoformat(), "bitis": p_bit.isoformat(), "dk": int((p_bit - imlec).total_seconds() // 60)})
        gun += timedelta(days=1)
    return sonuc
