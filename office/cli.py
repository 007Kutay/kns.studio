"""Terminal girişi.

  kns                                   -> etkileşimli mod
  kns "yarın 9'a hatırlatıcı kur"       -> tek görev
  kns --durum                           -> açık ajanlar, modeller, hangi anahtarlar var
  kns --ping                            -> her modele kısa istek: isim doğru mu, anahtar çalışıyor mu
  kns --trace                           -> son çağrılar: ajan, model, token, süre, $
  kns --proaktif                        -> ajanlar sen sormadan çalışır (Ctrl+C ile dur)
  kns --proaktif --simule 2026-12-08T08:00 [--bitis 2026-12-08T18:00]   -> belirli anı/aralığı çalıştır
  kns --bildirimler                     -> proaktif ajanların son bildirimleri
  kns --kartlar [--calistir]            -> docs/agents/*.md ajan kartlarını üret
  kns --ek notlar.pdf "sınav konularını özetle"   -> dosya ekleyerek görev ver
  kns --arayuz                          -> TARAYICI ARAYÜZÜ: görev ver, ajanları canlı izle, onayla (localhost:8765)
  kns --panel                           -> tarayıcıda görev akışı, trace, maliyet (localhost:8765)
  kns --mcp                             -> MCP server'ları ve tool'ları
  kns-mcp                               -> ofisi MCP server olarak aç (Claude Desktop / Claude Code)
  kns --test yonlendirme                -> 301 görev × 3 model, sekreterin ajan seçimi
  kns --test uctan                      -> mail + vardiya görevleri baştan sona
  kns --rapor                           -> EVAL.md
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime

from office.agent import ajanlari_yukle
from office.config import ROOT, data_dir, load_office, now
from office.context import Context, hep_hayir, terminal_onay
from office.llm import LLMError, available, chat
from office.memory import Memory
from secretary import Secretary


def ofisi_kur(onay_fn=terminal_onay, db_path=None):
    cfg = load_office()
    mem = Memory(db_path or ROOT / "memory" / "office.db")
    veri = data_dir(cfg)
    mem.takvim_yukle(veri / "calendar.json")
    mem.basvurulari_yukle(veri / "kariyer" / "basvurular.json")
    ajanlar = ajanlari_yukle(ROOT, cfg)
    sekreter = Secretary(cfg, ajanlar)
    aylik = float(os.getenv("OFFICE_MONTHLY_BUDGET_USD") or cfg.get("ofis", {}).get("aylik_butce_usd", 5))
    klasorler = cfg.get("klasorler", {}) or {}

    def yeni_ctx():
        return Context(mem=mem, now=now(cfg), data_dir=veri, aylik_butce=aylik, onay_fn=onay_fn,
                       cikti_dir=ROOT / "output", klasorler=klasorler)

    return cfg, mem, ajanlar, sekreter, yeni_ctx


def durum(cfg, ajanlar, sekreter):
    def m(model):
        return f"{model} {'✓' if available(model) else '✗ (anahtar yok)'}"
    print(f"Veri modu: {cfg.get('ofis', {}).get('veri_modu')}  |  şimdi: {now(cfg):%Y-%m-%d %H:%M}")
    print("\nSekreter:")
    for x in sekreter.modeller:
        print("   ", m(x))
    for a in ajanlar.values():
        print(f"\n{a.ad}  ({len(a.tools)} tool, onaylı: {', '.join(sorted(a.onay_gerekenler)) or '-'})"
              f"{'  [yalnız yerel]' if a.sadece_yerel else ''}")
        for x in a.modeller:
            print("   ", m(x))
    print("\n✓ = anahtar var (model adının doğruluğu için: uv run kns --ping)")


def ping(ajanlar, sekreter):
    modeller = list(dict.fromkeys([*sekreter.modeller, *(m for a in ajanlar.values() for m in a.modeller)]))
    saglayicilar = set()
    print(f"{len(modeller)} model deneniyor...\n")
    for model in modeller:
        if not available(model):
            print(f"  –  {model:<52} anahtar yok, atlandı")
            continue
        t0 = time.time()
        try:
            msg, _ = chat([model], [{"role": "user", "content": "Sadece OK yaz."}])
            print(f"  ✓  {model:<52} {time.time() - t0:5.1f} sn  → {(msg.content or '').strip()[:20]!r}")
            saglayicilar.add(model.split("/", 1)[0].replace("_chat", ""))
        except LLMError as e:
            print(f"  ✗  {model:<52} {str(e).splitlines()[-1].strip()[:110]}")
    print(f"\nÇalışan sağlayıcı sayısı: {len(saglayicilar)} ({', '.join(sorted(saglayicilar))})")
    print("✗ olan model adını sağlayıcının konsolundan kontrol et ve agent.yaml'da tek satır değiştir.")


def trace_yazdir(mem):
    rows = mem.son_trace(40)
    print(f"{'görev':>5} {'ajan':<12} {'olay':<5} {'model':<40} {'gir':>6} {'çık':>5} {'sn':>6} {'$':>9}")
    for r in reversed(rows):
        print(f"{r['gorev_id'] or 0:>5} {r['ajan']:<12} {r['olay']:<5} {(r['model'] or r['detay'] or '')[:40]:<40} "
              f"{r['giris_token'] or 0:>6} {r['cikis_token'] or 0:>5} {r['sure_s'] or 0:>6.2f} {r['maliyet_usd'] or 0:>9.5f}")
    print(f"\nBugün harcanan: ${mem.bugun_harcanan():.4f}  |  Bu ay: ${mem.bu_ay_harcanan():.4f}")


def bildirimler_yazdir(mem, limit=10):
    rows = mem.db.execute("SELECT * FROM bildirimler ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    if not rows:
        print("Henüz bildirim yok. Proaktif modu dene: uv run kns --proaktif --simule 2026-12-08T09:00")
    for r in reversed(rows):
        print(f"\n[{r['zaman']}] {r['ajan']} · {r['tetikleyici']}\n{r['metin']}")


def mcp_durum(ajanlar):
    from office.mcp_client import yonetici
    y = yonetici()
    print(f"{len(y.tanimlar)} MCP server başlatılıyor (ilk seferde uvx indirir, 1-2 dk sürebilir)...\n")
    for ad in y.tanimlar:
        tools = [s["function"]["name"].split("__", 1)[1] for s in y.semalar([ad])]
        durum = "✓" if ad not in y.hatalar else "✗"
        print(f"  {durum}  {ad:<8} {', '.join(tools) if tools else y.hatalar.get(ad, '')}")
    print("\nAjanlar ve izinli MCP tool'ları:")
    for a in ajanlar.values():
        if a.mcp_istekleri:
            print(f"  {a.ad:<10} " + ", ".join(i if isinstance(i, str) else f"{i['server']}({', '.join(i.get('izinli', []))})" for i in a.mcp_istekleri))
    print("\nOfisin kendi MCP server'ı: uv run kns-mcp  (Claude Desktop ayarı README'de)")
    y.kapat()


def calistir(sekreter, yeni_ctx, metin):
    sonuc = sekreter.handle(metin, yeni_ctx())
    etiket = {"soru": "SORU", "ret": "RET", "hata": "HATA"}.get(sonuc.durum, "")
    if sonuc.cagrilan_ajanlar:
        print(f"[ajanlar: {' → '.join(sonuc.cagrilan_ajanlar)}]")
    print((f"[{etiket}] " if etiket else "") + sonuc.cevap)


def _zaman(s: str, cfg) -> datetime:
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=now(cfg).tzinfo)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")  # Windows konsolunda Türkçe karakterler
        except Exception:
            pass
    p = argparse.ArgumentParser(prog="kns", description="KNS Studio")
    p.add_argument("gorev", nargs="*", help="sekretere verilecek görev")
    p.add_argument("--durum", action="store_true", help="ajanları ve anahtar durumunu göster")
    p.add_argument("--ping", action="store_true", help="her modele kısa istek at, adları doğrula")
    p.add_argument("--trace", action="store_true", help="son trace kayıtları ve maliyet")
    p.add_argument("--ek", metavar="DOSYA", help="göreve dosya ekle (belgeler klasörüne kopyalanır)")
    p.add_argument("--onaysiz", action="store_true", help="tüm onay isteklerini otomatik reddet (test)")
    p.add_argument("--proaktif", action="store_true", help="tetikleyicileri çalıştır")
    p.add_argument("--simule", metavar="ZAMAN", help="proaktif: bu anı çalıştır (ISO)")
    p.add_argument("--bitis", metavar="ZAMAN", help="proaktif: --simule'den bu ana kadar dakika dakika")
    p.add_argument("--bildirimler", action="store_true", help="son proaktif bildirimler")
    p.add_argument("--test", choices=["yonlendirme", "uctan"], help="stres testi (Task 05)")
    p.add_argument("--modeller", help="--test yonlendirme: virgülle model listesi")
    p.add_argument("--ajan-secimi", help="--test uctan: virgülle ajanlar (varsayılan mail,vardiya)")
    p.add_argument("--surum", choices=["v1", "v2", "v3"], default="v3", help="--test yonlendirme: sekreter prompt sürümü")
    p.add_argument("--tekrar-hata", action="store_true", help="--test yonlendirme: limit/bağlantı hatası olan satırları yeniden koş")
    p.add_argument("--limit", type=int, help="--test: en fazla kaç görev")
    p.add_argument("--tur", help="--test: yalnız bu tür (basit, karmasik, ...)")
    p.add_argument("--rapor", action="store_true", help="EVAL.md üret")
    p.add_argument("--etiketleri-isle", metavar="DOSYA", help="kontrol_sentetik.md etiketlerini tasks.jsonl'e işle")
    p.add_argument("--arayuz", action="store_true", help="tarayıcı arayüzü: görev ver, canlı izle, onayla (localhost:8765)")
    p.add_argument("--panel", action="store_true", help="tarayıcı paneli: http://localhost:8765")
    p.add_argument("--mcp", action="store_true", help="MCP server'ları başlat ve tool'larını listele")
    p.add_argument("--kartlar", action="store_true", help="docs/agents/*.md kartlarını üret")
    p.add_argument("--calistir", action="store_true", help="--kartlar ile: örnek görevleri gerçekten çalıştır")
    args = p.parse_args(argv)

    onay = hep_hayir if (args.onaysiz or args.proaktif) else terminal_onay
    cfg, mem, ajanlar, sekreter, yeni_ctx = ofisi_kur(onay)

    if args.durum:
        return durum(cfg, ajanlar, sekreter)
    if args.ping:
        return ping(ajanlar, sekreter)
    if args.trace:
        return trace_yazdir(mem)
    if args.bildirimler:
        return bildirimler_yazdir(mem)
    if args.test:
        from office import degerlendir as d
        if args.test == "yonlendirme":
            return d.yonlendirme_testi(args.modeller.split(",") if args.modeller else None, args.limit, args.tur,
                                       surum=args.surum, tekrar_hata=args.tekrar_hata)
        return d.uctan_uca_testi(args.ajan_secimi.split(",") if args.ajan_secimi else None, args.limit, args.tur)
    if args.rapor:
        from office.degerlendir import rapor
        return rapor()
    if args.etiketleri_isle:
        from office.degerlendir import etiketleri_isle
        return etiketleri_isle(args.etiketleri_isle)
    if args.arayuz:
        from office.arayuz import calistir as arayuz
        return arayuz()
    if args.panel:
        from office.panel import calistir as panel
        return panel(ROOT / "memory" / "office.db")
    if args.mcp:
        return mcp_durum(ajanlar)
    if args.kartlar:
        from office.kartlar import kartlari_uret
        return kartlari_uret(ROOT, calistir=args.calistir)
    if args.proaktif:
        from office.scheduler import Zamanlayici
        z = Zamanlayici(ajanlar, mem, yeni_ctx)
        z.taban_olustur(now(cfg))
        if args.simule:
            bas = _zaman(args.simule, cfg)
            bit = _zaman(args.bitis, cfg) if args.bitis else bas
            sonuc = z.aralik(bas, bit)
            print(f"\n{len(sonuc)} proaktif görev çalıştı ({bas:%d.%m %H:%M} → {bit:%d.%m %H:%M}).")
            return
        return z.dongu(now(cfg))
    if args.gorev:
        metin = " ".join(args.gorev)
        if args.ek:
            import shutil
            from pathlib import Path
            kaynak = Path(args.ek)
            if not kaynak.exists():
                print(f"Dosya bulunamadı: {kaynak}")
                return
            hedef = yeni_ctx().klasor("belgeler")
            hedef.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef / kaynak.name)
            (hedef / kaynak.name).touch()  # en yeni belge olsun
            metin += f"\n\n(Ekli dosya: belgeler klasöründe '{kaynak.name}')"
        return calistir(sekreter, yeni_ctx, metin)

    print(f"KNS Studio  |  {len(ajanlar)} ajan: {', '.join(ajanlar)}  |  çıkmak için: q")
    while True:
        try:
            metin = input("\nsen> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if metin.lower() in {"q", "quit", "exit", "çık"}:
            break
        if metin:
            calistir(sekreter, yeni_ctx, metin)


if __name__ == "__main__":
    sys.exit(main())
