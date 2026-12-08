"""Terminal girişi.

  kns                     -> etkileşimli mod
  kns "yarın 9'a hatırlatıcı kur"   -> tek görev
  kns --durum             -> açık ajanlar, modeller, hangi anahtarlar var
  kns --trace             -> son çağrılar: ajan, model, token, süre, $
"""
from __future__ import annotations

import argparse
import os
import sys

from office.agent import ajanlari_yukle
from office.config import ROOT, data_dir, load_office, now
from office.context import Context, hep_hayir, terminal_onay
from office.llm import available
from office.memory import Memory
from secretary import Secretary


def ofisi_kur(onay_fn=terminal_onay, db_path=None):
    cfg = load_office()
    mem = Memory(db_path or ROOT / "memory" / "office.db")
    mem.takvim_yukle(data_dir(cfg) / "calendar.json")
    ajanlar = ajanlari_yukle(ROOT, cfg)
    sekreter = Secretary(cfg, ajanlar)
    aylik = float(os.getenv("OFFICE_MONTHLY_BUDGET_USD") or cfg.get("ofis", {}).get("aylik_butce_usd", 5))

    def yeni_ctx():
        return Context(mem=mem, now=now(cfg), data_dir=data_dir(cfg), aylik_butce=aylik, onay_fn=onay_fn)

    return cfg, mem, ajanlar, sekreter, yeni_ctx


def durum(cfg, ajanlar, sekreter):
    def m(model):
        return f"{model} {'✓' if available(model) else '✗ (anahtar yok)'}"
    print(f"Veri modu: {cfg.get('ofis', {}).get('veri_modu')}  |  şimdi: {now(cfg):%Y-%m-%d %H:%M}")
    print("\nSekreter:")
    for x in sekreter.modeller:
        print("   ", m(x))
    for a in ajanlar.values():
        print(f"\n{a.ad}  ({len(a.tools)} tool, onaylı: {', '.join(sorted(a.onay_gerekenler)) or '-'})")
        for x in a.modeller:
            print("   ", m(x))


def trace_yazdir(mem):
    rows = mem.son_trace(40)
    print(f"{'görev':>5} {'ajan':<12} {'olay':<5} {'model':<34} {'gir':>6} {'çık':>5} {'sn':>6} {'$':>9}")
    for r in reversed(rows):
        print(f"{r['gorev_id'] or 0:>5} {r['ajan']:<12} {r['olay']:<5} {(r['model'] or r['detay'] or '')[:34]:<34} "
              f"{r['giris_token'] or 0:>6} {r['cikis_token'] or 0:>5} {r['sure_s'] or 0:>6.2f} {r['maliyet_usd'] or 0:>9.5f}")
    print(f"\nBugün harcanan: ${mem.bugun_harcanan():.4f}  |  Bu ay: ${mem.bu_ay_harcanan():.4f}")


def calistir(sekreter, yeni_ctx, metin):
    sonuc = sekreter.handle(metin, yeni_ctx())
    etiket = {"soru": "SORU", "ret": "RET", "hata": "HATA"}.get(sonuc.durum, "")
    if sonuc.cagrilan_ajanlar:
        print(f"[ajanlar: {' → '.join(sonuc.cagrilan_ajanlar)}]")
    print((f"[{etiket}] " if etiket else "") + sonuc.cevap)


def main(argv=None):
    p = argparse.ArgumentParser(prog="kns", description="KNS Studio")
    p.add_argument("gorev", nargs="*", help="sekretere verilecek görev")
    p.add_argument("--durum", action="store_true", help="ajanları ve anahtar durumunu göster")
    p.add_argument("--trace", action="store_true", help="son trace kayıtları ve maliyet")
    p.add_argument("--onaysiz", action="store_true", help="tüm onay isteklerini otomatik reddet (test)")
    args = p.parse_args(argv)

    cfg, mem, ajanlar, sekreter, yeni_ctx = ofisi_kur(hep_hayir if args.onaysiz else terminal_onay)

    if args.durum:
        return durum(cfg, ajanlar, sekreter)
    if args.trace:
        return trace_yazdir(mem)
    if args.gorev:
        return calistir(sekreter, yeni_ctx, " ".join(args.gorev))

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
