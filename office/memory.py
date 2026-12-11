"""Ortak katman: tek SQLite dosyası (memory/office.db).

Tablolar: gorevler, trace, onaylar, hatirlaticilar, tercihler, etkinlikler, taslaklar.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS gorevler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metin TEXT NOT NULL,
    plan TEXT,
    cevap TEXT,
    durum TEXT DEFAULT 'basladi',
    baslangic TEXT,
    bitis TEXT
);
CREATE TABLE IF NOT EXISTS trace (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gorev_id INTEGER,
    ajan TEXT,
    model TEXT,
    giris_token INTEGER,
    cikis_token INTEGER,
    sure_s REAL,
    maliyet_usd REAL,
    olay TEXT DEFAULT 'llm',
    detay TEXT,
    zaman TEXT
);
CREATE TABLE IF NOT EXISTS onaylar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gorev_id INTEGER,
    ajan TEXT,
    eylem TEXT,
    arguman TEXT,
    karar TEXT,
    zaman TEXT
);
CREATE TABLE IF NOT EXISTS hatirlaticilar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metin TEXT NOT NULL,
    zaman TEXT NOT NULL,
    kaynak TEXT,
    durum TEXT DEFAULT 'bekliyor',
    eklenme TEXT
);
CREATE TABLE IF NOT EXISTS tercihler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metin TEXT NOT NULL,
    eklenme TEXT
);
CREATE TABLE IF NOT EXISTS etkinlikler (
    id TEXT PRIMARY KEY,
    baslik TEXT,
    baslangic TEXT,
    bitis TEXT,
    yer TEXT,
    katilimcilar TEXT,
    tur TEXT
);
CREATE TABLE IF NOT EXISTS taslaklar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gorev_id INTEGER,
    kime TEXT,
    cc TEXT,
    konu TEXT,
    govde TEXT,
    yanit_mail_id TEXT,
    durum TEXT DEFAULT 'taslak',
    zaman TEXT
);
CREATE TABLE IF NOT EXISTS calisma_plani (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ders TEXT,
    konu TEXT,
    baslangic TEXT,
    bitis TEXT,
    etkinlik_id TEXT,
    durum TEXT DEFAULT 'planlandi'
);
CREATE TABLE IF NOT EXISTS basvurular (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ilan_id TEXT,
    baslik TEXT,
    firma TEXT,
    durum TEXT,
    son_basvuru TEXT,
    eksik_belgeler TEXT,
    notlar TEXT,
    zaman TEXT
);
CREATE TABLE IF NOT EXISTS bildirimler (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ajan TEXT,
    tetikleyici TEXT,
    metin TEXT,
    zaman TEXT,
    okundu INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS gorulenler (
    tip TEXT,
    anahtar TEXT,
    zaman TEXT,
    PRIMARY KEY (tip, anahtar)
);
CREATE TABLE IF NOT EXISTS mail_durum (
    mail_id TEXT PRIMARY KEY,
    okundu INTEGER,
    silindi INTEGER DEFAULT 0,
    zaman TEXT
);
CREATE TABLE IF NOT EXISTS takip_konulari (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    konu TEXT UNIQUE,
    eklenme TEXT
);
"""

MIGRASYONLAR = [
    "ALTER TABLE taslaklar ADD COLUMN kalite TEXT",
    "ALTER TABLE taslaklar ADD COLUMN kalite_notu TEXT",
]


