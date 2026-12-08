"""Hatırlatıcı ve söz takibi tool'ları."""
from __future__ import annotations

from datetime import datetime

from office.ortak import mailler
from office.tools import tool


@tool(
    "Hatırlatıcı kurar.",
    {"metin": ("string", "ne hatırlatılacak"), "zaman": ("string", "ISO tarih-saat"), "kaynak": ("string", "opsiyonel: ilgili mail id vb.")},
    required=["metin", "zaman"],
)
def hatirlatici_ekle(ctx, metin: str, zaman: str, kaynak: str = ""):
    z = datetime.fromisoformat(zaman)
    if not z.tzinfo:
        z = z.replace(tzinfo=ctx.now.tzinfo)
    uyari = "zaman geçmişte!" if z < ctx.now else ""
    cur = ctx.mem.db.execute(
        "INSERT INTO hatirlaticilar (metin, zaman, kaynak, eklenme) VALUES (?,?,?,datetime('now'))",
        (metin, z.isoformat(), kaynak),
    )
    ctx.mem.db.commit()
    return {"hatirlatici_id": cur.lastrowid, "zaman": z.isoformat(), "uyari": uyari}


@tool("Hatırlatıcıları listeler.", {"sadece_bekleyen": ("boolean", "yalnız tamamlanmamışlar (varsayılan evet)")})
def hatirlaticilari_listele(ctx, sadece_bekleyen: bool = True):
    q = "SELECT * FROM hatirlaticilar" + (" WHERE durum='bekliyor'" if sadece_bekleyen else "") + " ORDER BY zaman"
    return {"hatirlaticilar": [dict(r) for r in ctx.mem.db.execute(q)]}


@tool("Hatırlatıcıyı tamamlandı olarak işaretler.", {"hatirlatici_id": ("integer", "id")}, required=["hatirlatici_id"])
def hatirlatici_tamamla(ctx, hatirlatici_id: int):
    n = ctx.mem.db.execute("UPDATE hatirlaticilar SET durum='tamamlandi' WHERE id=?", (hatirlatici_id,)).rowcount
    ctx.mem.db.commit()
    return {"tamamlandi": hatirlatici_id} if n else {"hata": "bulunamadı"}


@tool("Kullanıcının GÖNDERDİĞİ mailleri (tam metin) en yeniden eskiye döndürür. Söz takibi için.", {"limit": ("integer", "en fazla kaç mail")})
def gonderilen_mailler(ctx, limit: int = 20):
    gonderilen = [m for m in mailler(ctx, "hepsi") if m["klasor"] == "sent"]
    gonderilen.sort(key=lambda m: m["tarih"], reverse=True)
    return {"gonderilenler": gonderilen[:limit]}


@tool("Kullanıcının kalıcı bir tercihini kaydeder (tüm ajanlar buna uyar).", {"metin": ("string", "ör. 'Pazartesi sabah toplantı koyma'")}, required=["metin"])
def tercih_kaydet(ctx, metin: str):
    return {"tercih_id": ctx.mem.tercih_ekle(metin)}
