"""Tarayıcı arayüzü: sekretere görev ver, ajanların çalışmasını canlı izle, onayla/reddet, zamanı ileri sar.

  uv run kns --arayuz        -> http://localhost:8765

Yalnız bu bilgisayardan erişilir (127.0.0.1). Ek paket gerekmez.
Aynı anda tek görev koşar (arayüz yeni görevi önceki bitene kadar bekletir).
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from office.config import ROOT

HTML = Path(__file__).with_name("arayuz.html")


class Ofis:
    def __init__(self, db_yolu: Path | None = None):
        from office.cli import ofisi_kur
        self.db_yolu = db_yolu or ROOT / "memory" / "office.db"
        self.cfg, self.mem, self.ajanlar, self.sekreter, self._yeni_ctx = ofisi_kur(onay_fn=self._onay, db_path=self.db_yolu)
        self.isler: dict[str, dict] = {}
        self.kilit = threading.Lock()
        self.aktif: str | None = None
        self.yerel = threading.local()
        self.simdi_kaydirma = None  # proaktif sarma sonrası 'şimdi'

    # --- onay: ajan bekler, kullanıcı arayüzden karar verir -------------------
    def _onay(self, ajan: str, eylem: str, arguman: dict) -> bool:
        is_id = getattr(self.yerel, "is_id", None)
        if not is_id:
            return False
        ev = threading.Event()
        is_ = self.isler[is_id]
        is_["onay"] = {"ajan": ajan, "eylem": eylem, "arguman": arguman, "karar": None}
        is_["_onay_ev"] = ev
        ev.wait(timeout=300)
        karar = bool(is_["onay"] and is_["onay"]["karar"])
        is_["onaylar"].append({"ajan": ajan, "eylem": eylem, "karar": "onaylandı" if karar else "reddedildi"})
        is_["onay"] = None
        return karar

    def onay_ver(self, is_id: str, karar: bool) -> bool:
        is_ = self.isler.get(is_id)
        if not is_ or not is_.get("onay"):
            return False
        is_["onay"]["karar"] = karar
        is_["_onay_ev"].set()
        return True

    # --- görev ------------------------------------------------------------------
    def gorev_baslat(self, metin: str) -> tuple[str | None, str]:
        with self.kilit:
            if self.aktif:
                return None, "Önceki görev hâlâ çalışıyor."
            is_id = uuid.uuid4().hex[:8]
            self.isler[is_id] = {"id": is_id, "tur": "gorev", "metin": metin, "durum": "calisiyor", "baslangic": time.time(),
                                 "gorev_idler": [], "onay": None, "onaylar": [], "cevap": "", "sonuc_durum": "", "cagrilan": []}
            self.aktif = is_id
        threading.Thread(target=self._gorev_kos, args=(is_id,), daemon=True).start()
        return is_id, ""

    def _ctx(self):
        ctx = self._yeni_ctx()
        if self.simdi_kaydirma:
            ctx.now = self.simdi_kaydirma
        return ctx

    def _gorev_kos(self, is_id: str):
        is_ = self.isler[is_id]
        self.yerel.is_id = is_id
        try:
            ctx = self._ctx()
            ctx.onay_fn = self._onay
            eski = self.mem.gorev_baslat

            def kaydet(metin):  # sekreterin açtığı görev id'sini yakala (canlı trace için)
                gid = eski(metin)
                is_["gorev_idler"].append(gid)
                return gid
            self.mem.gorev_baslat = kaydet
            try:
                s = self.sekreter.handle(is_["metin"], ctx)
            finally:
                self.mem.gorev_baslat = eski
            is_.update(cevap=s.cevap, sonuc_durum=s.durum, cagrilan=s.cagrilan_ajanlar, durum="bitti")
        except Exception as e:
            is_.update(cevap=f"Hata: {e}", sonuc_durum="hata", durum="bitti")
        finally:
            is_["bitis"] = time.time()
            self.aktif = None

    # --- proaktif: zamanı ileri sar ----------------------------------------------
    def proaktif(self, zaman: str) -> tuple[str | None, str]:
        with self.kilit:
            if self.aktif:
                return None, "Önceki görev hâlâ çalışıyor."
            is_id = uuid.uuid4().hex[:8]
            self.isler[is_id] = {"id": is_id, "tur": "proaktif", "metin": f"Zaman ileri sarıldı: {zaman.replace('T', ' ')}",
                                 "durum": "calisiyor", "baslangic": time.time(), "gorev_idler": [], "onay": None, "onaylar": [],
                                 "cevap": "", "sonuc_durum": "", "cagrilan": [], "bildirimler": []}
            self.aktif = is_id
        threading.Thread(target=self._proaktif_kos, args=(is_id, zaman), daemon=True).start()
        return is_id, ""

    def _proaktif_kos(self, is_id: str, zaman: str):
        from office.config import now
        from office.context import hep_hayir
        from office.scheduler import Zamanlayici
        is_ = self.isler[is_id]
        try:
            hedef = datetime.fromisoformat(zaman)
            if not hedef.tzinfo:
                hedef = hedef.replace(tzinfo=now(self.cfg).tzinfo)

            def ctx_fn():
                c = self._yeni_ctx()
                c.onay_fn = hep_hayir
                return c
            eski = self.mem.gorev_baslat

            def kaydet(metin):
                gid = eski(metin)
                is_["gorev_idler"].append(gid)
                return gid
            self.mem.gorev_baslat = kaydet
            try:
                z = Zamanlayici(self.ajanlar, self.mem, ctx_fn, yazdir=lambda *_: None)
                z.taban_olustur(now(self.cfg))
                sonuc = z.tik(hedef)
            finally:
                self.mem.gorev_baslat = eski
            self.simdi_kaydirma = hedef
            is_["bildirimler"] = sonuc
            is_["cagrilan"] = [r["ajan"] for r in sonuc]
            is_["cevap"] = "\n\n".join(f"**🔔 {r['ajan']}** ({r['tetikleyici']})\n\n{r['cikti']}" for r in sonuc) or \
                "Bu anda tetiklenen bir şey olmadı."
            is_.update(sonuc_durum="plan", durum="bitti")
        except Exception as e:
            is_.update(cevap=f"Hata: {e}", sonuc_durum="hata", durum="bitti")
        finally:
            is_["bitis"] = time.time()
            self.aktif = None

    # --- okuma (her istek kendi bağlantısıyla) ---------------------------------------
    def _oku(self, sql, *a):
        db = sqlite3.connect(self.db_yolu)
        db.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in db.execute(sql, a)]
        finally:
            db.close()

    def is_durumu(self, is_id: str) -> dict | None:
        is_ = self.isler.get(is_id)
        if not is_:
            return None
        adimlar = []
        if is_["gorev_idler"]:
            soru = ",".join("?" * len(is_["gorev_idler"]))
            adimlar = self._oku(f"SELECT ajan, olay, model, detay, giris_token, cikis_token, sure_s, maliyet_usd FROM trace "
                                f"WHERE gorev_id IN ({soru}) ORDER BY id", *is_["gorev_idler"])
        for a in adimlar:
            if a["detay"]:
                try:
                    a["detay"] = json.loads(a["detay"])
                except Exception:
                    pass
        bitis = is_.get("bitis") or time.time()
        return {k: v for k, v in is_.items() if not k.startswith("_")} | {
            "adimlar": adimlar, "sure": round(bitis - is_["baslangic"], 1),
            "token": sum((a["giris_token"] or 0) + (a["cikis_token"] or 0) for a in adimlar),
            "maliyet": round(sum(a["maliyet_usd"] or 0 for a in adimlar), 5)}

    def ozet(self) -> dict:
        from office.config import now
        bugun = self._oku("SELECT COALESCE(SUM(maliyet_usd),0) usd, COUNT(*) n FROM trace WHERE olay='llm' "
                          "AND substr(zaman,1,10)=date('now','localtime')")[0]
        return {
            "simdi": (self.simdi_kaydirma or now(self.cfg)).strftime("%d.%m.%Y %H:%M"),
            "sentetik": self.cfg.get("ofis", {}).get("veri_modu") == "sentetik",
            "ajanlar": [{"ad": a.ad, "rol": a.rol, "model": a.modeller[0].split("/")[-1], "yerel": a.sadece_yerel,
                         "onayli": sorted(a.onay_gerekenler)} for a in self.ajanlar.values()],
            "bugun_usd": round(bugun["usd"], 4), "bugun_cagri": bugun["n"],
            "bildirimler": self._oku("SELECT ajan, tetikleyici, metin, zaman FROM bildirimler ORDER BY id DESC LIMIT 6"),
            "aktif": self.aktif,
        }


def calistir(port: int = 8765):
    ofis = Ofis()

    class H(BaseHTTPRequestHandler):
        def _json(self, veri, kod=200):
            govde = json.dumps(veri, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(kod)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(govde)))
            self.end_headers()
            self.wfile.write(govde)

        def _govde(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            try:
                return json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                return {}

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                govde = HTML.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(govde)))
                self.end_headers()
                self.wfile.write(govde)
            elif self.path == "/api/ozet":
                self._json(ofis.ozet())
            elif self.path.startswith("/api/is/"):
                d = ofis.is_durumu(self.path.rsplit("/", 1)[-1])
                self._json(d or {"hata": "yok"}, 200 if d else 404)
            else:
                self._json({"hata": "yok"}, 404)

        def do_POST(self):
            g = self._govde()
            if self.path == "/api/gorev":
                metin = (g.get("metin") or "").strip()
                if not metin:
                    return self._json({"hata": "Görev boş."}, 400)
                is_id, hata = ofis.gorev_baslat(metin)
                self._json({"id": is_id} if is_id else {"hata": hata}, 200 if is_id else 409)
            elif self.path == "/api/onay":
                self._json({"ok": ofis.onay_ver(g.get("id", ""), bool(g.get("karar")))})
            elif self.path == "/api/proaktif":
                is_id, hata = ofis.proaktif(g.get("zaman") or "2026-12-08T17:30")
                self._json({"id": is_id} if is_id else {"hata": hata}, 200 if is_id else 409)
            else:
                self._json({"hata": "yok"}, 404)

        def log_message(self, *a):
            pass

    print(f"KNS Studio arayüzü: http://localhost:{port}  (Ctrl+C ile kapat)")
    try:
        ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
    except KeyboardInterrupt:
        print("\nArayüz kapandı.")
