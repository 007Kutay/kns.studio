"""Mail tool'ları. Sentetik modda üç hesap vardır:
- kisisel: data/synthetic/inbox.json içindeki okul dışı mailler
- okul:    aynı dosyadaki üniversite alan adlı mailler
- is:      data/synthetic/is_inbox.json
Taslaklar SQLite'a yazılır. Gerçek IMAP/Gmail bağlantısı Task 03'te MCP ile eklenecek."""
from __future__ import annotations

import json
import re

from office.ortak import kisiler, mailler
from office.tools import tool


def _kok(k: str) -> str:
    """'annem'in' -> 'annem', 'Selin'den' -> 'selin': kesme işaretinden sonrasını at."""
    return re.split(r"[’'`]", k.strip(" .,!?:;\"").lower())[0]


def _eslesir(sorgu: str, metin: str) -> bool:
    """Sorgudaki her kelime (kökü) metinde geçmeli; sıra önemsiz."""
    m = metin.lower()

    def var(k):  # "annem" -> "anne" gibi iyelik eklerini tolere et
        return k in m or (len(k) >= 5 and k[:-1] in m)
    return all(var(_kok(k)) for k in sorgu.split() if len(_kok(k)) >= 2)


def _ozet(m):
    return {"id": m["id"], "hesap": m["hesap"], "klasor": m["klasor"], "etiket": m.get("etiket", ""), "tarih": m["tarih"],
            "kimden": m["kimden"], "kime": m["kime"], "konu": m["konu"], "okundu": m.get("okundu", True), "ekler": m.get("ekler", [])}


@tool(
    "Mailleri arar ve EN YENİDEN EN ESKİYE sıralı liste döndürür. Birden çok maili özetlemek için "
    "govde_ekle=true kullan; mailleri tek tek mail_oku ile açma.",
    {
        "hesap": ("string", "kisisel | okul | is | hepsi (varsayılan hepsi). 'iş mailim' = is, 'okul mailim' = okul"),
        "sorgu": ("string", "konu veya gövdede aranacak kelime (boş = hepsi)"),
        "kimden": ("string", "gönderen adı ya da adresinin bir parçası (ör. 'selin')"),
        "klasor": ("string", "inbox, sent ya da hepsi (varsayılan inbox)"),
        "tarih": ("string", "yalnız bu günün mailleri, YYYY-MM-DD"),
        "etiket": ("string", "YALNIZ kullanıcı bir klasör adı söylerse: tanitim | bulten | kargo. 'Okul bildirimleri' bir klasör DEĞİL, etiket verme"),
        "sadece_okunmamis": ("boolean", "yalnız okunmamışlar"),
        "govde_ekle": ("boolean", "her mailin gövdesinin ilk 500 karakterini de ekle"),
        "limit": ("integer", "en fazla kaç mail (varsayılan 20)"),
    },
)
def mail_ara(ctx, hesap: str = "hepsi", sorgu: str = "", kimden: str = "", klasor: str = "inbox", tarih: str = "", etiket: str = "",
             sadece_okunmamis: bool = False, govde_ekle: bool = False, limit: int = 20):
    kisi = {k["email"]: f'{k["ad"]} {k.get("rol", "")}' for k in kisiler(ctx).get("kisiler", [])}
    sonuc = []
    for m in mailler(ctx, hesap):
        if klasor != "hepsi" and m["klasor"] != klasor:
            continue
        if sadece_okunmamis and m.get("okundu", True):
            continue
        if kimden and not _eslesir(kimden, m["kimden"] + " " + kisi.get(m["kimden"], "")):
            continue
        if sorgu and not _eslesir(sorgu, f'{m["konu"]} {m["govde"]} {m["kimden"]} {kisi.get(m["kimden"], "")}'):
            continue
        if tarih and not m["tarih"].startswith(tarih.strip()[:10]):
            continue
        if etiket and m.get("etiket", "") != etiket.strip().lower():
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


@tool("Bir mailin tamamını okur.", {"mail_id": ("string", "ör. m028 ya da i003")}, required=["mail_id"])
def mail_oku(ctx, mail_id: str):
    for m in mailler(ctx, "hepsi"):
        if m["id"] == mail_id:
            return m
    return {"hata": f"{mail_id} bulunamadı"}


