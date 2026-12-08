"""Araştırma tool'ları: gerçek web araması (anahtarsız, ddgs) ve sayfa okuma; raporlar output/ klasörüne."""
from __future__ import annotations

import re

from office import web
from office.tools import tool


@tool("Webde arama yapar; başlık, url ve kısa özet döndürür.", {"sorgu": ("string", "arama sorgusu"), "adet": ("integer", "sonuç sayısı (varsayılan 8)")}, required=["sorgu"])
def web_ara(ctx, sorgu: str, adet: int = 8):
    return web.web_ara(sorgu, adet)


@tool("Bir web sayfasının metnini okur (kaynağı doğrulamak için).", {"url": ("string", "http(s) adresi")}, required=["url"])
def web_sayfa_oku(ctx, url: str):
    return web.sayfa_oku(url)


@tool("Bir konuyu haftalık takip listesine ekler.", {"konu": ("string", "ör. 'yapay zeka'")}, required=["konu"])
def takip_konusu_ekle(ctx, konu: str):
    ctx.mem.db.execute("INSERT OR IGNORE INTO takip_konulari (konu, eklenme) VALUES (?, datetime('now'))", (konu.strip(),))
    ctx.mem.db.commit()
    return {"takipte": konu}


@tool("Takip edilen konuları listeler.", {})
def takip_konulari(ctx):
    return {"konular": [r["konu"] for r in ctx.mem.db.execute("SELECT konu FROM takip_konulari ORDER BY id")]}


@tool("Araştırma raporunu Markdown dosyası olarak kaydeder.", {"baslik": ("string", "rapor başlığı"), "icerik": ("string", "Markdown içerik, kaynak linkleriyle")}, required=["baslik", "icerik"])
def rapor_kaydet(ctx, baslik: str, icerik: str):
    ad = re.sub(r"[^a-z0-9]+", "-", baslik.lower().translate(str.maketrans("çğıöşü", "cgiosu"))).strip("-")[:60] or "rapor"
    yol = ctx.cikti("arastirma", f"{ctx.now:%Y-%m-%d}-{ad}.md")
    yol.write_text(f"# {baslik}\n\n{icerik}\n", encoding="utf-8")
    return {"dosya": str(yol)}
