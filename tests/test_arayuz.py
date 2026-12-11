"""Tarayıcı arayüzünün sunucu tarafı: görev akışı ve onay (onayla/reddet) — sahte LLM ile."""
from __future__ import annotations

import json
import time
from types import SimpleNamespace as NS

import office.llm as llm
from office.arayuz import Ofis


def _cevap(content=None, tool=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=[tool] if tool else None))], usage=NS(prompt_tokens=10, completion_tokens=5))


def _tc(_ad, **a):
    return NS(id="c1", function=NS(name=_ad, arguments=json.dumps(a)))


def _sahte(**kw):
    m = kw["messages"]
    sis = m[0]["content"] if m[0]["role"] == "system" else ""
    n = sum(1 for x in m if x["role"] == "assistant")
    if "ofisin sekreterisin" in sis:
        return _cevap('{"durum":"plan","adimlar":[{"ajan":"vardiya","gorev":"vardiyaları ekle"}]}')
    if "vardiya uzmanısın" in sis:
        if n == 0:
            return _cevap(tool=_tc("vardiyalari_takvime_ekle", vardiyalar=["2026-12-09T18:00:00+03:00/2026-12-09T22:00:00+03:00"]))
        return _cevap("Tamam.")
    return _cevap("Tamam.")


def _bekle(ofis, is_id, kosul, sure=10):
    t = time.time()
    while time.time() - t < sure:
        d = ofis.is_durumu(is_id)
        if kosul(d):
            return d
        time.sleep(0.05)
    raise AssertionError(f"zaman aşımı: {ofis.is_durumu(is_id)}")


def _ofis(tmp_path, monkeypatch):
    for k in list(llm.PROVIDER_KEYS.values()):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(llm.litellm, "completion", _sahte)
    return Ofis(tmp_path / "ui.db")


def _vardiya_sayisi(ofis):
    return ofis._oku("SELECT COUNT(*) n FROM etkinlikler WHERE tur='vardiya'")[0]["n"]


def test_onay_reddedilirse_eklenmez(tmp_path, monkeypatch):
    ofis = _ofis(tmp_path, monkeypatch)
    is_id, _ = ofis.gorev_baslat("vardiyalarımı takvime işle")
    assert ofis.gorev_baslat("ikinci görev")[0] is None              # aynı anda tek görev
    d = _bekle(ofis, is_id, lambda d: d["onay"])
    assert d["onay"]["eylem"] == "vardiyalari_takvime_ekle"
    ofis.onay_ver(is_id, False)
    d = _bekle(ofis, is_id, lambda d: d["durum"] == "bitti")
    assert d["onaylar"][0]["karar"] == "reddedildi" and _vardiya_sayisi(ofis) == 0
    assert {a["ajan"] for a in d["adimlar"]} >= {"sekreter", "vardiya"}


def test_onaylanirsa_eklenir(tmp_path, monkeypatch):
    ofis = _ofis(tmp_path, monkeypatch)
    is_id, _ = ofis.gorev_baslat("vardiyalarımı takvime işle")
    _bekle(ofis, is_id, lambda d: d["onay"])
    ofis.onay_ver(is_id, True)
    d = _bekle(ofis, is_id, lambda d: d["durum"] == "bitti")
    assert d["onaylar"][0]["karar"] == "onaylandı" and _vardiya_sayisi(ofis) == 1
    assert ofis.ozet()["ajanlar"] and ofis.aktif is None
