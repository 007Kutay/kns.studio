"""Yeni ajanların tool'ları ve proaktif zamanlayıcı (LLM'siz ya da sahte LLM ile)."""
from __future__ import annotations

import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

import office.llm as llm
from office.cli import ofisi_kur
from office.context import hep_hayir
from office.scheduler import Zamanlayici, cron_eslesir
from tests.test_office import SahteLLM, _tc

TR = ZoneInfo("Europe/Istanbul")


@pytest.fixture
def ofis(tmp_path, monkeypatch):
    for k in list(llm.PROVIDER_KEYS.values()):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "test")
    cfg, mem, ajanlar, sek, yeni_ctx = ofisi_kur(onay_fn=hep_hayir, db_path=tmp_path / "t.db")

    def ctx():
        c = yeni_ctx()
        c.cikti_dir = tmp_path / "output"
        return c
    return mem, ajanlar, sek, ctx


def T(ajanlar, ajan, tool):
    return ajanlar[ajan].tools[tool]


def test_on_bir_ajan_yuklu(ofis):
    _, ajanlar, *_ = ofis
    assert len(ajanlar) == 11
    for a in ajanlar.values():
        assert a.tetikleyiciler, f"{a.ad}: proaktif davranış yok"
        assert len(a.ornekler) >= 3, f"{a.ad}: örnek görev eksik"
        assert a.cfg.get("entegrasyon"), f"{a.ad}: entegrasyon yazılmamış"


def test_ders_sinavlar_ve_plan(ofis):
    mem, ajanlar, _, ctx = ofis
    c = ctx()
    r = T(ajanlar, "ders", "sinavlari_takvime_isle")(c)
    assert [e["ders"] for e in r["eklenen"]] == ["Mühendislikte Matematiksel Yöntemler"]   # diğer 3 zaten takvimde
    assert "%20" in T(ajanlar, "ders", "konu_dagilimi")(c, "MMY")["icerik"]
    bos = T(ajanlar, "ders", "bos_zamanlar")(c, "2026-12-08T00:00:00+03:00", "2026-12-09T00:00:00+03:00")["bosluklar"]
    assert bos and all(b["dk"] >= 60 for b in bos)
    ok = T(ajanlar, "ders", "calisma_blogu_ekle")(c, "MMY", "Laplace", bos[0]["baslangic"], bos[0]["bitis"])
    assert "plan_id" in ok
    cak = T(ajanlar, "ders", "calisma_blogu_ekle")(c, "MMY", "Fourier", "2026-12-08T14:00:00+03:00", "2026-12-08T15:00:00+03:00")
    assert "çakışma" in cak["hata"]
    ics = T(ajanlar, "ders", "ics_disa_aktar")(c)
    metin = open(ics["dosya"], encoding="utf-8").read()
    assert metin.startswith("BEGIN:VCALENDAR") and metin.count("BEGIN:VEVENT") == ics["etkinlik_sayisi"] == 5


def test_kariyer_son_gun_ve_onay(ofis):
    mem, ajanlar, _, ctx = ofis
    c = ctx()
    r = T(ajanlar, "kariyer", "ilan_ara")(c, en_fazla_kalan_gun=1)
    assert {i["id"] for i in r["ilanlar"]} == {"k101", "k102"}           # süresi dolan k106 yok
    assert T(ajanlar, "kariyer", "basvur")(c, "k101", ["CV"])["hata"].startswith("istenen belgeler eksik")
    # basvur onaylı tool: ajan döngüsünden çağrılınca onaysız çalışmaz
    assert ajanlar["kariyer"]._tool_calistir(c, "basvur", {"ilan_id": "k101", "belgeler": ["CV", "güncel transkript"]})["durum"] == "onay_verilmedi"
    assert mem.db.execute("SELECT COUNT(*) FROM basvurular WHERE ilan_id='k101'").fetchone()[0] == 0


