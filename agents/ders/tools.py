"""Ders ve sınav planlama tool'ları.

Gerçek entegrasyonlar: yerel dosya sistemi (sınav programı ve ders konu dosyaları),
SQLite takvim, ICS dışa aktarma (Google/Outlook takvimine içe aktarılabilir)."""
from __future__ import annotations

from datetime import datetime, timezone

from office.ortak import aralikta, bos_araliklar, dt, etkinlik_kaydet, etkinlikler
from office.tools import tool


def _sinavlar(ctx) -> list[dict]:
    return (ctx.json_oku("okul/sinavlar.json") or {}).get("sinavlar", [])


def _eslesir(s: dict, ders: str) -> bool:
    d = ders.lower().strip()
    return not d or any(d in (s.get(k) or "").lower() for k in ("ders", "ders_kodu", "kisa_ad"))


@tool("Sınav programını döndürür (okul sistemi dışa aktarımı).", {"ders": ("string", "ders adı, kodu ya da kısaltması (ör. 'MMY'); boş = hepsi")})
def sinav_programi(ctx, ders: str = ""):
    return {"sinavlar": [s for s in _sinavlar(ctx) if _eslesir(s, ders)]}


@tool("Dersin final konu dağılımını (konular, haftalar, ağırlıklar, hocanın notları) döndürür.", {"ders": ("string", "ders adı, kodu ya da kısaltması")}, required=["ders"])
def konu_dagilimi(ctx, ders: str):
    klasor = ctx.data_dir / "okul" / "dersler"
    if not klasor.exists():
        return {"hata": "ders klasörü yok"}
    d = ders.lower()
    eslesen = [s for s in _sinavlar(ctx) if _eslesir(s, ders)]
    kodlar = {s["ders_kodu"].lower() for s in eslesen}
    for f in sorted(klasor.glob("*.md")):
        icerik = f.read_text(encoding="utf-8")
        if f.stem.split("_")[0].lower() in kodlar or d in f.stem.lower() or d in icerik.lower()[:200]:
            return {"dosya": f.name, "icerik": icerik}
    return {"hata": f"'{ders}' için konu dağılımı bulunamadı", "mevcut": [f.name for f in klasor.glob("*.md")]}


@tool(
    "Takvimde verilen aralıktaki BOŞ zamanları bulur (her gün gun_bas–gun_bit saatleri arasında).",
    {"baslangic": ("string", "ISO tarih-saat"), "bitis": ("string", "ISO tarih-saat"),
     "min_dk": ("integer", "en kısa boşluk, dk (varsayılan 60)"),
     "gun_bas": ("integer", "günün başlangıç saati (varsayılan 9)"), "gun_bit": ("integer", "günün bitiş saati (varsayılan 22)")},
    required=["baslangic", "bitis"],
)
def bos_zamanlar(ctx, baslangic: str, bitis: str, min_dk: int = 60, gun_bas: int = 9, gun_bit: int = 22):
    bas = max(dt(baslangic, ctx), ctx.now)
    return {"bosluklar": bos_araliklar(ctx, bas, dt(bitis, ctx), gun_bas, gun_bit, min_dk)}


@tool(
    "Takvime bir çalışma bloğu ekler ve çalışma planına kaydeder. Çakışma varsa EKLEMEZ.",
    {"ders": ("string", "ders adı"), "konu": ("string", "çalışılacak konu"),
     "baslangic": ("string", "ISO tarih-saat"), "bitis": ("string", "ISO tarih-saat")},
    required=["ders", "konu", "baslangic", "bitis"],
)
def calisma_blogu_ekle(ctx, ders: str, konu: str, baslangic: str, bitis: str):
    bas, bit = dt(baslangic, ctx), dt(bitis, ctx)
    if bit <= bas:
        return {"hata": "bitiş başlangıçtan sonra olmalı"}
    cakisan = aralikta(ctx, bas, bit)
    if cakisan:
        return {"hata": "çakışma var, eklenmedi", "cakisanlar": [{"id": e["id"], "baslik": e["baslik"], "baslangic": e["baslangic"]} for e in cakisan]}
    eid = etkinlik_kaydet(ctx, f"Çalışma: {ders} – {konu}", bas, bit, tur="calisma")
    cur = ctx.mem.db.execute(
        "INSERT INTO calisma_plani (ders, konu, baslangic, bitis, etkinlik_id) VALUES (?,?,?,?,?)",
        (ders, konu, bas.isoformat(), bit.isoformat(), eid),
    )
    ctx.mem.db.commit()
    return {"plan_id": cur.lastrowid, "etkinlik_id": eid}