@tool(
    "Kişi ya da grup adından e-posta adresi bulur. Grup adı verilirse (ör. 'ekip') üyeleri döner.",
    {"ad": ("string", "kişi adı, soyadı ya da grup adı")},
    required=["ad"],
)
def kisi_bul(ctx, ad: str):
    p = kisiler(ctx)
    a = _kok(ad)
    gruplar = p.get("gruplar", {})
    if a in gruplar:
        uye = [k for k in p.get("kisiler", []) if k["email"] in gruplar[a]]
        return {"grup": a, "uyeler": [{"ad": k["ad"], "email": k["email"]} for k in uye]}
    bulunan = [k for k in p.get("kisiler", []) if a in k["ad"].lower() or a in k["email"].lower()
               or a in k.get("rol", "").lower() or (a.startswith("anne") and "annesi" in k.get("rol", "").lower())]
    return {"kisiler": bulunan} if bulunan else {"hata": f"'{ad}' bulunamadı"}


@tool(
    "Mail TASLAĞI kaydeder (göndermez). Alıcılar e-posta adresi olmalı. Kalite ajanı taslakları otomatik denetler.",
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


@tool("Kayıtlı taslakları listeler (kalite denetimi sonucuyla).", {"limit": ("integer", "en fazla kaç taslak")})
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
    if row["kalite"] == "reddedildi":
        return {"hata": "Kalite denetimi bu taslağı reddetti, önce düzelt.", "kalite_notu": row["kalite_notu"]}
    # Sentetik mod: gerçekten gönderilmez, yalnız durum değişir.
    ctx.mem.db.execute("UPDATE taslaklar SET durum='gonderildi' WHERE id=?", (taslak_id,))
    ctx.mem.db.commit()
    return {"durum": "gönderildi (sentetik mod)", "taslak_id": taslak_id}


@tool(
    "Mailleri OKUNDU (ya da okunmadı) işaretler. Geri alınabilir, onay gerekmez.",
    {"mail_idler": ("array", "işaretlenecek mail id'leri; boş + hepsi=true ise tüm okunmamışlar"),
     "hepsi": ("boolean", "tüm okunmamış gelen mailleri işaretle"), "hesap": ("string", "hepsi=true ile: kisisel | okul | is | hepsi"),
     "okundu": ("boolean", "true = okundu (varsayılan), false = okunmadı")},
)
def mail_okundu_yap(ctx, mail_idler: list | None = None, hepsi: bool = False, hesap: str = "hepsi", okundu: bool = True):
    hedef = list(mail_idler or [])
    if hepsi or not hedef:
        hedef = [m["id"] for m in mailler(ctx, hesap) if m["klasor"] == "inbox" and m.get("okundu", True) != okundu]
    for mid in hedef:
        ctx.mem.db.execute(
            "INSERT INTO mail_durum (mail_id, okundu, zaman) VALUES (?, ?, datetime('now')) "
            "ON CONFLICT(mail_id) DO UPDATE SET okundu=excluded.okundu, zaman=excluded.zaman", (mid, int(okundu)))
    ctx.mem.db.commit()
    return {"isaretlenen": len(hedef), "mail_idler": hedef, "okundu": okundu}


@tool(
    "TEK bir maili siler. Geri alınamaz; insan onayı gerekir. Toplu silme yapılmaz: her mail için ayrı onay.",
    {"mail_id": ("string", "silinecek mailin id'si")},
    required=["mail_id"],
)
def mail_sil(ctx, mail_id: str):
    if not any(m["id"] == mail_id for m in mailler(ctx, "hepsi")):
        return {"hata": f"{mail_id} bulunamadı"}
    ctx.mem.db.execute(
        "INSERT INTO mail_durum (mail_id, silindi, zaman) VALUES (?, 1, datetime('now')) "
        "ON CONFLICT(mail_id) DO UPDATE SET silindi=1, zaman=excluded.zaman", (mail_id,))
    ctx.mem.db.commit()
    return {"silindi": mail_id}
