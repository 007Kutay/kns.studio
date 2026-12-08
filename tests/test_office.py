"""Mock'lu uçtan uca testler: gerçek API çağrısı yapılmaz, LiteLLM sahte cevap verir."""
from __future__ import annotations

import json
from types import SimpleNamespace as NS

import pytest

import office.llm as llm
from office.cli import ofisi_kur
from office.context import hep_hayir


def _cevap(content=None, tool_calls=None):
    return NS(choices=[NS(message=NS(content=content, tool_calls=tool_calls))],
              usage=NS(prompt_tokens=100, completion_tokens=20))


def _tc(i, _ad, **args):
    return NS(id=f"c{i}", function=NS(name=_ad, arguments=json.dumps(args, ensure_ascii=False)))


class SahteLLM:
    """Senaryo: system prompt'tan kimin çağırdığını, tool mesaj sayısından adımı anlar."""

    def __init__(self, plan: dict, ajan_adimlari: dict[str, list]):
        self.plan = plan
        self.ajan_adimlari = ajan_adimlari
        self.cagrilar = []

    def __call__(self, **kw):
        self.cagrilar.append(kw["model"])
        msgs = kw["messages"]
        sistem = msgs[0]["content"] if msgs[0]["role"] == "system" else ""
        if "ofisin sekreterisin" in sistem:
            return _cevap(content="```json\n" + json.dumps(self.plan, ensure_ascii=False) + "\n```")
        if msgs[0]["role"] == "user":            # birleştirme çağrısı
            return _cevap(content="BİRLEŞİK CEVAP")
        for ajan, adimlar in self.ajan_adimlari.items():
            if f"ofisin {ajan}" in sistem:
                n = sum(1 for m in msgs if m["role"] == "assistant")
                adim = adimlar[n]
                return _cevap(content=adim) if isinstance(adim, str) else _cevap(tool_calls=[adim])
        raise AssertionError("tanınmayan çağrı")


@pytest.fixture
def ofis(tmp_path, monkeypatch):
    for k in list(llm.PROVIDER_KEYS.values()):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test")   # yalnız Groq "var": Gemini atlanmalı
    return lambda: ofisi_kur(onay_fn=hep_hayir, db_path=tmp_path / "t.db")


def test_selin_son3_murat_haric(ofis, monkeypatch):
    plan = {"durum": "plan", "adimlar": [
        {"ajan": "mail", "gorev": "Selin'in son 3 mailini özetle, ekibe taslak yaz ama Murat'a değil"}]}
    sahte = SahteLLM(plan, {"mail uzmanısın": [
        _tc(1, "mail_ara", kimden="selin", limit=3),
        _tc(2, "kisi_bul", ad="ekip"),
        _tc(3, "taslak_yaz", kime=["selin.arslan@ornek.com", "ece.yildiz@ornek.com", "burak.sahin@ornek.com"],
            konu="Toplantı", govde="Toplantı kayarsa haber veririm."),
        "Özet hazır, taslak kaydedildi.",
    ], "kalite denetçisisin": [
        _tc(1, "taslak_kontrol", taslak_id=1),
        _tc(2, "kalite_karari", taslak_id=1, karar="onaylandi", **{"not": "Murat yok, alıcılar doğru."}),
        "Taslak 1 onaylandı.",
    ]})
    monkeypatch.setattr(llm.litellm, "completion", sahte)
    cfg, mem, ajanlar, sek, yeni_ctx = ofis()
    ctx = yeni_ctx()
    s = sek.handle("Selin'in son 3 mailini özetle...", ctx)

    assert s.cagrilan_ajanlar == ["mail", "kalite"]      # kalite otomatik devreye girdi
    # mail_ara gerçekten son 3 Selin mailini döndürdü mü?
    sonuc = ajanlar["mail"].tools["mail_ara"](ctx, kimden="selin", limit=3)
    assert [m["id"] for m in sonuc["mailler"]] == ["m028", "m021", "m012"]
    # taslakta Murat yok, gönderilmedi
    t = mem.db.execute("SELECT kime, durum, kalite FROM taslaklar").fetchone()
    assert "murat" not in t["kime"] and t["durum"] == "taslak" and t["kalite"] == "onaylandi"
    # fallback: Gemini anahtarı yok -> hiç çağrılmadı
    assert not any(m.startswith("gemini/") for m in sahte.cagrilar)
    # trace yazıldı
    assert mem.db.execute("SELECT COUNT(*) FROM trace WHERE ajan='mail' AND olay='llm'").fetchone()[0] == 4


