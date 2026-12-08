"""Proaktif çalışma: ajanlar sen sormadan iş yapar.

agent.yaml -> triggers:
  - cron: "0 8 * * 1"                 # dakika saat gün ay haftanın_günü (0/7=Pazar)
    gorev: "..."
  - event: yeni_mail                  # hesap: is|okul|kisisel|hepsi, sorgu: kelime (opsiyonel)
  - event: yeni_dosya                 # klasor: office.yaml klasorler.<ad>
  - event: etkinlik_yaklasiyor        # dakika: 30, turler: [toplanti, ...]
  - event: yeni_taslak
    gorev: "... {olay} ..."           # {olay} = olayın kısa açıklaması

Sentetik modda saat office.yaml'daki 'simdi'den başlar ve gerçek zamanla ilerler.
--simule ZAMAN [--bitis ZAMAN] ile belirli bir anı (ya da aralığı dakika dakika) çalıştırırsın.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta

from office.ortak import dt, etkinlikler, mailler


# --- cron ---------------------------------------------------------------------
def _alan_eslesir(alan: str, deger: int, en_kucuk: int, en_buyuk: int) -> bool:
    for parca in alan.split(","):
        adim = 1
        if "/" in parca:
            parca, a = parca.split("/", 1)
            adim = int(a)
        if parca in ("*", ""):
            bas, bit = en_kucuk, en_buyuk
        elif "-" in parca:
            bas, bit = map(int, parca.split("-", 1))
        else:
            bas = bit = int(parca)
        if bas <= deger <= bit and (deger - bas) % adim == 0:
            return True
    return False


def cron_eslesir(ifade: str, t: datetime) -> bool:
    dk, sa, gun, ay, hg = ifade.split()
    cron_hg = (t.weekday() + 1) % 7  # Pazar=0
    hg_ok = _alan_eslesir(hg, cron_hg, 0, 6) or (cron_hg == 0 and _alan_eslesir(hg, 7, 0, 7))
    return (_alan_eslesir(dk, t.minute, 0, 59) and _alan_eslesir(sa, t.hour, 0, 23)
            and _alan_eslesir(gun, t.day, 1, 31) and _alan_eslesir(ay, t.month, 1, 12) and hg_ok)


# --- olaylar ---------------------------------------------------------------------
def _olaylar(ctx, tet: dict) -> list[tuple[str, str, str]]:
    """(tip, anahtar, açıklama) listesi. Görülenler daha sonra işaretlenir."""
    ev = tet.get("event")
    if ev == "yeni_mail":
        sorgu = (tet.get("sorgu") or "").lower()
        return [("mail", m["id"], f"{m['id']} | {m['hesap']} | {m['kimden']} | {m['konu']}")
                for m in mailler(ctx, tet.get("hesap", "hepsi"))
                if m["klasor"] == "inbox" and (not sorgu or sorgu in (m["konu"] + " " + m["govde"]).lower())]
    if ev == "yeni_dosya":
        k = ctx.klasor(tet.get("klasor", ""))
        if not k.exists():
            return []
        return [(f"dosya:{k}", f.name, f.name) for f in sorted(k.iterdir()) if f.suffix in {".md", ".txt"}]
    if ev == "etkinlik_yaklasiyor":
        dk = int(tet.get("dakika", 30))
        turler = set(tet.get("turler") or [])
        sonuc = []
        for e in etkinlikler(ctx):
            bas = dt(e["baslangic"], ctx)
            if ctx.now < bas <= ctx.now + timedelta(minutes=dk) and (not turler or e["tur"] in turler):
                sonuc.append(("etkinlik", f"{e['id']}@{e['baslangic']}", f"{e['baslik']} | {bas:%d.%m %H:%M} | {e['yer']} | {', '.join(e['katilimcilar'])}"))
        return sonuc
    if ev == "yeni_taslak":
        return [("taslak", str(r["id"]), f"taslak {r['id']}: {r['konu']} → {r['kime']}")
                for r in ctx.mem.db.execute("SELECT * FROM taslaklar WHERE kalite IS NULL AND durum='taslak'")]
    return []


class Zamanlayici:
    def __init__(self, ajanlar: dict, mem, yeni_ctx, yazdir=print):
        self.ajanlar = ajanlar
        self.mem = mem
        self.yeni_ctx = yeni_ctx
        self.yazdir = yazdir

    def taban_olustur(self, simdi: datetime):
        """İlk çalıştırmada mevcut her şeyi 'görüldü' say; yalnız bundan sonra gelenler tetiklesin."""
        ctx = self.yeni_ctx()
        ctx.now = simdi
        for ajan in self.ajanlar.values():
            for tet in ajan.tetikleyiciler:
                if "event" not in tet or tet["event"] == "etkinlik_yaklasiyor":
                    continue
                isaret = f"taban:{ajan.ad}:{tet['event']}:{tet.get('klasor', '')}"
                if self.mem.goruldu_mu("taban", isaret):
                    continue
                for tip, anahtar, _ in _olaylar(ctx, tet):
                    self.mem.goruldu(tip, anahtar)
                self.mem.goruldu("taban", isaret)

    def _calistir(self, ajan, tetikleyici: str, gorev: str, simdi: datetime) -> dict:
        ctx = self.yeni_ctx()
        ctx.now = simdi
        ctx.gorev_id = self.mem.gorev_baslat(f"[proaktif:{ajan.ad}] {gorev}")
        try:
            cikti = ajan.run(gorev, ctx)
            durum = "bitti"
        except Exception as e:
            cikti, durum = f"Hata: {e}", "hata"
        self.mem.gorev_bitir(ctx.gorev_id, {"proaktif": tetikleyici}, cikti, durum)
        self.mem.bildirim_ekle(ajan.ad, tetikleyici, cikti)
        _masaustu_bildirimi(f"KNS Studio · {ajan.ad}", cikti)
        self.yazdir(f"\n[{simdi:%d.%m %H:%M}] 🔔 {ajan.ad} ({tetikleyici})\n{cikti}")
        return {"ajan": ajan.ad, "tetikleyici": tetikleyici, "cikti": cikti}

    def tik(self, simdi: datetime) -> list[dict]:
        """Tek bir dakika için tüm tetikleyicileri kontrol eder."""
        simdi = simdi.replace(second=0, microsecond=0)
        sonuclar = []
        ctx = self.yeni_ctx()
        ctx.now = simdi
        for ajan in self.ajanlar.values():
            for tet in ajan.tetikleyiciler:
                gorev_kalibi = tet.get("gorev", "Proaktif görevini yap.")
                if "cron" in tet:
                    anahtar = f"{ajan.ad}:{tet['cron']}:{simdi.isoformat()}"
                    if cron_eslesir(tet["cron"], simdi) and not self.mem.goruldu_mu("cron", anahtar):
                        self.mem.goruldu("cron", anahtar)
                        sonuclar.append(self._calistir(ajan, f"cron {tet['cron']}", gorev_kalibi, simdi))
                elif "event" in tet:
                    for tip, anahtar, aciklama in _olaylar(ctx, tet):
                        if self.mem.goruldu_mu(tip, anahtar):
                            continue
                        self.mem.goruldu(tip, anahtar)
                        sonuclar.append(self._calistir(ajan, f"olay {tet['event']}", gorev_kalibi.replace("{olay}", aciklama), simdi))
        return sonuclar

    def aralik(self, bas: datetime, bit: datetime) -> list[dict]:
        sonuc, t = [], bas.replace(second=0, microsecond=0)
        while t <= bit:
            sonuc += self.tik(t)
            t += timedelta(minutes=1)
        return sonuc

    def dongu(self, baslangic_saati: datetime, aralik_sn: int = 30):
        """Saat baslangic_saati'nden başlar, gerçek zamanla ilerler. Ctrl+C ile durur."""
        gercek_bas = datetime.now()
        son = None
        self.yazdir(f"Proaktif mod açık. Saat: {baslangic_saati:%d.%m.%Y %H:%M}. Durdurmak için Ctrl+C.")
        try:
            while True:
                simdi = (baslangic_saati + (datetime.now() - gercek_bas)).replace(second=0, microsecond=0)
                if son is None:
                    self.tik(simdi)
                elif simdi > son:
                    self.aralik(son + timedelta(minutes=1), simdi)
                son = simdi
                time.sleep(aralik_sn)
        except KeyboardInterrupt:
            self.yazdir("\nProaktif mod kapandı.")


def _masaustu_bildirimi(baslik: str, metin: str):
    """plyer kuruluysa masaüstü bildirimi gösterir (opsiyonel: uv add plyer)."""
    try:
        from plyer import notification
        notification.notify(title=baslik, message=metin[:250], timeout=8)
    except Exception:
        pass