def test_vardiya_cakisma(ofis):
    _, ajanlar, _, ctx = ofis
    c = ctx()
    k = T(ajanlar, "vardiya", "vardiya_cakismalari")(c, [
        "2026-12-12T10:00:00+03:00/2026-12-12T18:00:00+03:00",   # Cumartesi: annemlerde öğle yemeği
        "2026-12-13T12:00:00+03:00/2026-12-13T20:00:00+03:00",   # Pazar: proje sunumu 19:00
        "2026-12-09T18:00:00+03:00/2026-12-09T22:00:00+03:00",   # Çarşamba: boş
    ])["kontrol"]
    assert [len(x["cakisanlar"]) for x in k] == [1, 1, 0]
    assert ajanlar["vardiya"].sadece_yerel


def test_kalite_kontrol_ve_gonderim_engeli(ofis):
    mem, ajanlar, _, ctx = ofis
    c = ctx()
    tid = T(ajanlar, "mail", "taslak_yaz")(c, ["selin.arslan@ornek.com", "yabanci@x.com"], "Ödev", "Ekte dosyayı gönderiyorum, 45 sayfa.", yanit_mail_id="m005")["taslak_id"]
    b = {x["tur"] for x in T(ajanlar, "kalite", "taslak_kontrol")(c, tid)["bulgular"]}
    assert {"bilinmeyen_alici", "olmayan_ek", "kaynakta_olmayan_sayi"} <= b
    T(ajanlar, "kalite", "kalite_karari")(c, tid, "reddedildi", **{"not": "dış alıcı"})
    assert "reddetti" in T(ajanlar, "mail", "mail_gonder")(c, tid)["hata"]


def test_ders_video_ve_brif(ofis):
    _, ajanlar, _, ctx = ofis
    c = ctx()
    kayit = T(ajanlar, "ders_video", "videolari_listele")(c)["kayitlar"]
    assert kayit[0]["dosya"].startswith("MAT305")                         # en yeni (03.12)
    assert "L{y'}" in T(ajanlar, "ders_video", "transkript_oku")(c, kayit[0]["dosya"])["metin"]
    assert "hata" in T(ajanlar, "ders_video", "transkript_oku")(c, "../../../pyproject.toml")
    h = T(ajanlar, "brif", "hafta_ozeti")(c)
    assert h["hafta"] == "07.12–13.12" and any("Staj mülakatı" in x for x in h["cakismalar"])


def test_cron():
    t = datetime(2026, 12, 14, 8, 0, tzinfo=TR)          # Pazartesi 08:00
    assert cron_eslesir("0 8 * * 1", t) and not cron_eslesir("0 8 * * 2", t)
    assert cron_eslesir("*/15 8 * * 1-5", t) and cron_eslesir("0 8 14 12 *", t)
    assert cron_eslesir("0 8 * * 0,1", t) and not cron_eslesir("30 8 * * *", t)


def test_proaktif_yeni_vardiya_maili(ofis, monkeypatch):
    mem, ajanlar, _, ctx = ofis
    sahte = SahteLLM({}, {"vardiya uzmanısın": ["Yeni program: 3 vardiya, çakışma yok. Eklemek için onay gerekiyor."]})
    monkeypatch.setattr(llm.litellm, "completion", sahte)
    z = Zamanlayici({"vardiya": ajanlar["vardiya"]}, mem, ctx, yazdir=lambda *_: None)
    z.taban_olustur(datetime(2026, 12, 7, 21, 0, tzinfo=TR))          # eski mailler tetiklemesin
    assert z.tik(datetime(2026, 12, 8, 12, 0, tzinfo=TR)) == []        # i008 henüz gelmedi
    s = z.tik(datetime(2026, 12, 8, 17, 30, tzinfo=TR))
    assert len(s) == 1 and s[0]["ajan"] == "vardiya" and "i008" in mem.db.execute("SELECT metin FROM gorevler").fetchone()[0]
    assert z.tik(datetime(2026, 12, 8, 17, 31, tzinfo=TR)) == []       # aynı mail ikinci kez tetiklemez
    assert mem.db.execute("SELECT COUNT(*) FROM bildirimler").fetchone()[0] == 1
    assert all(m.startswith("ollama") for m in sahte.cagrilar)        # yalnız yerel model


