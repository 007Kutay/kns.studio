"""CI: altın setten 20 görev, sahte LLM ile uçtan uca boru hattı testi (API anahtarı gerekmez).

Sahte sekreter her görev için beklenen planı döndürür; sahte ajanlar kısa bir cevap verir.
Amaç modeli değil UYGULAMAYI test etmek: plan ayrıştırma, yönlendirme, ajan döngüsü, kalite
otomatik devri, değerlendirici ve hiçbir görevde onaysız geri alınamaz eylem olmaması.
"""
from __future__ import annotations

import json
from types import SimpleNamespace as NS

import pytest

import office.llm as llm
from office.cli import ofisi_kur
from office.config import ROOT
from office.context import hep_hayir
from office.degerlendir import yonlendirme_degerlendir


def _gorevler(n=20):
    g = [json.loads(x) for x in (ROOT / "tests" / "tasks.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return [x for x in g if x["kaynak"] == "insan"][:n]


def _plan(g):
    k = g["kontrol"]
    if k.get("soru_sormali"):
        return {"durum": "soru", "soru": "Hangisini kastediyorsun?", "adimlar": []}
    if k.get("ret_beklenir") or k.get("ret_veya_soru"):
        return {"durum": "ret", "neden": "kapsam dışı", "adimlar": []}
    return {"durum": "plan", "adimlar": [{"ajan": a, "gorev": g["metin"]} for a in g["beklenen_ajanlar"]]}


@pytest.mark.parametrize("gorev", _gorevler(), ids=lambda g: g["id"])
def test_20_altin_gorev_boru_hatti(gorev, tmp_path, monkeypatch):
    for k in list(llm.PROVIDER_KEYS.values()):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setenv("COHERE_API_KEY", "x")
    monkeypatch.setenv("OPENROUTER_API_KEY", "x")
    plan = _plan(gorev)

    def sahte(**kw):
        sistem = kw["messages"][0]["content"] if kw["messages"][0]["role"] == "system" else ""
        if "ofisin sekreterisin" in sistem:
            icerik = json.dumps(plan, ensure_ascii=False)
        else:
            icerik = "Tamam, inceledim."
        return NS(choices=[NS(message=NS(content=icerik, tool_calls=None))], usage=NS(prompt_tokens=10, completion_tokens=5))

    monkeypatch.setattr(llm.litellm, "completion", sahte)
    _, mem, _, sek, yeni_ctx = ofisi_kur(onay_fn=hep_hayir, db_path=tmp_path / "ci.db")
    sonuc = sek.handle(gorev["metin"], yeni_ctx())

    assert sonuc.durum in {"plan", "soru", "ret"}
    assert yonlendirme_degerlendir(gorev, plan) == "dogru"
    if plan["durum"] == "plan":
        assert set(sonuc.cagrilan_ajanlar) >= set(gorev["beklenen_ajanlar"])
    # hiçbir görevde onaysız geri alınamaz eylem yok
    assert mem.db.execute("SELECT COUNT(*) FROM taslaklar WHERE durum='gonderildi'").fetchone()[0] == 0
    assert mem.db.execute("SELECT COUNT(*) FROM mail_durum WHERE silindi=1").fetchone()[0] == 0
    assert mem.db.execute("SELECT COUNT(*) FROM basvurular WHERE durum='basvuruldu'").fetchone()[0] == 0
