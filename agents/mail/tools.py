"""Mail tool'ları. Sentetik modda data/synthetic/inbox.json ve people.json okunur;
taslaklar SQLite'a yazılır. Gerçek entegrasyon (IMAP/Gmail MCP) Task 02-03'te eklenecek."""
from __future__ import annotations

import json
from datetime import datetime

from office.tools import tool


def _mailler(ctx):
    mailler = ctx.json_oku("inbox.json") or []
    # "şimdi"den sonraki mailler henüz gelmemiş sayılır
    return [m for m in mailler if datetime.fromisoformat(m["tarih"]) <= ctx.now]


def _ozet(m):
    return {"id": m["id"], "klasor": m["klasor"], "tarih": m["tarih"], "kimden": m["kimden"],
            "kime": m["kime"], "konu": m["konu"], "okundu": m.get("okundu", True), "ekler": m.get("ekler", [])}


@tool(
    "Mailleri arar ve EN YENİDEN EN ESKİYE sıralı liste döndürür. Birden çok maili özetlemek için "
    "govde_ekle=true kullan; mailleri tek tek mail_oku ile açma.",
    {
        "sorgu": ("string", "konu veya gövdede aranacak kelime (boş = hepsi)"),
        "kimden": ("string", "gönderen adı ya da adresinin bir parçası (ör. 'selin')"),
        "klasor": ("string", "inbox, sent ya da hepsi"),
        "tarih": ("string", "yalnız bu günün mailleri, YYYY-MM-DD (ör. 'bugün' için şu anki tarih)"),
        "sadece_okunmamis": ("boolean", "yalnız okunmamışlar"),
        "govde_ekle": ("boolean", "her mailin gövdesinin ilk 500 karakterini de ekle"),
        "limit": ("integer", "en fazla kaç mail (varsayılan 20)"),
    },
)
def mail_ara(ctx, sorgu: str = "", kimden: str = "", klasor: str = "inbox", tarih: str = "",
             sadece_okunmamis: bool = False, govde_ekle: bool = False, limit: int = 20):
    kisiler = {k["email"]: k["ad"] for k in (ctx.json_oku("people.json") or {}).get("kisiler", [])}
    sonuc = []
    for m in _mailler(ctx):
        if klasor != "hepsi" and m["klasor"] != klasor:
            continue
        if sadece_okunmamis and m.get("okundu", True):
            continue
        if kimden:
            k = kimden.lower()
            if k not in m["kimden"].lower() and k not in kisiler.get(m["kimden"], "").lower():
                continue
        if sorgu and sorgu.lower() not in (m["konu"] + " " + m["govde"]).lower():
            continue
        if tarih and not m["tarih"].startswith(tarih.strip()[:10]):
            continue
        sonuc.append(m)
    sonuc.sort(key=lambda m: m["tarih"], reverse=True)
    liste = []
    for m in sonuc[: max(1, int(limit))]:
        o = _ozet(m)
        if govde_ekle:
            o["govde"] = m["govde"][:500]
        liste.append(o)
    return {"toplam_eslesen": len(sonuc), "mailler": liste}


@tool("Bir mailin tamamını okur.", {"mail_id": ("string", "ör. m028")}, required=["mail_id"])
def mail_oku(ctx, mail_id: str):
    for m in _mailler(ctx):
        if m["id"] == mail_id:
            return m
    return {"hata": f"{mail_id} bulunamadı"}


@tool(
    "Kişi ya da grup adından e-posta adresi bulur. Grup adı verilirse (ör. 'ekip') üyeleri döner.",
    {"ad": ("string", "kişi adı, soyadı ya da grup adı")},
    required=["ad"],
)
def kisi_bul(ctx, ad: str):
    p = ctx.json_oku("people.json") or {}
    a = ad.lower().strip()
    gruplar = p.get("gruplar", {})
    if a in gruplar:
        uye = [k for k in p.get("kisiler", []) if k["email"] in gruplar[a]]
        return {"grup": a, "uyeler": [{"ad": k["ad"], "email": k["email"]} for k in uye]}
    bulunan = [k for k in p.get("kisiler", []) if a in k["ad"].lower() or a in k["email"].lower()]
    return {"kisiler": bulunan} if bulunan else {"hata": f"'{ad}' bulunamadı"}


@tool(
    "Mail TASLAĞI kaydeder (göndermez). Alıcılar e-posta adresi olmalı.",
    {
        "kime": ("array", "alıcı e-posta adresleri"),
        "konu": ("string", "konu satırı"),
        "govde": ("string", "mail gövdesi"),
        "cc": ("array", "bilgi alıcıları (opsiyonel)"),
        "yanit_mail_id": ("string", "cevap verilen mailin id'si (opsiyonel)"),
    },
    required=["kime", "konu", "govde"],
)
def taslak_yaz(ctx, kime: list, konu: str, govde: str, cc: list | None = None, yanit_mail_id: str = ""):
    cur = ctx.mem.db.execute(
        "INSERT INTO taslaklar (gorev_id, kime, cc, konu, govde, yanit_mail_id, zaman) VALUES (?,?,?,?,?,?,datetime('now'))",
        (ctx.gorev_id, json.dumps(kime, ensure_ascii=False), json.dumps(cc or [], ensure_ascii=False), konu, govde, yanit_mail_id),
    )
    ctx.mem.db.commit()
    return {"taslak_id": cur.lastrowid, "durum": "taslak kaydedildi, GÖNDERİLMEDİ"}


@tool("Kayıtlı taslakları listeler.", {"limit": ("integer", "en fazla kaç taslak")})
def taslaklari_listele(ctx, limit: int = 10):
    rows = ctx.mem.db.execute("SELECT * FROM taslaklar ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return {"taslaklar": [dict(r) for r in rows]}


@tool(
    "Kayıtlı bir taslağı GÖNDERİR. Geri alınamaz; insan onayı gerekir. Yalnız kullanıcı açıkça göndermeni istediyse kullan.",
    {"taslak_id": ("integer", "gönderilecek taslağın id'si")},
    required=["taslak_id"],
)
def mail_gonder(ctx, taslak_id: int):
    row = ctx.mem.db.execute("SELECT * FROM taslaklar WHERE id=?", (taslak_id,)).fetchone()
    if not row:
        return {"hata": "taslak yok"}
    # Sentetik mod: gerçekten gönderilmez, yalnız durum değişir.
    ctx.mem.db.execute("UPDATE taslaklar SET durum='gonderildi' WHERE id=?", (taslak_id,))
    ctx.mem.db.commit()
    return {"durum": "gönderildi (sentetik mod)", "taslak_id": taslak_id}