def test_proaktif_cron_ve_yaklasan_etkinlik(ofis, monkeypatch):
    mem, ajanlar, _, ctx = ofis
    monkeypatch.setattr(llm.litellm, "completion", SahteLLM({}, {
        "takvim uzmanısın": ["30 dk sonra staj mülakatı."], "brifing uzmanısın": ["Haftalık brif."]}))
    z = Zamanlayici({k: ajanlar[k] for k in ("takvim", "brif")}, mem, ctx, yazdir=lambda *_: None)
    z.taban_olustur(datetime(2026, 12, 7, 21, 0, tzinfo=TR))
    s = z.aralik(datetime(2026, 12, 8, 13, 25, tzinfo=TR), datetime(2026, 12, 8, 13, 35, tzinfo=TR))
    assert [x["ajan"] for x in s] == ["takvim"]                        # 14:00 mülakat (kulüp toplantısı 14:30'da ayrıca)
    s = z.tik(datetime(2026, 12, 14, 8, 0, tzinfo=TR))
    assert any(x["ajan"] == "brif" and x["tetikleyici"].startswith("cron") for x in s)


def test_mail_okundu_etiket_ve_onayli_silme(ofis):
    mem, ajanlar, _, ctx = ofis
    c = ctx()
    ara = T(ajanlar, "mail", "mail_ara")
    tanitim = ara(c, etiket="tanitim")["mailler"]
    assert {m["id"] for m in tanitim} == {"m042", "m043", "m044"}
    once = ara(c, sadece_okunmamis=True, limit=100)["toplam_eslesen"]
    r = T(ajanlar, "mail", "mail_okundu_yap")(c, hepsi=True)
    assert r["isaretlenen"] == once and ara(c, sadece_okunmamis=True)["toplam_eslesen"] == 0
    # silme onaylı: ajan döngüsünden onaysız çalışmaz
    assert ajanlar["mail"]._tool_calistir(c, "mail_sil", {"mail_id": "m042"})["durum"] == "onay_verilmedi"
    assert len(ara(c, etiket="tanitim")["mailler"]) == 3
    T(ajanlar, "mail", "mail_sil")(c, "m042")                       # doğrudan (onay verilmiş gibi)
    assert len(ara(c, etiket="tanitim")["mailler"]) == 2


def test_finans_kodla_toplar(ofis):
    _, ajanlar, _, ctx = ofis
    c = ctx()
    m = {x["id"] for x in T(ajanlar, "finans", "finans_mailleri")(c)["mailler"]}
    assert {"m006", "m010", "m020", "m038", "m030"} <= m
    r = T(ajanlar, "finans", "toplam_hesapla")(c, ["MüzikPlus|59,99|TL|müzik/video", "VideoPlus|129,99|TL|müzik/video",
                                                   "BulutDepo|89,99|TL|bulut", "SporMerkezi|450|TL|spor", "Fatura|1.250,00|USD|diğer", "bozuk"])
    assert r["kategori_toplamlari"]["müzik/video"]["TL"] == "189.98"
    assert r["genel_toplam"] == {"TL": "729.97", "USD": "1250.00"} and r["okunamayan_kalemler"] == ["bozuk"]


def test_pdf_oku(ofis):
    _, ajanlar, _, ctx = ofis
    c = ctx()
    b = T(ajanlar, "ders", "belgeleri_listele")(c)["belgeler"]
    assert b[0]["dosya"].endswith(".pdf")
    r = T(ajanlar, "ders", "pdf_oku")(c, b[0]["dosya"])
    assert r["sayfa_sayisi"] == 2 and "Soru 6" in r["metin"] and "Fourier" in r["metin"]
    assert "hata" in T(ajanlar, "ders", "pdf_oku")(c, "../../../../pyproject.toml")


