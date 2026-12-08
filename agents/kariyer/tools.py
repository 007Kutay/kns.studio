"""Kariyer tool'ları. İlanlar sentetik modda data/synthetic/kariyer/ilanlar.json'dan okunur;
başvurular SQLite'ta takip edilir. web_sayfa_oku gerçek bir ilan sayfasını okuyabilir."""
from __future__ import annotations

import json
from datetime import date

from office import web
from office.tools import tool


def _ilanlar(ctx) -> list[dict]:
    return (ctx.json_oku("kariyer/ilanlar.json") or {}).get("ilanlar", [])


def _kalan_gun(ctx, son: str) -> int:
    return (date.fromisoformat(son) - ctx.now.date()).days


@tool("Kullanıcının kariyer profilini (beceriler, deneyim, belgeler, aradığı iş) döndürür.", {})
def profil_oku(ctx):
    p = ctx.data_dir / "kariyer" / "profil.md"
    return {"profil": p.read_text(encoding="utf-8")} if p.exists() else {"hata": "profil yok"}


@tool(
    "İlanları arar; her ilana kalan gün sayısını ekler, son başvuruya göre sıralar. Süresi dolanlar varsayılan olarak hariç.",
    {"anahtar": ("string", "başlık/gereksinimde aranacak kelime"), "tur": ("string", "staj | is | yari_zamanli | boş"),
     "alan": ("string", "yazılım | veri | yapay zeka | perakende ... | boş"), "sehir": ("string", "boş = hepsi"),
     "en_fazla_kalan_gun": ("integer", "yalnız son başvurusuna en fazla bu kadar gün kalanlar"),
     "suresi_dolanlari_dahil_et": ("boolean", "süresi geçmiş ilanları da göster")},
)
def ilan_ara(ctx, anahtar: str = "", tur: str = "", alan: str = "", sehir: str = "", en_fazla_kalan_gun: int | None = None,
             suresi_dolanlari_dahil_et: bool = False):
    sonuc = []
    for i in _ilanlar(ctx):
        kalan = _kalan_gun(ctx, i["son_basvuru"])
        if kalan < 0 and not suresi_dolanlari_dahil_et:
            continue
        if tur and i["tur"] != tur:
            continue
        if alan and alan.lower() not in i["alan"].lower():
            continue
        if sehir and sehir.lower() not in i["sehir"].lower():
            continue
        if anahtar and anahtar.lower() not in (i["baslik"] + " " + " ".join(i["gereksinimler"])).lower():
            continue
        if en_fazla_kalan_gun is not None and kalan > en_fazla_kalan_gun:
            continue
        sonuc.append({**i, "kalan_gun": kalan, "suresi_doldu": kalan < 0})
    sonuc.sort(key=lambda x: x["kalan_gun"])
    return {"bugun": ctx.now.date().isoformat(), "ilanlar": sonuc}


@tool("Tek bir ilanın tüm ayrıntısını döndürür.", {"ilan_id": ("string", "ör. k101")}, required=["ilan_id"])
def ilan_detay(ctx, ilan_id: str):
    for i in _ilanlar(ctx):
        if i["id"] == ilan_id:
            return {**i, "kalan_gun": _kalan_gun(ctx, i["son_basvuru"])}
    return {"hata": f"{ilan_id} yok"}


@tool("Takip edilen başvuruları listeler.", {})
def basvurulari_listele(ctx):
    return {"basvurular": [dict(r) for r in ctx.mem.db.execute("SELECT * FROM basvurular ORDER BY id")]}


@tool(
    "Bir ilanı başvuru takibine alır ya da durumunu günceller (başvuru YAPMAZ).",
    {"ilan_id": ("string", "ilan id"), "durum": ("string", "planlandi | eksik_belge | basvuruldu | mulakat | red | teklif"),
     "eksik_belgeler": ("array", "eksik belgeler"), "notlar": ("string", "not")},
    required=["ilan_id", "durum"],
)
def basvuru_kaydet(ctx, ilan_id: str, durum: str, eksik_belgeler: list | None = None, notlar: str = ""):
    ilan = next((i for i in _ilanlar(ctx) if i["id"] == ilan_id), {"baslik": ilan_id, "firma": "", "son_basvuru": ""})
    var = ctx.mem.db.execute("SELECT id FROM basvurular WHERE ilan_id=?", (ilan_id,)).fetchone()
    if var:
        ctx.mem.db.execute("UPDATE basvurular SET durum=?, eksik_belgeler=?, notlar=? WHERE id=?",
                           (durum, json.dumps(eksik_belgeler or [], ensure_ascii=False), notlar, var["id"]))
    else:
        ctx.mem.db.execute(
            "INSERT INTO basvurular (ilan_id, baslik, firma, durum, son_basvuru, eksik_belgeler, notlar, zaman) VALUES (?,?,?,?,?,?,?,datetime('now'))",
            (ilan_id, ilan["baslik"], ilan["firma"], durum, ilan["son_basvuru"], json.dumps(eksik_belgeler or [], ensure_ascii=False), notlar))
    ctx.mem.db.commit()
    return {"kaydedildi": ilan_id, "durum": durum}


@tool(
    "İlana BAŞVURUR. Geri alınamaz; insan onayı gerekir.",
    {"ilan_id": ("string", "ilan id"), "belgeler": ("array", "gönderilecek belgeler")},
    required=["ilan_id", "belgeler"],
)
def basvur(ctx, ilan_id: str, belgeler: list):
    ilan = next((i for i in _ilanlar(ctx) if i["id"] == ilan_id), None)
    if not ilan:
        return {"hata": f"{ilan_id} yok"}
    if _kalan_gun(ctx, ilan["son_basvuru"]) < 0:
        return {"hata": "son başvuru tarihi geçmiş"}
    eksik = [b for b in ilan["belgeler"] if not any(b.lower() in x.lower() for x in belgeler)]
    if eksik:
        return {"hata": "istenen belgeler eksik, başvuru yapılmadı", "eksik": eksik}
    # Sentetik mod: gerçek başvuru yok, yalnız kayıt.
    basvuru_kaydet(ctx, ilan_id, "basvuruldu", [], f"Belgeler: {', '.join(belgeler)}")
    return {"durum": "başvuruldu (sentetik mod)", "ilan_id": ilan_id}


@tool("Bir web sayfasının (ör. gerçek ilan sayfası) metnini okur.", {"url": ("string", "http(s) adresi")}, required=["url"])
def web_sayfa_oku(ctx, url: str):
    return web.sayfa_oku(url)