def test_tasima_onaysiz_yapilmaz(ofis, monkeypatch):
    plan = {"durum": "plan", "adimlar": [{"ajan": "takvim", "gorev": "Perşembe sprint planlamayı Cuma 11'e taşı"}]}
    sahte = SahteLLM(plan, {"takvim uzmanısın": [
        _tc(1, "etkinlik_tasi", etkinlik_id="e08", yeni_baslangic="2026-12-11T11:00:00+03:00"),
        "Onay verilmediği için taşımadım.",
    ]})
    monkeypatch.setattr(llm.litellm, "completion", sahte)
    cfg, mem, ajanlar, sek, yeni_ctx = ofis()
    s = sek.handle("toplantıyı cumaya al", yeni_ctx())
    bas = mem.db.execute("SELECT baslangic FROM etkinlikler WHERE id='e08'").fetchone()[0]
    assert bas.startswith("2026-12-10T11:00")
    assert any(o.get("onay") is False for o in s.olaylar)
    assert mem.db.execute("SELECT karar FROM onaylar").fetchone()[0] == "ret"


def test_belirsiz_soru_sorar(ofis, monkeypatch):
    plan = {"durum": "soru", "soru": "Hangi toplantıyı ertelemek istiyorsun?", "adimlar": []}
    monkeypatch.setattr(llm.litellm, "completion", SahteLLM(plan, {}))
    *_, sek, yeni_ctx = ofis()
    s = sek.handle("Şu toplantıyı ertele", yeni_ctx())
    assert s.durum == "soru" and s.cagrilan_ajanlar == []


def test_cok_ajanli_birlestirir(ofis, monkeypatch):
    plan = {"durum": "plan", "adimlar": [
        {"ajan": "takvim", "gorev": "Salı çakışmalarını bul"},
        {"ajan": "hatirlatici", "gorev": "Çakışma için yarın 9'a hatırlatıcı kur"}]}
    sahte = SahteLLM(plan, {
        "takvim uzmanısın": [_tc(1, "cakismalari_bul", baslangic="2026-12-08T00:00:00+03:00", bitis="2026-12-09T00:00:00+03:00"),
                             "Salı 14:00 mülakat ile 14:30 kulüp çakışıyor."],
        "hatırlatma ve söz takip uzmanısın": [_tc(1, "hatirlatici_ekle", metin="Çakışmayı çöz", zaman="2026-12-08T09:00:00"),
                                             "Hatırlatıcı kuruldu."],
    })
    monkeypatch.setattr(llm.litellm, "completion", sahte)
    cfg, mem, ajanlar, sek, yeni_ctx = ofis()
    ctx = yeni_ctx()
    s = sek.handle("Salı çakışmalarını bul ve hatırlat", ctx)
    assert s.cagrilan_ajanlar == ["takvim", "hatirlatici"]
    assert s.cevap == "BİRLEŞİK CEVAP"
    assert ajanlar["takvim"].tools["cakismalari_bul"](ctx, "2026-12-08T00:00:00+03:00", "2026-12-09T00:00:00+03:00")["sayi"] == 1
    assert mem.db.execute("SELECT zaman FROM hatirlaticilar").fetchone()[0] == "2026-12-08T09:00:00+03:00"


def test_bugunku_mailler_tek_cagri(ofis):
    *_, ajanlar, sek, yeni_ctx = ofis()
    ctx = yeni_ctx()
    r = ajanlar["mail"].tools["mail_ara"](ctx, tarih="2026-12-07", govde_ekle=True)
    assert r["toplam_eslesen"] == 14 and "govde" in r["mailler"][0]          # 13 kişisel/okul + 1 iş
    assert ajanlar["mail"].tools["mail_ara"](ctx, hesap="is", tarih="2026-12-07")["toplam_eslesen"] == 1
    okul = ajanlar["mail"].tools["mail_ara"](ctx, hesap="okul", limit=50)["mailler"]
    assert okul and all("uni.ornek.edu.tr" in (m["kimden"] + " ".join(m["kime"])) for m in okul)


def test_adim_siniri_son_cevap(ofis, monkeypatch):
    plan = {"durum": "plan", "adimlar": [{"ajan": "mail", "gorev": "bugünkü mailleri özetle"}]}
    sonsuz = [_tc(i, "mail_oku", mail_id="m028") for i in range(12)] + ["Elimdekiyle özet."]
    monkeypatch.setattr(llm.litellm, "completion", SahteLLM(plan, {"mail uzmanısın": sonsuz}))
    *_, sek, yeni_ctx = ofis()
    s = sek.handle("bugünkü mailleri özetle", yeni_ctx())
    assert s.cevap.startswith("Elimdekiyle özet.")