@tool("Çalışma planını listeler.", {"ders": ("string", "boş = hepsi"), "durum": ("string", "planlandi | kacirildi | hepsi")})
def calisma_planini_listele(ctx, ders: str = "", durum: str = "hepsi"):
    rows = [dict(r) for r in ctx.mem.db.execute("SELECT * FROM calisma_plani ORDER BY baslangic")]
    if ders:
        rows = [r for r in rows if ders.lower() in r["ders"].lower()]
    if durum != "hepsi":
        rows = [r for r in rows if r["durum"] == durum]
    return {"plan": rows, "toplam_dk": sum(int((dt(r["bitis"], ctx) - dt(r["baslangic"], ctx)).total_seconds() // 60) for r in rows)}


@tool("Bir çalışma bloğunu 'kaçırıldı' olarak işaretler ve takvimden kaldırır (yeniden planlamak için).", {"plan_id": ("integer", "plan id")}, required=["plan_id"])
def blok_kacirildi(ctx, plan_id: int):
    r = ctx.mem.db.execute("SELECT * FROM calisma_plani WHERE id=?", (plan_id,)).fetchone()
    if not r:
        return {"hata": "plan bulunamadı"}
    ctx.mem.db.execute("UPDATE calisma_plani SET durum='kacirildi' WHERE id=?", (plan_id,))
    ctx.mem.db.execute("DELETE FROM etkinlikler WHERE id=?", (r["etkinlik_id"],))
    ctx.mem.db.commit()
    return {"kacirildi": dict(r)}


@tool("Sınav programındaki sınavlardan takvimde OLMAYANLARI takvime ekler.", {})
def sinavlari_takvime_isle(ctx):
    mevcut = etkinlikler(ctx)
    eklenen, zaten = [], []
    for s in _sinavlar(ctx):
        bas, bit = dt(s["baslangic"], ctx), dt(s["bitis"], ctx)
        var = any(e["tur"] == "sinav" and dt(e["baslangic"], ctx) == bas for e in mevcut)
        if var:
            zaten.append(s["ders"])
            continue
        eid = etkinlik_kaydet(ctx, f"FİNAL: {s['ders']}", bas, bit, yer=s.get("yer", ""), tur="sinav")
        eklenen.append({"ders": s["ders"], "etkinlik_id": eid, "baslangic": s["baslangic"]})
    return {"eklenen": eklenen, "zaten_takvimde": zaten}


@tool(
    "Sınav ve çalışma bloklarını .ics dosyası olarak dışa aktarır (Google/Outlook takvimine içe aktarılabilir).",
    {"turler": ("array", "hangi türler (varsayılan ['sinav','calisma'])"), "dosya_adi": ("string", "ör. final_plani.ics")},
)
def ics_disa_aktar(ctx, turler: list | None = None, dosya_adi: str = "final_plani.ics"):
    turler = turler or ["sinav", "calisma"]
    def f(d):
        return dt(d, ctx).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    satirlar = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//KNS Studio//ders ajani//TR"]
    sayi = 0
    for e in etkinlikler(ctx):
        if e["tur"] not in turler:
            continue
        sayi += 1
        satirlar += ["BEGIN:VEVENT", f"UID:{e['id']}@kns.studio", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
                     f"DTSTART:{f(e['baslangic'])}", f"DTEND:{f(e['bitis'])}",
                     f"SUMMARY:{e['baslik']}", f"LOCATION:{e['yer'] or ''}", "END:VEVENT"]
    satirlar.append("END:VCALENDAR")
    yol = ctx.cikti("takvim", dosya_adi if dosya_adi.endswith(".ics") else dosya_adi + ".ics")
    yol.write_text("\r\n".join(satirlar) + "\r\n", encoding="utf-8")
    return {"dosya": str(yol), "etkinlik_sayisi": sayi}


# --- belgeler (PDF) -----------------------------------------------------------
def _belge_klasoru(ctx):
    return ctx.klasor("belgeler")


@tool("Belgeler klasöründeki dosyaları EN YENİDEN eskiye listeler. 'Attığım PDF' = en yeni PDF.", {})
def belgeleri_listele(ctx):
    k = _belge_klasoru(ctx)
    if not k.exists():
        return {"hata": f"klasör yok: {k}"}
    dosyalar = sorted((f for f in k.rglob("*") if f.suffix.lower() in {".pdf", ".md", ".txt"}), key=lambda f: f.stat().st_mtime, reverse=True)
    return {"belgeler": [{"dosya": str(f.relative_to(k)), "boyut_kb": round(f.stat().st_size / 1024, 1)} for f in dosyalar]}


@tool(
    "Bir PDF (ya da .md/.txt) belgesinin metnini sayfa sayfa okur. Not: PDF'teki altı çizili/kalın biçim metne geçmez.",
    {"dosya": ("string", "belgeleri_listele'deki dosya adı"), "sayfalar": ("string", "ör. '1-3' (boş = hepsi, en fazla 20 sayfa)")},
    required=["dosya"],
)
def pdf_oku(ctx, dosya: str, sayfalar: str = ""):
    k = _belge_klasoru(ctx).resolve()
    f = (k / dosya).resolve()
    if k not in f.parents or not f.exists():
        return {"hata": "dosya bulunamadı"}
    if f.suffix.lower() != ".pdf":
        return {"dosya": dosya, "metin": f.read_text(encoding="utf-8")[:30000]}
    from pypdf import PdfReader
    r = PdfReader(str(f))
    n = len(r.pages)
    bas, bit = 1, min(n, 20)
    if sayfalar:
        a, _, b = sayfalar.partition("-")
        bas, bit = int(a), int(b or a)
    metin = [f"--- sayfa {i} ---\n{(r.pages[i - 1].extract_text() or '').strip()}" for i in range(max(1, bas), min(n, bit) + 1)]
    return {"dosya": dosya, "sayfa_sayisi": n, "metin": "\n".join(metin)[:30000]}
