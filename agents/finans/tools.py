"""Finans tool'ları: ilgili mailleri bulur, toplamları Decimal ile hesaplar (model sayı uydurmasın)."""
from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from office.ortak import dt, mailler
from office.tools import tool

ANAHTARLAR = ("abonelik", "yenilen", "üyelik", "ödeme", "ödemeniz", "tahsil", "ekstre", "fatura", "invoice", "makbuz", "receipt")


@tool("Finansla ilgili mailleri (abonelik, yenileme, ödeme, fatura, ekstre) tam metinleriyle döndürür.",
      {"ay_sayisi": ("integer", "kaç aylık geriye bakılsın (varsayılan 3)")})
def finans_mailleri(ctx, ay_sayisi: int = 3):
    sinir = ctx.now - timedelta(days=30 * max(1, int(ay_sayisi)))
    sonuc = [{k: m[k] for k in ("id", "hesap", "tarih", "kimden", "konu", "govde")}
             for m in mailler(ctx, "hepsi")
             if m["klasor"] == "inbox" and dt(m["tarih"], ctx) >= sinir
             and any(a in (m["konu"] + " " + m["govde"]).lower() for a in ANAHTARLAR)]
    sonuc.sort(key=lambda m: m["tarih"])
    return {"donem_baslangic": sinir.date().isoformat(), "mailler": sonuc}


def _sayi(s: str) -> Decimal:
    s = s.strip().replace(" ", "")
    if "," in s and "." in s:          # 1.250,50 -> 1250.50
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:                     # 59,99 -> 59.99
        s = s.replace(",", ".")
    return Decimal(s)


@tool(
    "Kalemlerin toplamını KODLA hesaplar (kategori ve para birimi bazında). Sayıları kendin toplama, bunu kullan.",
    {"kalemler": ("array", "her biri 'ad|tutar|para_birimi|kategori', ör. 'MüzikPlus|59,99|TL|müzik/video'")},
    required=["kalemler"],
)
def toplam_hesapla(ctx, kalemler: list):
    kategoriler: dict = defaultdict(lambda: defaultdict(Decimal))
    genel: dict = defaultdict(Decimal)
    hatali = []
    for k in kalemler:
        parca = [x.strip() for x in str(k).split("|")]
        if len(parca) < 4:
            hatali.append(k)
            continue
        try:
            tutar = _sayi(parca[1])
        except (InvalidOperation, ValueError):
            hatali.append(k)
            continue
        pb, kat = parca[2].upper(), parca[3].lower()
        kategoriler[kat][pb] += tutar
        genel[pb] += tutar
    return {
        "kategori_toplamlari": {k: {pb: f"{v:.2f}" for pb, v in d.items()} for k, d in kategoriler.items()},
        "genel_toplam": {pb: f"{v:.2f}" for pb, v in genel.items()},
        "kalem_sayisi": len(kalemler) - len(hatali),
        "okunamayan_kalemler": hatali,
    }


@tool("Finans raporunu Markdown dosyası olarak kaydeder.", {"icerik": ("string", "rapor (Markdown)")}, required=["icerik"])
def finans_raporu_kaydet(ctx, icerik: str):
    yol = ctx.cikti("finans", f"{ctx.now:%Y-%m}-harcama-raporu.md")
    yol.write_text(icerik, encoding="utf-8")
    return {"dosya": str(yol)}