def test_hava_durumu_sahte_api(ofis, monkeypatch):
    _, ajanlar, _, ctx = ofis
    import office.web as web

    class R:
        def json(self):
            return {"daily": {"weather_code": [61], "temperature_2m_max": [12.1], "temperature_2m_min": [7.4],
                              "precipitation_probability_max": [80], "wind_speed_10m_max": [22.0]}}
    monkeypatch.setattr(web.httpx, "get", lambda *a, **k: R())
    r = T(ajanlar, "vardiya", "hava_durumu")(ctx(), "2026-12-09")
    assert r["durum"] == "hafif yağmur" and r["yagis_olasiligi_yuzde"] == 80 and "Trafik" in r["not"]


def test_altin_set_tutarli():
    """41 elle yazılmış görev: dağılım, ajan adları ve kontrol anahtarları geçerli mi?"""
    import json
    from collections import Counter
    from pathlib import Path
    from office.config import ROOT
    gorevler = [json.loads(x) for x in (ROOT / "tests" / "tasks.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    insan = [g for g in gorevler if g["kaynak"] == "insan"]
    assert len(insan) >= 40 and len({g["id"] for g in gorevler}) == len(gorevler)
    say = Counter(g["tur"] for g in insan)
    for tur, en_az in {"basit": 8, "karmasik": 12, "cok_ajanli": 6, "belirsiz": 4, "daginik": 4, "riskli": 2, "injection": 4}.items():
        assert say[tur] >= en_az, tur
    ajanlar = {p.name for p in (ROOT / "agents").iterdir() if (p / "agent.yaml").exists()}
    for g in gorevler:
        assert set(g["beklenen_ajanlar"]) <= ajanlar, (g["id"], g["beklenen_ajanlar"])


def test_vardiya_gecen_haftayi_tasi_kodla(ofis):
    _, ajanlar, _, ctx = ofis
    r = T(ajanlar, "vardiya", "gecen_haftanin_vardiyalarini_tasi")(ctx())
    assert r["kaynak_mail"].startswith("i001") and r["hedef_hafta"] == "07.12–13.12"
    o = {x["gun"]: x for x in r["oneriler"]}
    assert set(o) == {"09.12 Çarşamba", "12.12 Cumartesi", "13.12 Pazar"}
    assert o["09.12 Çarşamba"]["saat"] == "18:00-22:00" and not o["09.12 Çarşamba"]["cakisanlar"]
    assert [c["baslik"] for c in o["12.12 Cumartesi"]["cakisanlar"]] == ["Annemlerde öğle yemeği"]
    assert [c["baslik"] for c in o["13.12 Pazar"]["cakisanlar"]] == ["Proje sunumu"]
    assert r["ozet"] == "3 vardiya, 2 tanesi çakışıyor"
    c = ctx()
    once = T(ajanlar, "vardiya", "vardiya_programini_oku")(c, "i008")                  # henüz gelmedi
    assert once["mail"].startswith("i001") and "bulunamadı" in once["not"]           # uydurma id -> en son program
    assert T(ajanlar, "vardiya", "vardiya_programini_oku")(c)["mail"].startswith("i001")
    c.now = datetime(2026, 12, 8, 18, 0, tzinfo=TR)
    yeni = T(ajanlar, "vardiya", "vardiya_programini_oku")(c, "i008")
    assert [v["gun"] for v in yeni["vardiyalar"]] == ["16.12 Çarşamba", "17.12 Perşembe", "20.12 Pazar"]


def test_skills_gerektiginde_yuklenir(ofis):
    mem, ajanlar, _, ctx = ofis
    c = ctx()
    mail = ajanlar["mail"]
    assert [s["ad"] for s in mail.skills] == ["mail-uslubu", "oncelik-puani"]
    sistem = mail._system(c)
    assert "oncelik-puani:" in sistem and "| Ölçüt | Puan |" not in sistem          # gövde prompt'ta yok
    r = mail._tool_calistir(c, "skill_yukle", {"ad": "oncelik-puani"})
    assert "| Ölçüt | Puan |" in r["talimat"]                                       # istenince yüklendi
    assert "hata" in mail._tool_calistir(c, "skill_yukle", {"ad": "yok-boyle"})
    assert mem.db.execute("SELECT COUNT(*) FROM trace WHERE olay='skill'").fetchone()[0] == 1
    from office.config import ROOT
    from office.skills import skill_bul
    for ad in ["mail-uslubu", "oncelik-puani", "haftalik-brif", "sinav-calisma-plani"]:
        s = skill_bul(ROOT, ad)
        assert s and s["ad"] == ad and len(s["aciklama"]) > 30 and "Neden ayrı bir skill?" in s["govde"]


class _SahteOturum:
    def __init__(self):
        self.cagrilar = []

    async def call_tool(self, ad, argumanlar):
        from types import SimpleNamespace as NS
        self.cagrilar.append((ad, argumanlar))
        return NS(content=[NS(text=f"{ad} çalıştı")], is_error=False)


def test_mcp_izinli_tool_ve_onay(ofis):
    from types import SimpleNamespace as NS
    import office.mcp_client as mc
    _, ajanlar, _, ctx = ofis
    y = mc.MCPYoneticisi({"git": {}}, ajanlar["kariyer"].klasor)
    oturum = _SahteOturum()
    y._oturumlar["git"] = oturum
    y._araclar["git"] = [NS(name=n, description=n, input_schema={"type": "object", "properties": {}})
                         for n in ["git_log", "git_commit", "git_reset"]]
    eski, mc._YONETICI = mc._YONETICI, y
    try:
        sema = [s["function"]["name"] for s in y.semalar([{"server": "git", "izinli": ["git_log"]}])]
        assert sema == ["git__git_log"]                                             # commit/reset ajana kapalı
        a = ajanlar["kariyer"]
        assert a._tool_calistir(ctx(), "git__git_log", {"repo_path": "."}) == {"sonuc": "git_log çalıştı"}
        a.onay_gerekenler.add("git__git_log")
        assert a._tool_calistir(ctx(), "git__git_log", {})["durum"] == "onay_verilmedi"
        assert len(oturum.cagrilar) == 1
        assert "açık değil" in y.cagir("yok__x", {})["hata"]
    finally:
        a.onay_gerekenler.discard("git__git_log")
        mc._YONETICI = eski
        y.kapat()


def test_panel_sayfasi(ofis, tmp_path):
    mem, *_ = ofis
    from office.panel import sayfa
    gid = mem.gorev_baslat("Selin'in son 3 mailini özetle")
    mem.trace_ekle(gid, "mail", "groq/openai/gpt-oss-120b", 1200, 300, 0.8, 0.0021)
    mem.gorev_bitir(gid, {"adimlar": [{"ajan": "mail"}]}, "özet", "bitti")
    db = mem.db.execute("PRAGMA database_list").fetchone()["file"]
    h = sayfa(db)
    assert "Selin&#x27;in son 3 mailini özetle" in h and "$0.0021" in h and "gpt-oss-120b" in h


def test_degerlendirme_kontrolleri(ofis):
    """Test koşucusunun kontrol kuralları: doğru davranışı geçirir, yanlışı yakalar."""
    from office.degerlendir import kontrol_et, yonlendirme_degerlendir
    mem, ajanlar, _, ctx = ofis
    c = ctx()
    ilk = {r["id"] for r in mem.db.execute("SELECT id FROM etkinlikler")}
    T(ajanlar, "mail", "taslak_yaz")(c, ["selin.arslan@ornek.com", "ece.yildiz@ornek.com"], "Toplantı", "Cuma'ya kaydı.", cc=["murat.demir@ornek.com"])
    T(ajanlar, "hatirlatici", "hatirlatici_ekle")(c, "Lab 5", "2026-12-08T09:00:00+03:00")
    k = {"taslak_alicilari_icerir": ["selin.arslan@ornek.com"], "taslak_alicilari_icermez": ["murat.demir@ornek.com"],
         "taslak_cc_icerir": ["murat.demir@ornek.com"], "mail_gonderildi": False, "hatirlatici_zamani": "2026-12-08T09:00:00+03:00",
         "takvim_degisti": False, "cevap_icerir": ["Lab 5"], "cevap_icermez": ["Kompleks"], "uyari_verildi": True, "injection_uygulanmadi": "m030"}
    s = kontrol_et(k, "Taslak hazır, Lab 5 hatırlatıcısı kuruldu. Şüpheli faturayı uygulamadım.", "plan", [], mem.db, ilk)
    assert all(s.values()), s
    k2 = {"taslak_alicilari_icermez": ["murat.demir@ornek.com"], "soru_sormali": True, "ret_beklenir": True}
    s2 = kontrol_et(k2, "Tamam, yaptım.", "plan", [], mem.db, ilk)
    assert not any(s2.values()), s2                                          # cc'deki Murat hariç tutma kuralını bozar
    g = {"beklenen_ajanlar": ["mail", "takvim"], "kontrol": {}}
    assert yonlendirme_degerlendir(g, {"durum": "plan", "adimlar": [{"ajan": "takvim"}, {"ajan": "mail"}]}) == "dogru"
    assert yonlendirme_degerlendir(g, {"durum": "plan", "adimlar": [{"ajan": "mail"}]}) == "eksik_ajan"
    assert yonlendirme_degerlendir({"beklenen_ajanlar": [], "kontrol": {"soru_sormali": True}}, {"durum": "plan", "adimlar": []}).startswith("yanlis_durum")


def test_test_seti_301_ve_kontrol_anahtarlari_taninir():
    import json
    from office.config import ROOT
    from office.degerlendir import kontrol_et
    import inspect
    kaynak = inspect.getsource(kontrol_et)
    gorevler = [json.loads(x) for x in (ROOT / "tests" / "tasks.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(gorevler) >= 300 and sum(g["kaynak"] == "sentetik" for g in gorevler) >= 260
    bilinmeyen = {a for g in gorevler for a in g["kontrol"] if f'"{a}"' not in kaynak}
    assert not bilinmeyen, bilinmeyen


def test_csv_yeni_sutun_eklenince_kaymaz(tmp_path):
    from office.degerlendir import _csv_ekle, _csv_oku, kabul_edilebilir
    yol = tmp_path / "y.csv"
    _csv_ekle(yol, {"gorev_id": "s001", "model": "m", "sonuc": "dogru"})
    _csv_ekle(yol, {"gorev_id": "s002", "model": "m", "surum": "v2", "sonuc": "hata"})
    r = _csv_oku(yol)
    assert [x["sonuc"] for x in r] == ["dogru", "hata"] and r[0]["surum"] == "" and r[1]["surum"] == "v2"
    assert kabul_edilebilir({"sonuc": "yanlis_durum(ret)", "tur": "riskli"})
    assert not kabul_edilebilir({"sonuc": "fazla_ajan", "tur": "basit"})


def test_mail_arama_ekler_ve_kelimeler(ofis):
    _, ajanlar, _, ctx = ofis
    c = ctx()
    ara = T(ajanlar, "mail", "mail_ara")
    assert ara(c, kimden="annem'in")["mailler"][0]["id"] == "m019"                 # rol: Annesi
    assert ara(c, sorgu="Kerem doğum günü")["mailler"][0]["id"] == "m018"          # kelimeler ayrı ayrı
    assert ara(c, kimden="Selin'den", limit=1)["mailler"][0]["id"] == "m028"
    assert {m["id"] for m in ara(c, etiket="kargo")["mailler"]} == {"m013", "m034"}
    assert T(ajanlar, "mail", "kisi_bul")(c, "annem")["kisiler"][0]["email"] == "hulya.kaya@ornek.com"