def _ts() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Memory:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)  # arayüz: görev ayrı iş parçacığında koşar
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        for sql in MIGRASYONLAR:  # eski veritabanlarına yeni sütunları ekle
            try:
                self.db.execute(sql)
            except sqlite3.OperationalError:
                pass
        self.db.commit()

    # --- görevler -------------------------------------------------------
    def gorev_baslat(self, metin: str) -> int:
        cur = self.db.execute(
            "INSERT INTO gorevler (metin, baslangic) VALUES (?, ?)", (metin, _ts())
        )
        self.db.commit()
        return cur.lastrowid

    def gorev_bitir(self, gorev_id: int, plan: dict | None, cevap: str, durum: str = "bitti"):
        self.db.execute(
            "UPDATE gorevler SET plan=?, cevap=?, durum=?, bitis=? WHERE id=?",
            (json.dumps(plan, ensure_ascii=False) if plan else None, cevap, durum, _ts(), gorev_id),
        )
        self.db.commit()

    # --- trace ve bütçe -----------------------------------------------
    def trace_ekle(self, gorev_id, ajan, model="", giris=0, cikis=0, sure=0.0, maliyet=0.0, olay="llm", detay=None):
        self.db.execute(
            "INSERT INTO trace (gorev_id, ajan, model, giris_token, cikis_token, sure_s, maliyet_usd, olay, detay, zaman)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            (gorev_id, ajan, model, giris, cikis, round(sure, 3), maliyet, olay,
             json.dumps(detay, ensure_ascii=False) if detay is not None else None, _ts()),
        )
        self.db.commit()

    def bugun_harcanan(self, ajan: str | None = None) -> float:
        q = "SELECT COALESCE(SUM(maliyet_usd),0) FROM trace WHERE substr(zaman,1,10)=?"
        args: list = [date.today().isoformat()]
        if ajan:
            q += " AND ajan=?"
            args.append(ajan)
        return float(self.db.execute(q, args).fetchone()[0])

    def bu_ay_harcanan(self) -> float:
        ay = date.today().isoformat()[:7]
        return float(self.db.execute(
            "SELECT COALESCE(SUM(maliyet_usd),0) FROM trace WHERE substr(zaman,1,7)=?", (ay,)
        ).fetchone()[0])

    def son_trace(self, limit: int = 30) -> list[sqlite3.Row]:
        return self.db.execute(
            "SELECT t.*, g.metin FROM trace t LEFT JOIN gorevler g ON g.id=t.gorev_id "
            "ORDER BY t.id DESC LIMIT ?", (limit,)
        ).fetchall()

    # --- onaylar --------------------------------------------------------
    def onay_kaydet(self, gorev_id, ajan, eylem, arguman, karar):
        self.db.execute(
            "INSERT INTO onaylar (gorev_id, ajan, eylem, arguman, karar, zaman) VALUES (?,?,?,?,?,?)",
            (gorev_id, ajan, eylem, json.dumps(arguman, ensure_ascii=False), karar, _ts()),
        )
        self.db.commit()

    # --- tercihler (uzun dönem hafıza) ----------------------------------
    def tercihler(self) -> list[str]:
        return [r["metin"] for r in self.db.execute("SELECT metin FROM tercihler ORDER BY id")]

    def tercih_ekle(self, metin: str) -> int:
        cur = self.db.execute("INSERT INTO tercihler (metin, eklenme) VALUES (?,?)", (metin, _ts()))
        self.db.commit()
        return cur.lastrowid

    # --- proaktif: bildirimler ve görülen olaylar -------------------------
    def bildirim_ekle(self, ajan: str, tetikleyici: str, metin: str) -> int:
        cur = self.db.execute(
            "INSERT INTO bildirimler (ajan, tetikleyici, metin, zaman) VALUES (?,?,?,?)",
            (ajan, tetikleyici, metin, _ts()),
        )
        self.db.commit()
        return cur.lastrowid

    def goruldu_mu(self, tip: str, anahtar: str) -> bool:
        return self.db.execute("SELECT 1 FROM gorulenler WHERE tip=? AND anahtar=?", (tip, anahtar)).fetchone() is not None

    def goruldu(self, tip: str, anahtar: str):
        self.db.execute("INSERT OR IGNORE INTO gorulenler VALUES (?,?,?)", (tip, anahtar, _ts()))
        self.db.commit()

    def basvurulari_yukle(self, basvurular_json: Path):
        if self.db.execute("SELECT COUNT(*) FROM basvurular").fetchone()[0] > 0 or not basvurular_json.exists():
            return
        for b in json.loads(basvurular_json.read_text(encoding="utf-8")).get("basvurular", []):
            self.db.execute(
                "INSERT INTO basvurular (ilan_id, baslik, firma, durum, notlar, zaman) VALUES (?,?,?,?,?,?)",
                (b["ilan_id"], b["baslik"], b["firma"], b["durum"], b.get("not", ""), b.get("tarih", _ts())),
            )
        self.db.commit()

    # --- takvim (sentetik takvim ilk açılışta yüklenir) -------------------
    def takvim_yukle(self, calendar_json: Path):
        if self.db.execute("SELECT COUNT(*) FROM etkinlikler").fetchone()[0] > 0:
            return
        if not calendar_json.exists():
            return
        data = json.loads(calendar_json.read_text(encoding="utf-8"))
        for e in data.get("etkinlikler", []):
            self.db.execute(
                "INSERT INTO etkinlikler VALUES (?,?,?,?,?,?,?)",
                (e["id"], e["baslik"], e["baslangic"], e["bitis"], e.get("yer", ""),
                 json.dumps(e.get("katilimcilar", []), ensure_ascii=False), e.get("tur", "")),
            )
        self.db.commit()
